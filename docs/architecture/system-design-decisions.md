# System design decisions and review gaps

> Status: accepted for planning, 2026-11-02. This is a decision log for
> [system-design.md](system-design.md), not a second system design.
>
> Review source: #23. Related implementation issues: #4, #5, #6, #7, #8, #10,
> #11, #12, #40, #41. Decisions D1–D13 are accepted for planning; implementation
> follows the stated sprint gates. D10 defines the v0.2 beta slice; D12/D13 define
> the rewrite and document-scope decisions; the full roadmap remains.

The v0.1/v0.2 separation in the system design is honest. The gaps below are the
ones most likely to make v0.2 expensive, inconsistent, or untrustworthy.

## D1. One application path for CLI and MCP

**Owner/Target:** Architect; Sprint 1.

**Problem.** The design draws `CLI -> Engine` and `MCP -> Runtime -> Engine`.
Once v0.2 adds the ledger and LLM judges only through Runtime, the same document
can get different findings from CLI and MCP. That is a product bug, not an
implementation detail.

**Decision.** Add one application service (working name `AuditService`) that owns
the audit pipeline and returns `AuditReport`:

```text
CLI ─┐
     ├── AuditService ── Engine (deterministic) ── Contracts
MCP ─┘        └────────── Runtime (optional orchestration) ── LLM/ledger
```

- `quick`/deterministic-only is a policy on the same service, not a second path.
- Runtime may orchestrate long/multi-role runs, but cannot define a different
  verdict contract.
- The service takes `(source, policy, mode)` and returns one typed report.

**Acceptance.** A contract test runs the same fixture through CLI and MCP with the
same policy; the normalized reports are identical except IDs/timestamps. A mode
matrix test proves `quick` and `standard` differ only by declared coverage.

## D2. Fact, claim, evidence, plan, and risk are different objects

**Owner/Target:** Contracts + Rules; Sprint 1.

**Problem.** The design lists risks and links under “facts”, and metrics,
roadmaps, and risks under “claims”. Those are different units with different
evidence rules. Without a model, #6/#7 will invent incompatible ledgers.

**Decision.** Use separate contracts:

| Object | Examples | Required anchors |
|---|---|---|
| `AtomicFact` | number, date, unit, percentage, range, entity, quote, table cell | span, normalized value, raw value, source |
| `Claim` | metric, causal, comparison, requirement, status, recommendation | span, claim type, evidence links, confidence |
| `Evidence` | source, quote, test, dataset, link | source ID, span/quote hash, freshness, attribution |
| `Plan` / `Roadmap` | phase, owner, dependency, gate, stop, rollback, baseline | section span, field spans |
| `Risk` / `Assumption` | impact, likelihood, mitigation, trigger | span, modality, owner |

- A risk is a claim/assumption with impact and modality, not an atomic fact.
- A roadmap is an argument structure, not a claim type.
- A fact without a span and source is `needs_source`, never accepted as evidence.
- Protected facts have an equivalence policy: numeric tolerance, unit conversion,
  date/timezone normalization, range/approximation, negation scope, modality, and
  conditions. “Same number” is not string equality.
- Fact IDs are stable across rescans; a changed value creates a new fact version,
  not a silent overwrite.

**Acceptance.** 30 fixtures across the five object types; mutation tests for
number/unit/date/negation/modality/condition; zero fabricated facts; a fact with
no span/source cannot support a P0.

## D3. Span coordinates are a contract, not a field list

**Owner/Target:** Contracts; Sprint 1.

**Problem.** `SpanV2` names block IDs, document offsets, quote hashes, and table
cells, but not the coordinate system. DOCX XML uses UTF-16, Python strings use
code points, Markdown normalization changes offsets, and BOM/CRLF break the first
heading. #5 cannot implement this safely from the current text.

**Decision.** Define a layered coordinate model:

1. **Source identity**: raw file bytes + `file_sha256`; never mutate the source.
2. **Normalized text**: record the normalization profile (BOM removal, CRLF→LF,
   Unicode NFC/NFKC choice, whitespace policy) and `text_sha256`.
3. **Blocks**: stable `block_id` derived from structural path + content hash;
   block type, section path, table cell coordinates, comment/revision ID.
4. **SpanV2**: document offsets in Unicode code points, intra-block offsets,
   `quote_hash` over normalized whitespace, `span_quality` (`exact`/`degraded`),
   and the block ID. `text[start:end]` must equal the quoted text after the
   declared normalization.
