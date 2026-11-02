# Changelog

All notable changes to this project will be documented here.
Format: Keep a Changelog; versioning: SemVer.

## [0.1.0-alpha] - 2026-11-02

### Added

- `doc-harness-contracts`: Pydantic models for `AuditReport`, `Issue`, `Span`,
  `L3Proposal`, `NeedsHuman`, and related contracts.
- `doc-harness-audit`: deterministic audit engine and `doc-harness` CLI.
- Roadmap/plan executability detection with L3 proposal + human sign-off.
- Synthetic public smoke suite and benchmark runner.
- CI, tests, Apache-2.0 license, governance baseline.

### Known limitations

- Single-document mode does not perform fact fidelity; `fact_fidelity` is
  `not_applicable`.
- No LLM claim-evidence audit, MCP server, SARIF, or editor integrations.
- Public benchmark and human ratings are not yet published.
- Vendored rules from `tech-deai` have no explicit license yet; public release
  is blocked until resolved.
