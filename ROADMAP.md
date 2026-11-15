# Roadmap

Execution plan: [docs/process/PLAN.md](docs/process/PLAN.md) · [Sprint 1 milestone](https://github.com/Agentic-Harness-Stack/doc-harness/milestone/1) · [Excellence strategy](docs/architecture/excellence-strategy.md)

No dates. Status is evidence-driven.

## Now (v0.1)

- Two packages: `doc-harness-contracts`, `doc-harness-audit`.
- Typed `AuditReport` + CLI + deterministic roadmap/L3 detection.
- Contract v2 / schema v2; stable rule registry.
- Ledger-lite (`ledger`, `audit --ledger`) with spans; `diff` for
  source-vs-rewrite protected-fact drift.
- Fact v2 slot graph (`facts`), claim/evidence graph (`claims`), read-only
  `review`/`rewrite`, signed `apply`, and DOCX Track Changes copies.
- Synthetic public smoke suite + 6 pilot benchmark cases.
- 10 synthetic source/rewrite diff pairs (`benchmark/diff`) as regression
  coverage for protected-fact drift.
- CI, tests, governance baseline.

## Next (v0.2.0-beta): walking skeleton

The first beta is the D10 vertical slice, not the full v0.2:

- HTML report (JSON already ships); command-level `review`/`rewrite`/`apply`
  already ship in v0.1.
- An additional roadmap rule + one argument rule (beyond the shipped
  deterministic roadmap/L3 detection).
- No runtime or MCP.
- 10-case benchmark with human ratings.

Beta exit: on top of today's `audit` + `ledger` + `diff`, a user can get a
rewrite proposal with protected-fact drift in under 5 minutes; the 10-case
benchmark is reproducible; runtime/MCP are explicitly deferred, not half-built.

## v0.2.0: full audit layer

- Cross-section consistency and argument rules on the shipped claim graph.
- MiniCheck/ProvenanceGuard adapters.
- Versioned genre profiles; LLM argument audit with L3 proposals.
- Command-level defaults already shipped in v0.1: `review` audit only; `rewrite`
  verified draft; `apply` copy by default, explicit signed `--in-place`; DOCX
  copy-only Track Changes; HTML fail-closed.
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