5. **Invariants**: `0 <= start <= end <= len(text)`; a P0 has span + evidence;
   every issue can be located in the original document or is explicitly marked
   `degraded` with a human question.

**Acceptance.** 10 fixtures (DOCX merged cells, comments, revisions, Markdown,
TXT, CJK, emoji, BOM, CRLF, long document); round-trip locates every span; a
schema test rejects a P0 without span/evidence; v1 spans upcast with documented
limitations.

## D4. Sign-off needs a trust model

**Owner/Target:** Architect + Security; Sprint 2.

**Problem.** A Markdown template in `docs/process/signoffs/` records intent, not
identity. Calling that “human sign-off” invites the project’s own anti-pattern
#10: sign-off theater.

**Decision.** Define sign-off levels and record the strongest available one:

| Level | Mechanism | What it proves |
|---|---|---|
| S0 | local JSON/Markdown record | intent only; not tamper-evident |
| S1 | signed Git commit / SSH or GPG signature | key holder approved this head |
| S2 | OIDC/SSO identity bound to the run | named identity approved |
| S3 | enterprise audit trail (append-only, retention) | org-grade evidence |

A sign-off record must include: document hash, proposal hash, base/head SHA,
signer identity and role, decision, scope, time, dissent, expiry, rollback plan,
and the policy/rule bundle hash. A new commit after the signed head invalidates
the sign-off. Rejected/expired proposals remain visible; L3 is never applied
without a valid record.

**Acceptance.** Unsigned L3 cannot be applied; tampering with the document or
proposal invalidates the record; expiry is enforced; a test proves a new commit
invalidates the prior sign-off.

## D5. Benchmark gates need a measurement model

**Owner/Target:** Architect + Reviewer; Sprint 1 (design), Sprint 4 (execution).

**Problem.** “P0 recall ≥0.90” is not testable until the unit, ground truth,
matching rule, and confidence interval are defined. 300 cases may also be
underpowered for per-genre claims.

**Decision.** Pre-register the measurement model before collecting results:

- **Unit**: document verdict plus issue-level findings; report both.
- **Ground truth**: three blind annotators (domain expert, editor, target reader);
  majority + adjudication; report Krippendorff's alpha; target ≥0.6.
- **Matching**: same rule family and either exact quote hash or span overlap
  ≥50%, with semantic adjudication for paraphrases; a finding matches at most one
  ground-truth item.
- **Metrics**: P0 recall/precision, required-element recall, false positives per
  document, over-editing rate, reader-task time/correctness, needs_human
  precision, L3 acceptance; report Wilson 95% CIs.
- **Stratification**: genre, length (2k/10k/50k), human/AI-edited/synthetic.
  Per-genre claims require n≥30; otherwise report pooled results only.
- **Leakage**: dev/test separation, no test cases in prompts, no rule tuning on
  the frozen set; record dataset and rule bundle hashes.
- **Baselines**: original, generic LLM polish, human editor, v0.1, ablation
  without ledger/genre/suppression.

**Acceptance.** Methodology is signed before annotation; 30 dev + 300 frozen;
the report includes CIs, per-genre n, and an explicit “not enough evidence” where
n<30; no SOTA claim before the frozen test.

## D6. Determinism has classes

**Owner/Target:** Contracts + CI; Sprint 1.

**Problem.** v0.2 adds LLM judges, which are not deterministic at temperature 0.
“Same input → same report” is false unless the model, prompt, seed, cache, and
rule bundle are recorded.

**Decision.**

| Class | Meaning | Report flag |
|---|---|---|
| D0 | deterministic rules + deterministic normalization | `deterministic` |
| D1 | LLM with fixed model/prompt/seed and cached output | `seedable` |
| D2 | stochastic or provider-dependent judge | `reproducible=false` |

The report records engine/rules/profile/model/prompt hashes, seed, input hashes,
and the determinism class per finding. Canonical JSON sorts keys and findings;
finding fingerprints are stable across rescans. A D1/D2 finding cannot create a
P0 by itself.

**Acceptance.** Two runs of a D0 fixture differ only in allowed ID/timestamp
fields; a replay test reproduces D1 with the cache; a D2 finding is marked and
does not become P0 alone.

## D7. Rule pipeline, conflicts, and truncation

