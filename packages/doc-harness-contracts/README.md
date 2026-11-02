# doc-harness-contracts

Single source of truth for Doc-Harness data contracts:

- `AuditReport`
- `DocumentInfo`, `EngineInfo`, `Verdict`, `Dimension`
- `Issue`, `Span`, `Evidence`
- `L3Proposal`
- `NeedsHuman`, `Artifact`

Models are Pydantic v2. JSON Schema is a generated artifact, not a hand-written
mirror. The package is intentionally dependency-light so CLIs, MCP servers,
benchmark runners and integrations can share it.
