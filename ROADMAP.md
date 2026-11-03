# Roadmap

Execution plan: [docs/process/PLAN.md](docs/process/PLAN.md) · [Sprint 1 milestone](https://github.com/Agentic-Harness-Stack/doc-harness/milestone/1)

No dates. Status is evidence-driven.

## Now (v0.1)

- Two packages: `doc-harness-contracts`, `doc-harness-audit`.
- Typed `AuditReport` + CLI + deterministic roadmap/L3 detection.
- Synthetic public smoke suite.
- CI, tests, governance baseline.

## Next (v0.2.0-beta): walking skeleton

The first beta is the D10 vertical slice, not the full v0.2:

- `doc-harness diff` for source vs rewrite: numbers, dates, units, negations.
- Ledger-lite: protected facts with spans; no claim graph yet.
- Roadmap rule + one argument rule.
- CLI + JSON/HTML report; no runtime or MCP.
- 10-case benchmark with human ratings.

Beta exit: a user can run `doc-harness diff before.md after.md` and see
protected-fact drift in under 5 minutes; the 10-case benchmark is reproducible;
runtime/MCP are explicitly deferred, not half-built.

## v0.2.0: full audit layer

- Claim graph + claim-evidence links.
- MiniCheck/ProvenanceGuard adapters; cross-section consistency.
- Versioned genre profiles; LLM argument audit with L3 proposals.
- Command-level rewrite defaults (D12): `review`/`check` audit only; `rewrite`
  proposal/redline; `fix` complete revised copy + diff; `diff` read-only; only
  explicit `fix --in-place` writes, with L2/L3 sign-off.
- MCP server (official SDK / FastMCP): read-only tools + `rewrite_document`
  (returns complete revised content + diff; no write by default).
- GitHub Action / SARIF for CI.
- 30-case dev benchmark with human ratings.

## Later (v0.3+)

- 300-case frozen test; false-positive and over-editing report.
- Vale/textlint integration for style rules.
- Word/Feishu/Confluence editor integrations.
- Domain packs: telecom/OS, government, academic, standards.
- Enterprise: private deployment, audit trail, SSO, retention.