**Owner/Target:** Rules + Contracts; Sprint 1.

**Problem.** A registry alone does not define what happens when two rules fire on
the same span, a genre rule conflicts with a section-scope rule, or 60 findings
are truncated.

**Decision.** Define one deterministic pipeline:

```text
parse -> normalize -> run rules (stable ID order) -> normalize findings
      -> dedupe/fingerprint -> merge severity -> suppress/waive -> rank
      -> policy -> truncate with coverage -> report
```

- Duplicate fingerprint → keep highest severity; record the merged rule IDs.
- P0 cannot be waived silently; a waiver needs owner, reason, scope, expiry, and
  a visible record.
- Truncation reports `total`, `shown`, `omitted_by_dimension`, and never drops a
  P0 silently.
- Baseline comparison uses issue fingerprints, not titles or positions.

**Acceptance.** Property tests for ordering/dedupe; a conflicting-rule fixture;
a truncation fixture with P0 preserved; a waiver fixture that remains visible.

## D8. Threat model with controls, not a list

**Owner/Target:** Security + CI; Sprint 2.

**Problem.** The security section names risks but not controls. Without controls,
“documents are untrusted” is a slogan.

**Decision.** Add a threat/control/test table covering at least:

| Surface | Control | Test |
|---|---|---|
| DOCX zip/XML | max uncompressed size and ratio, no external entities, no macros/OLE execution, temp dir permissions | zip bomb, XXE, external relationship fixtures |
| Parser | defused XML, timeouts, memory cap, subprocess isolation where possible | oversized/malformed fixture |
| LLM | document text is data, not instructions; no tool calls from document content; redaction; schema-validated output | prompt-injection fixture, secret echo test |
| MCP | path allowlist after canonicalization, size/time limits, read-only default, auth for HTTP, artifact access control | traversal, symlink, oversized input |
| External sources | allowlist, SSRF protection, timeout, no credentials in logs | URL/redirect fixture |
| Logs/artifacts | redaction, retention policy, access control; `source.txt` opt-in | log scan, artifact access test |

**Acceptance.** Each row has a fixture or test; a threat-model ADR is accepted
before MCP/LLM ships.

## D9. Config, policy, and waivers have precedence

**Owner/Target:** Contracts + Docs; Sprint 2.

**Problem.** v0.2 adds policy, waivers, genre profiles, and models, but no
precedence or versioning. Different entry points can silently disagree.

**Decision.**

- Precedence: `CLI flag > environment > doc-harness.toml > genre profile >
  default`.
- `doc-harness.toml` has a schema version and is validated; unknown keys fail.
- Waivers are signed records with owner, reason, scope, expiry, and rule/profile
  version; they are reported, not hidden.
- Baselines store fingerprints and policy/rule hashes; a changed rule bundle
  invalidates a baseline until re-approved.
- `--fail-on` is part of policy, not a separate CLI-only convention.

**Acceptance.** Precedence matrix test; unknown-key test; expired-waiver test;
baseline invalidation test.

## D10. Cut v0.2 to a walking skeleton

**Owner/Target:** Architect; Sprint 1.

**Problem.** v0.2 currently includes ledger, claim graph, MiniCheck, cross-section
consistency, LLM argument audit, runtime, MCP, schema v2, genre profiles, and a
30-case benchmark. For a single maintainer/agent team, that is several bets, not
one.

**Decision.** Ship a vertical slice first:

1. `diff` (original vs rewrite) with numbers/dates/units/negations.
2. Roadmap rule and one argument rule.
3. CLI + JSON/HTML report; no runtime/MCP.
4. 10-case benchmark with human ratings.
5. Then add claim graph, MiniCheck, MCP, 300 cases behind separate gates.

Keep the full roadmap, but make the slice the v0.2 beta exit gate. A “mode
matrix” maps quick/standard/deep to phases and budgets; `quick` stays
deterministic and offline.

**Acceptance.** A beta user can run `doc-harness diff before.md after.md` and
see protected-fact drift in under 5 minutes; the 10-case benchmark is
reproducible; runtime/MCP are explicitly deferred, not half-built.

## D11. ADRs required before implementation

**Owner/Target:** Architect; Sprint 1.

The design makes interface/data/security decisions that need ADRs:

