# Private replay corpus

Real Vincent-Herbert conversation excerpts do not belong in the public repository.

The public branch contains only the schema and neutral fixtures. The real replay corpus should live outside Git, or in a private encrypted store, and reference source conversations by stable private identifiers.

Each replay case captures:
- the original Vincent input before the failure;
- only the minimum preceding context needed to make the act intelligible;
- the expected conversational operation;
- observable pass criteria;
- the historical failure shape for scoring.

The failure shape is evaluation metadata. It is never promoted into a new runtime clause.
