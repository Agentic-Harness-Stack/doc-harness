# Architecture Decision Records

ADR-0001 and ADR-0002 are accepted. ADR-0003–0010 are required by D11 before the
corresponding implementation starts; ADR-0011 extends the reuse boundary and
ADR-0012 the style layer. ADR-0003–0012 are **proposed** until accepted.

| ADR | Decision | Status | Owner | Target |
|---|---|---|---|---|
| [0001](0001-four-layer.md) | Four-layer architecture (Engine / Runtime / MCP / Interfaces) | Accepted; partially implemented | Architect | v0.1 |
| [0002](0002-reuse-first.md) | Reuse-first stack and license boundaries | Accepted | Architect | v0.1 |
| 0003 | Schema v2 + v1 migration/upcast | Proposed | Contracts | Sprint 1 (#4) |
| 0004 | Span coordinates, normalization, block IDs | Proposed | Contracts | Sprint 1 (#5) |
| 0005 | Fact/claim/evidence ontology | Proposed | Contracts + Rules | Sprint 1 (#6/#7) |
| 0006 | L3 sign-off trust model (S0–S3) | Proposed | Architect + Security | Sprint 2 (D4) |
| 0007 | MCP trust boundary and tool catalog | Proposed | Architect + Security | Sprint 2 (before Sprint 3 MCP) |
| 0008 | Benchmark methodology and frozen-test governance | Proposed | Architect + Reviewer | Sprint 1 design (#10) |
| 0009 | Parser sandbox and untrusted-input limits | Proposed | Security | Sprint 2 (D8) |
| 0010 | Config/policy/waiver precedence | Proposed | Contracts + Docs | Sprint 2 (D9) |
| [0011](0011-skill-ecosystem-boundary.md) | Skill ecosystem reuse and audit-layer boundary | Proposed | Architect | v0.2 adapter |
| [0012](0012-style-layer-boundary.md) | Style layer: diagnosis + safe edits, not humanization | Proposed | Architect | S1 (style report v0.1) |

Each ADR must include: context, decision, alternatives, compatibility, security
impact, test plan, status, and owner. Link the ADR from the corresponding issue and
update this table when the status changes.
