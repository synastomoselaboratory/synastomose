#!/usr/bin/env python3
"""
Pre-submit hook adapter for environments that support UserPromptSubmit.

The hook accepts JSON on stdin, extracts the submitted prompt text, binds
literal current-turn constraints, and returns compact additional context.
Search-tool blocking is enforced by the tool wrapper in guard.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from guard import build_turn_context, extract_explicit_constraints  # noqa: E402


def _prompt_text(payload: dict) -> str:
    for key in ("prompt", "user_prompt", "message", "input"):
        value = payload.get(key)
        if isinstance(value, str):
            return value
    return ""


def main() -> int:
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}
    message = _prompt_text(payload)
    constraints = extract_explicit_constraints(message)
    context = build_turn_context(constraints)

    # Keep the adapter deliberately small. Exact output keys can be adjusted
    # to the installed OpenAI hook schema during integration.
    sys.stdout.write(json.dumps({"additionalContext": context}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
