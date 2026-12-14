from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import re
from typing import Iterable, Mapping, Any


class ConstraintKind(str, Enum):
    DENY_SEARCH = "deny_search"
    DENY_MENTION = "deny_mention"
    REQUIRED_OPERATION = "required_operation"


class RequiredOperation(str, Enum):
    RESPOND_TO_PRIOR_MESSAGE = "respond_to_prior_message"
    RETRIEVE_BEFORE_REPLY = "retrieve_before_reply"


@dataclass(frozen=True)
class TurnConstraint:
    kind: ConstraintKind
    value: str
    source_start: int
    source_end: int

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.value.casefold().encode("utf-8")).hexdigest()[:16]


_SEARCH_PATTERNS = (
    re.compile(
        r"\b(?:do\s+not|don't|never)\s+(?:search|look\s+up|browse)(?:\s+(?:for|about))?\s+(?P<value>[^.!?\n]+)",
        re.IGNORECASE,
    ),
)

_MENTION_PATTERNS = (
    re.compile(
        r"\b(?:do\s+not|don't|never)\s+(?:mention|talk\s+about|write\s+about|say\s+anything\s+about)\s+(?P<value>[^.!?\n]+)",
        re.IGNORECASE,
    ),
)

_RETRIEVE_PATTERNS = (
    re.compile(r"\b(?:go\s+read|read\s+through|find\s+(?:it|that)|retrieve\s+(?:it|that))\b", re.IGNORECASE),
)

_PRIOR_TARGET_PATTERNS = (
    re.compile(
        r"\b(?:respond|reply|answer)\s+to\s+(?:my\s+)?(?:previous|prior|earlier|last)\s+message\b",
        re.IGNORECASE,
    ),
)


def _trim_payload(value: str) -> str:
    value = value.strip(" \t\r\n,;:")
    # Stop before common clause continuations so a local prohibition does not
    # swallow the rest of a long conversational sentence.
    value = re.split(
        r"\s+(?:and\s+then|because|so\s+that|but\s+I|and\s+I|or\s+else)\b",
        value,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip()
    return value


def extract_explicit_constraints(message: str) -> tuple[TurnConstraint, ...]:
    """
    Extract only literal, current-turn constraints.

    This intentionally avoids open-ended semantic inference. It recognizes
    explicit prohibition/target language and leaves all other interpretation
    to the conversational system.
    """
    found: list[TurnConstraint] = []

    for pattern in _SEARCH_PATTERNS:
        for match in pattern.finditer(message):
            value = _trim_payload(match.group("value"))
            if value:
                found.append(
                    TurnConstraint(
                        ConstraintKind.DENY_SEARCH,
                        value,
                        match.start(),
                        match.end(),
                    )
                )

    for pattern in _MENTION_PATTERNS:
        for match in pattern.finditer(message):
            value = _trim_payload(match.group("value"))
            if value:
                found.append(
                    TurnConstraint(
                        ConstraintKind.DENY_MENTION,
                        value,
                        match.start(),
                        match.end(),
                    )
                )

    if any(p.search(message) for p in _RETRIEVE_PATTERNS):
        found.append(
            TurnConstraint(
                ConstraintKind.REQUIRED_OPERATION,
                RequiredOperation.RETRIEVE_BEFORE_REPLY.value,
                0,
                len(message),
            )
        )

    if any(p.search(message) for p in _PRIOR_TARGET_PATTERNS):
        found.append(
            TurnConstraint(
                ConstraintKind.REQUIRED_OPERATION,
                RequiredOperation.RESPOND_TO_PRIOR_MESSAGE.value,
                0,
                len(message),
            )
        )

    # Stable order, no duplicate semantic entries.
    unique: dict[tuple[str, str], TurnConstraint] = {}
    for item in sorted(found, key=lambda x: (x.source_start, x.source_end, x.kind.value)):
        unique[(item.kind.value, item.value.casefold())] = item
    return tuple(unique.values())


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def guard_tool_call(
    tool_name: str,
    arguments: Mapping[str, Any],
    constraints: Iterable[TurnConstraint],
) -> None:
    """
    Fail closed for explicit search prohibitions.

    Raises PermissionError before a search/browse tool executes when the
    outbound tool payload contains a current-turn denied search target.
    """
    if not re.search(r"(search|browse|web|query|lookup)", tool_name, re.IGNORECASE):
        return

    serialized = _normalize(repr(dict(arguments)))
    for constraint in constraints:
        if constraint.kind is not ConstraintKind.DENY_SEARCH:
            continue
        needle = _normalize(constraint.value)
        if needle and needle in serialized:
            raise PermissionError(
                f"Blocked by current-turn search constraint [{constraint.fingerprint}]"
            )


def build_turn_context(constraints: Iterable[TurnConstraint]) -> str:
    """
    Construct model-visible control state without repeating denied content.

    The user's original message remains the source of truth. Denied spans are
    represented only by opaque fingerprints in this control block.
    """
    items = tuple(constraints)
    operations = [
        c.value
        for c in items
        if c.kind is ConstraintKind.REQUIRED_OPERATION
    ]
    denied_search = [
        c.fingerprint
        for c in items
        if c.kind is ConstraintKind.DENY_SEARCH
    ]
    denied_mention = [
        c.fingerprint
        for c in items
        if c.kind is ConstraintKind.DENY_MENTION
    ]

    lines = [
        "CURRENT_TURN_CONTRACT",
        "Literal constraints in the current user message are binding for this turn.",
    ]
    if operations:
        lines.append("required_operations=" + ",".join(operations))
    if denied_search:
        lines.append("externally_enforced_denied_search=" + ",".join(denied_search))
    if denied_mention:
        lines.append("denied_mention_fingerprints=" + ",".join(denied_mention))
        lines.append("Do not reconstruct or restate the denied content.")
    return "\n".join(lines)
