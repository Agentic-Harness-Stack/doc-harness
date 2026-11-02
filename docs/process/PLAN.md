# Execution plan

Status: active. One big bet per sprint; no new scope until the exit gate passes.

## Principles

- **Trust before features.** A report that cannot say what was audited, with which rules/model, and whether it is reproducible is not a product.
- **One big bet per sprint.** S1 contracts/ledger, S2 claims/genre, S3 argument/MCP, S4 evaluation/release.
- **Exit gates are hard.** If a gate fails, fix it; do not start the next sprint.
- **Private data never enters public CI.** Use synthetic or licensed fixtures.
- **No SOTA claims before the 300-case frozen test.**

## Sprint 1: contracts v0.2 + ledger-lite + CI

**Primary bet:** a report that states what was audited and can be reproduced.
Contracts (#4/#5) + ledger (#6/#7) are one bet; CI (#9), benchmark design (#10),
public/private (#11), and docs (#12) are enabling work. One "big bet" does not mean
one issue; it means one thesis: trust infrastructure before new rules.

Milestone: [Sprint 1](https://github.com/Agentic-Harness-Stack/doc-harness/milestone/1)

| Issue | Deliverable | Acceptance |
|---|---|---|
| [#4](https://github.com/Agentic-Harness-Stack/doc-harness/issues/4) | Contract v0.2: coverage/policy/run, SpanV2, lifecycle | P0 without evidence/span fails; `not_audited` cannot pass; deterministic report |
| [#5](https://github.com/Agentic-Harness-Stack/doc-harness/issues/5) | Block-aware spans + fixtures | 10 fixtures; block_id + quote_hash on every issue; tables/comments locatable |
| [#6](https://github.com/Agentic-Harness-Stack/doc-harness/issues/6) | Ledger-lite + `ledger` CLI | 30/30 fixtures; zero fabrication; 5 missing-source P1; no LLM/network |
| [#7](https://github.com/Agentic-Harness-Stack/doc-harness/issues/7) | Ledger deterministic rules | Each family >=5 pos/neg; FP <=2/10k; zero ledger-only P0 |
| [#8](https://github.com/Agentic-Harness-Stack/doc-harness/issues/8) | Rule registry + stable IDs | Unique IDs; registry lookup; 1 pos/1 neg per rule; CI check |
| [#9](https://github.com/Agentic-Harness-Stack/doc-harness/issues/9) | CI hardening | Coverage, golden, schema, license/private-path, wheel smoke, perf gate |
| [#10](https://github.com/Agentic-Harness-Stack/doc-harness/issues/10) | 30-case benchmark design + 6 pilots | Design signed; manifest valid; 6/6 pilots; v0.1 baseline |
| [#11](https://github.com/Agentic-Harness-Stack/doc-harness/issues/11) | Public/private + license | `benchmark/private` untracked; public 100% licensed; vendor isolated or rewritten |
| [#12](https://github.com/Agentic-Harness-Stack/doc-harness/issues/12) | Docs and migration | New contributor can add a rule in <=30 min; links pass; no SOTA claims |

**Exit gate:** RFC-0001 accepted; schema v2 generated; contract/golden/CI gates green; ledger fixtures 30/30; stable rule IDs; 6 pilot cases; license status explicit. If the gate fails, Sprint 2 does not start.

## Sprint 2: claims, evidence, genre

- ClaimGraph + claim decomposition.
- MiniCheck/ProvenanceGuard adapters (offline CI; calibrated).
- Cross-section consistency.
- 10 versioned genre profiles; engine contains no genre literals.
- 30-case dev set, 3 annotator roles, blind protocol, Krippendorff's alpha >=0.6
  (pre-registered; kappa only if the protocol is reduced to 2 annotators).

**Exit gate:** claim recall >=0.80 / precision >=0.75; evidence link precision >=0.80; MiniCheck kappa >=0.6; dev set frozen with provenance/license.

## Sprint 3: argument, L3 governance, MCP

- Argument rules: claim-evidence, roadmap gate, plan-diagnosis contradiction, empty advice, missing decision request.
- L3 governance: steelman, counterargument, facts-to-preserve, dissent, rollback, sign-off, change log.
- MCP MVP: 6 read-only tools + 1 proposal tool; path allowlist; no source writes.
- Red-team: prompt injection, path traversal, oversized inputs.

**Exit gate:** P0 recall >=0.85 / precision >=0.80; plan contradictions 9/10; empty advice 8/10; zero unsigned L3 applications; MCP security tests pass.

## Sprint 4: evaluation and release

- 300-case frozen test; baselines; Wilson CIs; per-genre metrics.
- False-positive and over-editing report.
- v0.2 release or honest beta; SBOM, signing, rollback.
- Word/Feishu/CI integration decision materials.

**Exit gate:** methodology gates met, or release is labeled beta with a gap table. No license, no public release.

## Cadence

- **Sprint start:** 30-minute planning; select issues, lock dependencies.
- **Mid-sprint:** 15-minute risk/blocker review; only blocked and gates.
- **Sprint end:** 45-minute demo + retrospective; show reports/metrics, not slides.
- **No daily standup.** Async updates on issues.
- **PR SLA:** first review within 24h; CI must be green before merge.
- **WIP limits:** Ready 8, In Progress 3, Review 5.

## Next two weeks: only five things

1. Freeze contract v0.2 (RFC, schema, contract tests, v1 migration).
2. Ledger-lite end-to-end with 30 fixtures.
3. Stable rule registry and IDs.
4. Public/private split and license decision.
5. 30-case benchmark design + 6 pilots + v0.1 baseline.

Explicitly not in Sprint 1: LLM judges, MCP, Word/Feishu, 300 cases, auto-rewrite, threshold tuning.
