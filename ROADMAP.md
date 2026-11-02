# Roadmap

Execution plan: [docs/process/PLAN.md](docs/process/PLAN.md) · [Sprint 1 milestone](https://github.com/Agentic-Harness-Stack/doc-harness/milestone/1)

No dates. Status is evidence-driven.

## Now (v0.1)

- Two packages: `doc-harness-contracts`, `doc-harness-audit`.
- Typed `AuditReport` + CLI + deterministic roadmap/L3 detection.
- Synthetic public smoke suite.
- CI, tests, governance baseline.

## Next (v0.2)

- Fact ledger: numbers, dates, units, sources, spans, claim-evidence.
- LLM argument auditor (opt-in): claim graph, contradiction, steelman.
- 30-case public benchmark with human ratings, precision/recall, false-positive
  and over-editing metrics.
- MCP server (official SDK / FastMCP), 6 read-only tools + 1 proposal tool.
- Docling/MarkItDown ingestion adapter.

## Later (v0.3+)

- Vale/textlint integration for style rules.
- MiniCheck/ProvenanceGuard integration for claim verification.
- Word/Feishu/Confluence integrations.
- Domain packs: telecom/OS, government, academic, standards.
- SARIF output and GitHub Action.
- Enterprise: private deployment, audit trail, SSO, retention.
