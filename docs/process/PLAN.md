# Execution plan

Status: active. One big bet per sprint; no new scope until the exit gate passes.

## Principles

- **Trust before features.** A report that cannot say what was audited, with which rules/model, and whether it is reproducible is not a product.
- **One big bet per sprint.** S1 trust infrastructure, S2 beta walking skeleton, S3 full v0.2 audit, S4 evaluation/release.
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

## Release slices (D10)

| Release | Scope | Exit |
|---|---|---|
| v0.2.0-beta | `diff`, ledger-lite, roadmap + one argument rule, CLI JSON/HTML, 10 cases | beta user sees protected-fact drift in <5 min; 10-case benchmark reproducible |
| v0.2.0 | claim graph, MiniCheck/ProvenanceGuard, genre profiles, LLM argument audit/L3, command-level rewrite defaults, MCP, 30 dev cases | claim/evidence gates; MCP security; zero unsigned L3; `review`/`check`/`rewrite`/`fix` defaults match D12; only `fix --in-place` writes |
| v0.3.0 | 300 frozen cases, Word/Feishu/editor integrations, domain packs, enterprise | frozen-test gates; no SOTA claim before this |

## Sprint 2: v0.2.0-beta walking skeleton

The beta is a vertical slice, not a second platform.

- Document-only scope (D13): DOCX/MD/TXT/HTML writable; PDF read-only audit; no
  PPTX/XLSX.
- `doc-harness diff <source> <rewrite>`: read-only; numbers, dates, units, ranges,
  negations, modalities, conditions; roadmap structure drift.
- Ledger-lite integrated into the audit path; facts with spans, no claim graph.
- Roadmap rule + one argument rule; no LLM dependency.
- CLI JSON/HTML report; no runtime, no MCP.
- 10-case benchmark with human ratings; no precision/recall claims.
- Public/private split and license status explicit.

**Exit gate:** 10/10 synthetic diff pairs behave as expected (5 clean, 5 mutated);
no false positives on clean pairs; 10-case benchmark reproducible; CLI JSON/HTML
valid; runtime/MCP/claim graph explicitly deferred. Tag `v0.2.0-beta.1`.

## Sprint 3: v0.2.0 full audit layer

- ClaimGraph + claim decomposition; cross-section consistency.
- MiniCheck/ProvenanceGuard adapters (offline CI; calibrated; abstain on missing
  evidence).
- 10 versioned genre profiles; engine contains no genre literals.
- Argument rules: claim-evidence, roadmap gate, plan-diagnosis contradiction,
  empty advice, missing decision request.
- L3 governance: steelman, counterargument, facts-to-preserve, dissent, rollback,
  S1+ sign-off, change log.
- Rewrite commands (D12): `review`/CI `check` audit only; `rewrite` returns a
  proposal/redline; `fix` returns a complete revised copy plus diff, change
  summary, and fact-drift report while leaving the original unchanged; `diff` is
  read-only; only explicit `fix --in-place` writes (Markdown/TXT/HTML), after
  confirmation + backup, with L2/L3 signed apply. DOCX is copy-only with Track
  Changes: `--in-place` is refused with `E_DOCX_IN_PLACE` and the original is
  kept; `--output` writes a new file. `rewrite` and `fix` are separate commands;
  no silent overwrite.
- MCP MVP: 6 read-only tools + `rewrite_document` (complete revised content +
  diff; no source write unless `allow_write=true`, and L2/L3 require a signed
  apply); path allowlist.
- 30-case dev set, 3 annotator roles, blind protocol, Krippendorff's alpha >=0.6.

**Exit gate:** claim recall >=0.80 / precision >=0.75; evidence link precision
>=0.80; MiniCheck kappa >=0.6; P0 recall >=0.85 / precision >=0.80; plan
contradictions 9/10; empty advice 8/10; zero unsigned L3 applications; `review`
and `rewrite` leave the source byte-identical; `fix` leaves the original
byte-identical and emits a revised copy + diff + summary + fact-drift; only
`fix --in-place` writes for Markdown/TXT/HTML, and unsigned L2/L3 apply is blocked;
DOCX apply is copy-only, refuses `--in-place`, and leaves the original hash
unchanged; MCP security tests pass; dev set frozen with provenance/license.

## Sprint 4: evaluation and release

- 30 dev test; baselines; Wilson CIs; per-genre metrics. Prepare the 300-case
  frozen test for v0.3.0; do not claim its gates in v0.2.0.
- False-positive and over-editing report.
- v0.2.0 release or honest beta; SBOM, signing, rollback.
- Word/Feishu/editor integration decision materials; DOCX Track Changes copy is
  already part of the v0.2.0 rewrite path; GitHub Action/SARIF is v0.2.
- v0.3 scope decision: Word/Feishu/editor integrations, domain packs, enterprise;
  the 300-case frozen test is the v0.3.0 exit gate. No PPTX/XLSX.

**Exit gate:** methodology gates met, or release is labeled beta with a gap table.
No license, no public release.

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

Explicitly not in Sprint 1: LLM judges, MCP, Word/Feishu, 300 cases, blind
auto-rewrite, threshold tuning. Command-level rewrite defaults (D12) start in
Sprint 3 under #40; document-only scope is #41.
