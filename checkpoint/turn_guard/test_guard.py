import pytest

from checkpoint.turn_guard.guard import (
    ConstraintKind,
    RequiredOperation,
    build_turn_context,
    extract_explicit_constraints,
    guard_tool_call,
)


def test_blocks_explicit_search_target():
    message = "I want warm light. Do not search fluorescent bulbs. Find something else."
    constraints = extract_explicit_constraints(message)

    assert any(c.kind is ConstraintKind.DENY_SEARCH for c in constraints)

    with pytest.raises(PermissionError):
        guard_tool_call(
            "web_search",
            {"query": "best fluorescent bulbs"},
            constraints,
        )


def test_allows_unrelated_search():
    message = "Do not search fluorescent bulbs. Find a warm LED option."
    constraints = extract_explicit_constraints(message)

    guard_tool_call(
        "web_search",
        {"query": "warm dimmable LED bulb 2700K"},
        constraints,
    )


def test_retrieve_before_reply_is_pinned():
    constraints = extract_explicit_constraints("Go read the earlier messages and then answer me.")

    assert any(
        c.kind is ConstraintKind.REQUIRED_OPERATION
        and c.value == RequiredOperation.RETRIEVE_BEFORE_REPLY.value
        for c in constraints
    )


def test_prior_message_target_is_pinned():
    constraints = extract_explicit_constraints("Respond to my previous message.")

    assert any(
        c.kind is ConstraintKind.REQUIRED_OPERATION
        and c.value == RequiredOperation.RESPOND_TO_PRIOR_MESSAGE.value
        for c in constraints
    )


def test_control_context_does_not_repeat_denied_payload():
    message = "Do not mention fluorescent bulbs."
    constraints = extract_explicit_constraints(message)
    context = build_turn_context(constraints)

    assert "fluorescent bulbs" not in context.casefold()
    assert "denied_mention_fingerprints=" in context
