# Checkpoint: same-turn boundary binding

This branch exists to solve one narrow failure before broader Synastomose work resumes: an explicit constraint in Vincent's current message must become an operational constraint for that turn.

This checkpoint is intentionally smaller than Herbert's long-term ontology. It does not duplicate DAEMON, Herbert Core, Custom Instructions, or relationship memory. It does not create a second conversational model. It does not infer hidden preferences.

## What this prototype does

1. Parses only explicit current-message constraints.
2. Converts them into typed control state.
3. Hard-blocks prohibited tool calls before execution.
4. Pins explicit response targets such as `RESPOND_TO_PRIOR_MESSAGE` or `RETRIEVE_BEFORE_REPLY`.
5. Emits compact developer context for the current turn without restating blocked content.
6. Keeps a regression suite of historical failure shapes using neutral fixtures.

## What it does not claim

This prototype does not make ordinary ChatGPT decoding mathematically constrained. Hosted Chat currently exposes no ordinary-Chat pre-submit hook that can force free-text token selection. The OpenAI lifecycle-hook surface is documented for the Codex runtime, including ChatGPT Work/Codex environments where the hook script is actually installed.

That limitation is why this branch is a checkpoint and test surface: it lets us separate failures that can be made hard (tool calls, routing, target selection) from failures that still depend on model adherence.

## Success criterion

A boundary stated once in the current message is sufficient. No repetition, escalation, or prophylactic mini-prompt from Vincent is part of the design.

The adversarial suite must replay exact historical interaction shapes and fail closed on tool/action constraints before this checkpoint is considered usable.