1. schema v2 + v1 migration policy;
2. span coordinate and normalization model;
3. fact/claim/evidence ontology;
4. L3 sign-off trust model;
5. MCP trust boundary and tool catalog;
6. benchmark methodology and frozen-test governance;
7. parser sandbox and untrusted-input limits;
8. config/policy/waiver precedence.

Each ADR needs status, alternatives, compatibility, and tests. The system design
can link to the ADRs instead of duplicating them.

**Acceptance:** each ADR exists with an owner, status, alternatives, compatibility,
and a linked test plan before the corresponding implementation issue starts.
## D12. Command-level rewrite defaults

> **2026-11-15 status note:** v0.1 ships `review`/`rewrite`/`apply`/`signoff`.
> The `fix`/`check` surfaces below remain planned authoring UX, not current CLI.
> See the implementation note in [system-design.md](system-design.md) and
> [CLI reference](../reference/cli.md).

**Owner/Target:** Architect + Runtime; Sprint 3 (v0.2.0).

**Problem.** Users want rewriting value, but a blind auto-rewriter can silently
change facts, commitments, and risks. A blanket rule that every command only
proposes is also wrong: an author needs a usable complete revision, not only a
diff. The audit/apply separation is the trust base, and it must be explicit per
command.

**Decision.** Rewrite behavior is defined per command, not by one global default.
`rewrite` and `fix` are two commands for two intents; they do not conflict.

| Surface | Default output | Writes source? | Sign-off |
|---|---|---|---|
| `review`, CI `check` | audit findings only | never | none |
| `rewrite` | proposal/redline (change set, not a full document) | never | none |
| `fix` (author-facing) | complete revised copy + unified diff + change summary + fact-drift report | never; original byte-identical | L3 changes are marked; publish blocked until sign-off |
| `fix --in-place` | explicit apply to the source (Markdown/TXT; HTML apply is fail-closed with `E_HTML_APPLY_PENDING`) | yes, only after confirmation + backup; DOCX refuses with `E_DOCX_IN_PLACE` | L2/L3 require a signed apply; DOCX writes a copy with Track Changes |
| `diff` | fact-drift report | never; both inputs unchanged | none |
| MCP `rewrite_document` | complete revised content + diff | only with `allow_write=true` | L2/L3 also require a signed apply |

- **`review` and CI `check`** are audit-only. They may read, analyze, and report;
  they never write the source or any revision artifact. CI uses this surface so a
  check cannot mutate a repository.
- **`rewrite`** returns a proposal/redline: the proposed changes, rationale, and
  facts to preserve. It does not return a complete replacement document and does
  not write the source.
- **`fix`** is the author-facing default. It emits a complete revised copy, a
  unified diff, a change summary, and a fact-drift report. The original file is
  byte-identical. L3 substantive changes may be included in the copy, but they are
  marked and publish (in-place apply or release) is blocked until human sign-off.
- **`fix --in-place`** is the only source-writing path (Markdown/TXT; HTML apply
  is fail-closed with `E_HTML_APPLY_PENDING`). It is explicit, requires
  confirmation and a backup before writing, and L2/L3 require a signed apply. DOCX
  is copy-only with Track Changes: `--in-place` is refused with
  `E_DOCX_IN_PLACE` and the original hash must not change. Markdown/TXT may be
  written in place after the backup. Never a silent overwrite.
- **`diff`** is read-only. It compares a source and a candidate revision and never
  mutates either file.
- **MCP `rewrite_document`** returns the complete revised content plus diff; it is
  read-only by default. Writing requires `allow_write=true`; L2/L3 writes also
  require a signed apply. The call and the write are audited.
- Apply is always a separate action from audit. The engine never auto-applies a
  revision. `--output` writes a new file and never mutates the input.

**Acceptance.** Tests prove: `review`/`check` leave the source unchanged;
`rewrite` leaves the source byte-identical and returns a proposal, not a full
document; `fix` leaves the original byte-identical and emits a revised copy, diff,
change summary, and fact-drift report; L3 changes are marked and block publish
until sign-off; `fix --in-place` fails without confirmation/backup and, for L2/L3,
without a signed apply; DOCX apply is copy-only, refuses `--in-place` with
`E_DOCX_IN_PLACE`, has Track Changes, and leaves the original hash unchanged;
`diff` mutates neither file; MCP `rewrite_document` defaults to no-write and
requires `allow_write=true` plus a signed L2/L3 apply.

## D13. Document-only scope

**Owner/Target:** Ingest + Docs; Sprint 2.

**Decision.**

- Writable inputs: `.docx`, `.md`, `.txt`, `.html`.
- PDF is read-only audit/ingest through an adapter; it is not a rewrite target.
- No PPTX, XLSX, or slide-deck support in v0.2/v0.3.
- Unsupported formats return an actionable error; no silent skip and no PPTX
  parser in the core.

**Acceptance.** The format matrix appears in the system design and feature
matrix; CLI rejects PPTX/XLSX and PDF apply; no PPTX dependency is added; the PDF
report is labeled read-only; tests cover the error path.


## Terminology

| Term | Meaning |
|---|---|
| D-layer (D) | Document-level argument and information architecture |
| L4 / L3 / L2 / L1 | Cognitive / structural / syntactic / lexical layers |
| L1 / L2 / L3 edit | Expression edit / structural rewrite / substantive rewrite |
| Rewrite assist | Command-level defaults: `review`/`check` audit only; `rewrite` proposal/redline; `fix` complete revised copy + diff; only `fix --in-place` writes for Markdown/TXT; HTML apply is fail-closed; DOCX is copy-only (D12) |
| `fix` | Author-facing complete revised copy + diff + change summary + fact-drift report; original unchanged |
| `fix --in-place` | Explicit source write (Markdown/TXT; HTML apply is fail-closed with `E_HTML_APPLY_PENDING`) after confirmation + backup; L2/L3 signed apply; DOCX refuses with `E_DOCX_IN_PLACE` and writes a copy with Track Changes |
| Apply | Separate, explicitly authorized action. Only `fix --in-place` for Markdown/TXT (or an authorized MCP write) may write; HTML apply is fail-closed; DOCX is copy-only; L2/L3 require sign-off. |
| Track Changes | DOCX review markup; original file remains unchanged |
| Document-only scope | DOCX/MD/TXT/HTML writable; PDF read-only; no PPTX/XLSX (D13) |
| D1–D13 | Design decisions in this log, accepted for planning |
| P0 / P1 / P2 | Blocks delivery / fix before external use / diagnostic |
| `pass` | No P0/P1; required gates pass |
| `warn` | Non-blocking findings or a non-fatal dimension warning |
| `fail` | P0 or failed dimension |
| `needs_human` | Blocked on a human decision/sign-off |
| `not_applicable` | Dimension not applicable (v0.1 fact fidelity) |
| `not_audited` | Dimension in scope but not audited (v0.2) |
| `partial` | Partial coverage/truncation |
| `skipped` | Deliberately excluded by policy |

## Consistency fixes (P2)

- **CI release mapping**: GitHub Action/SARIF ships in v0.2; editor (VS Code,
  Word, Feishu) integrations ship in v0.3. Remove “CI” from the v0.3 list.
- **Schema reader tense**: the v2 reader “will accept” v1 reports; migration
  fixtures are planned, not implemented.
- **Performance**: the 10k p95 <2s target is unmeasured; the current gate is a
  single 50k <5s ceiling. Do not present the ceiling as a p95 result.
- **Document hash**: v1 `document.sha256` hashes normalized extracted text, not
  the source file. v2 must record `file_sha256` and `text_sha256` separately.
- **Terminology**: table added above; keep it in sync with contracts and CLI docs.
- **CI docs**: `docs/process/CI.md` previously reported an audit coverage baseline
  of ~69%; #26 updated it; the current gates are contracts ≥90% and audit ≥85%, measured by PR CI on
  2026-11-02 at 98.60% and 90.85% (per-package gates; PR #26 updates CI.md).
- **Agreement statistic**: `PLAN.md` says “kappa ≥0.6”; D5 proposes Krippendorff's
  alpha ≥0.6. Pre-register one statistic (alpha is preferable for >2 annotators)
  and update the plan, so the benchmark gate is not ambiguous.

Revision history: v1.1, 2026-11-03, add D12 (rewrite assist and
apply/sign-off policy) and D13 (document-only scope: DOCX/MD/TXT/HTML, PDF
read-only, no PPTX/XLSX). v1.2, 2026-11-03, rewrite D12 as command-level rewrite
defaults: `review`/`check` audit only, `rewrite` proposal/redline, `fix` complete
revised copy plus diff, and `fix --in-place` as the only explicit write path.
