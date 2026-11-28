# Doc-Harness System Design

> Status: v0.1 implemented; v0.2/v0.3 planned. This document separates **implemented**
> from **planned** explicitly.
>
> Audience: maintainers, contributors, integrators, reviewers, and operators.
>
> Decision log and open review gaps: [system-design-decisions.md](system-design-decisions.md).
>
> **2026-11-15 implementation note:** the shipped v0.1 CLI is
> `audit/ledger/diff/facts/claims/review/rewrite/apply/signoff`. Text below that
> mentions `fix`/`check` describes the planned D12 authoring UX, not the current
> CLI. `rewrite` verifies an external candidate; `apply` writes a copy unless an
> explicitly signed `--in-place` is used. See [CLI reference](../reference/cli.md).

## 1. Summary

Doc-Harness is an **audit-first toolchain** for Chinese technical documents:
technical proposals, architecture docs, white papers, review materials, standards,
and technical decision/delivery materials.

The problem is not that AI-generated documents are ungrammatical. The problem is
that they are often **fluent but untrustworthy**: claims without evidence, numbers
without baselines, roadmaps without owners, recommendations that contradict the
document's own analysis, and sections that satisfy a template while saying nothing.

Doc-Harness is designed to audit:

1. **Facts and evidence** (v0.2): numbers, dates, units, sources, negations, risks.
2. **Arguments and decisions** (v0.1 partial; v0.2 full): claim-evidence links,
   roadmap executability, cross-section contradictions, empty advice.
3. **Genre and reader task** (v0.1 partial): required elements, structure freedom,
   decision request, actionability.
4. **AI-era writing quality** (v0.1 diagnostic): lexical, syntactic, structural,
   cognitive, and translationese signals, with context suppression.
5. **Readability and information architecture** (v0.1 scores; v0.2 findings):
   rhythm, scanability, section paths.

v0.1 implements the deterministic subset: roadmap/plan executability, outline and
genre required elements, AI-tell signals, and readability/IA scores. Fact ledger,
claim graph, LLM argument audit, and rewrite/fidelity diff are v0.2.0; ledger-lite and diff are v0.2.0-beta.

It outputs a typed `AuditReport` and, when needed, a command-specific rewrite
artifact. Defaults are defined per command (D12): `review`/CI `check` audit only;
`rewrite` returns a proposal/redline; `fix` returns a complete revised copy plus
diff, change summary, and fact-drift report; `diff` is read-only. Only explicit
`fix --in-place` writes the source, after confirmation, backup, and L2/L3
sign-off where required.

### Release shape

| Release | Scope | Status |
|---|---|---|
| v0.1 | Deterministic audit, typed report, CLI, synthetic smoke | **Implemented** |
| v0.2.0-beta | `diff`, ledger-lite, roadmap + one argument rule, CLI, 10 cases | Planned |
| v0.2.0 | Claim graph, MiniCheck, genre profiles, LLM argument/L3, command-level rewrite defaults, MCP, 30 cases | Planned |
| v0.3 | 300-case frozen test, Word/Feishu/editor integrations, domain packs, enterprise deployment | Planned |

## 2. Goals and non-goals

### Goals

1. Make technical documents **verifiable and decision-ready**, not merely fluent.
2. Give every P0 finding a **span and evidence**, and every finding a **severity,
   confidence, and rule ID**. v0.1 does not yet enforce P0 span/evidence for
   outline findings; #4 owns that contract gate.
3. Separate **audit** from **apply** with command-level defaults (D12):
   `review`/`check` audit only; `rewrite` proposes a redline; `fix` returns a
   complete revised copy without touching the original; `diff` is read-only.
   Only explicit `fix --in-place` writes, and L2/L3 require a signed apply.
4. Make the engine **deterministic-first**, model-agnostic, and local-first.
5. Reuse community components for parsing, NLP, linting, fact-checking, MCP, and
   evaluation instead of rebuilding them.
6. Build a **public benchmark** before claiming quality.

### Non-goals

- A humanizer, detector-evasion tool, or “undetectable AI” product.
- A blind, one-click rewriter that overwrites the source. Command-level rewrite
  defaults are in scope (D12); silent auto-apply is not. `fix --in-place` is the
  only write path and is always explicit.
- A general-purpose document editor or CMS.
- An authorship detector. `template_risk` is an editorial diagnostic, not proof of
  AI authorship.
- A system that fabricates facts, sources, examples, or experience in order to look
  specific.

## 3. Users and use cases

| User | Job | Input | Output |
|---|---|---|---|
| Technical writer | Improve a draft before review | `.docx` / `.md` | report + proposed fixes |
| Author / proposal owner | Rewrite with facts locked | DOCX / Markdown | `fix` revised copy + diff; original unchanged; DOCX copy-only (Track Changes, `--in-place` refused); Markdown `fix --in-place` explicit |
| Architect / tech lead | Check a proposal is executable | proposal / architecture doc | P0/P1 findings, decision gaps |
| Documentation team | Audit AI-generated drafts | draft | fact, genre, AI-tell findings |
| Standards / compliance | Check mandatory sections and risks | standard / PRD | genre-contract findings |
| CI / MCP client | Automate document checks | file path or text | JSON report / MCP result |

Primary use cases:

1. **Single-document audit**: “Is this document usable as-is?”
2. **Rewrite/fidelity diff**: “Did the rewrite preserve facts and arguments?”
3. **Outline expansion**: “Turn an outline into a draft without inventing facts.”
4. **Review support**: “What must be fixed before the decision meeting?”
5. **Rewrite assist**: “Show me the redline, lock the facts, and let me accept the
   changes one by one.”

## 4. Requirements

### 4.1 Functional requirements

- Ingest `.docx`, `.md`, `.txt`, `.html` as writable inputs. PDF is read-only
  audit/ingest through an adapter and is **not implemented in v0.1**; it is never
  a rewrite target. No PPTX or XLSX support (D13). See the
  [format matrix](../reference/formats.md) and the table below.
- Accept audience/purpose input; detect genre, outline mode, and required elements.

#### 4.1.1 Input format matrix

| Format | Read / audit | Write / apply | v0.1 status |
|---|---|---|---|
| `.docx` | yes | yes; `fix` writes a Track Changes copy; `fix --in-place` is refused with `E_DOCX_IN_PLACE` (v0.2) | Writable |
| `.md` / `.markdown` | yes | yes; `fix` writes a revised copy by default, `fix --in-place` is explicit | Writable |
| `.txt` / `.text` | yes | yes; `fix` writes a revised copy by default, `fix --in-place` is explicit | Writable |
| `.html` / `.htm` | yes | yes; `fix` can produce a candidate copy, but apply is fail-closed with `E_HTML_APPLY_PENDING` | Not writable (apply fail-closed) |
| `.pdf` | read-only audit/ingest only | **no** | **Not implemented**; read-only adapter planned v0.2 |
| `.pptx`, `.xlsx`, other | no | no | Unsupported; `E_UNSUPPORTED_FORMAT`, exit 2 |

PDF returns `E_FORMAT_READ_ONLY` (exit 2) with an actionable message until the
read-only adapter lands; unsupported extensions return `E_UNSUPPORTED_FORMAT`
(exit 2). The whitelist is enforced before extraction and rechecked in the
vendored extractor. No silent skip and no PPTX/XLSX parser in the core.

- Run deterministic rules for roadmap executability, outline/plan smell, genre
  required elements, and AI-era writing signals.
- Emit a schema-valid `AuditReport` in JSON and Markdown.
- Provide stable CLI exit codes for pass/warn/fail/needs_human.
- v0.2.0-beta: ledger-lite (facts with spans/sources); v0.2.0: full claim graph.
- v0.2.0: run opt-in LLM argument audits with calibration and abstention.
- v0.2.0: expose read-only MCP tools plus `rewrite_document`, which returns the
  complete revised content and diff; MCP never writes source files by default.
- v0.2.0: command-level rewrite defaults (D12): `review`/`check` audit only;
  `rewrite` returns a proposal/redline; `fix` returns a complete revised copy plus
  diff, change summary, and fact-drift report while leaving the original
  byte-identical; `diff` is read-only; only explicit `fix --in-place` writes
  (Markdown/TXT; HTML apply is fail-closed with `E_HTML_APPLY_PENDING`), and
  L2/L3 require a signed apply. DOCX is copy-only with
  Track Changes: `--in-place` is refused with `E_DOCX_IN_PLACE`, and the original
  is unchanged.
- v0.2.0: GitHub Action / SARIF for CI.
- v0.3: Word/Feishu/editor integrations (VS Code, Word, Feishu) and domain packs;
  DOCX Track Changes copy is already part of the v0.2.0 rewrite path.

### 4.2 Non-functional requirements

| Requirement | Target |
|---|---|
| Determinism | D0: same input + rule bundle → same normalized report (except IDs/timestamps); D1/D2 findings carry a class and reproducibility flag (D6) |
| Report contract | Pydantic v2 single source; generated JSON Schema |
| Performance | Deterministic 10k-char audit p95 < 2s (target; not yet measured). Current CI gate is a single 50k-char <5s ceiling, not a p95. |
| CI feedback | PR hot cache 3–5 min; hard ceiling 8 min |
| Privacy | Local-first; no private docs in repo/CI/logs |
| Extensibility | Rules, parsers, judges, and genre profiles are plugins |
| Observability | Rule/model/prompt versions, cost, latency, degraded state |
| License | Apache-2.0 code; CC-BY-4.0 docs; no unlicensed vendor in public builds |

### 4.3 Constraints

- Private documents must not enter the public benchmark or CI artifacts.
- `tech-deai` vendored rules are Apache-2.0 under the project-owner authorization
  recorded in `NOTICE` for issue #11; public artifacts pass the license gate.
- GPL/AGPL code (e.g., Marker, PyMuPDF) must not enter the core.
- The engine must work offline; LLM use is opt-in.

## 5. System context

```mermaid
flowchart LR
    Author["Author / reviewer"] --> CLI["doc-harness CLI"]
    CI["CI / GitHub Action"] --> CLI
    MCPClient["MCP client / IDE"] --> MCP["doc-harness MCP server"]
    CLI --> Engine["Audit engine"]
    MCP --> Runtime["Agent runtime"]
    Runtime --> Engine
    Engine --> Report["AuditReport JSON / Markdown"]
    Engine -. optional .-> LLM["LLM judge"]
    Engine -. optional .-> Sources["Internal KB / Crossref / GitHub"]
    Bench["Benchmark / evals"] --> Engine
```

Trust boundaries:

- **Documents are untrusted input.** Assume malicious/oversized content.
- **LLM providers are optional and untrusted.** No private data without explicit
  configuration and redaction.
- **External evidence sources are untrusted.** Claims must be linked, not blindly
  trusted.
- **Private corpora stay local.** Public benchmark data is synthetic or licensed.

## 6. Logical architecture

```mermaid
flowchart TD
    subgraph Interfaces["Interfaces"]
        CLI["CLI"]
        MCP["MCP server (v0.2)"]
        Skill["Skill / editor integrations (v0.3)"]
    end
    subgraph Runtime["Agent runtime (v0.2)"]
        Orchestrator["Orchestrator / state machine"]
        Roles["Profile · Ingest · Ledger · Diagnose · Argue · Genre · Propose · Verify · Report"]
    end
    subgraph Engine["Audit engine"]
        Ingest["Ingest"]
        Rules["Deterministic rules"]
        Ledger["Fact/claim ledger (v0.2)"]
        Argument["Argument audit (v0.2)"]
        Genre["Genre profiles"]
        Report["Report builder"]
    end
    Contracts["Pydantic contracts + generated schema"]
    CLI --> Engine
    MCP --> Runtime
    Skill --> MCP
    Runtime --> Engine
    Engine --> Contracts
    Runtime --> Contracts
```

Four layers:

1. **Engine**: deterministic contracts, rules, report. Model-independent.
2. **Agent runtime**: state machine, roles, typed handoffs, human sign-off (v0.2).
3. **MCP server**: read-only tools + proposal tool (v0.2).
4. **Interfaces**: CLI, Skill, editor integrations; GitHub Action/SARIF is v0.2.

## 7. Package and component design

| Package | Responsibility | Status | Boundaries |
|---|---|---|---|
| `doc-harness-contracts` | Pydantic models, schema version, errors | v0.1 | No audit logic; no I/O |
| `doc-harness-audit` | Engine, CLI, ingest, deterministic rules, render | v0.1 | No MCP; no editor UI |
| `doc-harness-runtime` | Orchestrator, roles, state, tools, budget | v0.2 | No rule implementations |
| `doc-harness-mcp` | MCP tools/resources/prompts, async jobs | v0.2 | Read-only by default |
| `doc-harness-benchmark` | Cases, runner, human ratings, reports | v0.2 | Public/private split |
| `doc-harness-integrations` | VS Code, Word/Feishu adapters | v0.3 | Thin adapters |
| `.github/actions/doc-harness` | GitHub Action / SARIF | v0.2 | CI only; no domain logic |
| `skills/doc-harness` | Portable playbook for agents | Planned | No business logic |

Current tree:

```text
packages/
  doc-harness-contracts/src/doc_harness/contracts/
  doc-harness-audit/src/doc_harness/audit/
    cli.py  engine.py  api.py  config.py
    ingest/  rules/  render/  _vendor/
benchmark/public/  benchmark/private/  schema/v1/
docs/  examples/  scripts/  tests/
```

## 8. Data contracts

`doc-harness-contracts` is the single source of truth. JSON Schema is generated, not
hand-written.

### 8.1 AuditReport v1 (implemented)

- `schema_version`, `report_id`, `created_at`
- `document`: path, genre, audience, purpose, sha256, chars, language
- `engine`: name, version, ruleset, mode
- `verdict`: `pass | warn | fail | needs_human`, summary, confidence, quadrant,
  `l3_required`, `human_signoff_required`
- `dimensions`: fact fidelity, argument, genre, AI tells, readability, information
  architecture
- `issues`: severity, layer, title, why, fix, span, evidence, `needs_human`,
  confidence, `rule_id`, tags
- `l3_proposals`: action, reason, steelman, counterargument, proposal,
  facts-to-preserve, sign-off
- `needs_human`, `limitations`, `artifacts`

`document.sha256` in v1 is currently the hash of normalized extracted text, not
the raw file bytes. It is not a file identity. v0.2 adds `file_sha256` and
`text_sha256`; until then, consumers must not use the v1 field for provenance.

### 8.1.1 Table content (implemented)

Table rows and cells never become facts or claims, so the fact graph, the claim
graph and the truth report each carry a `limitations` line saying how much
content was skipped. The counts come from the block map rather than from
re-reading the rendered text:

- DOCX arrives one block per cell, so rows and cells are counted per owning
  table; two tables with the same geometry still count separately.
- Markdown and HTML rows are split on unescaped `|` outside inline code, so
  `a \| b` is one cell and a code span closes only on the backtick run that
  opened it. Cell text kept by the extractor escapes these characters.
- A delimiter row is skipped only where GFM allows one (the header position or
  directly below it), so a data row of dash placeholders still counts.
- An empty cell carries no content and is not counted as a cell for either
  shape. A blank source row is counted for row-shaped inputs; structured
  extractors drop all-blank rows before the block map exists, so the count
  cannot include them there.

### 8.2 v0.2 additions (planned)

- `coverage`: audited/partial/not_audited/skipped per dimension, scope, truncation.
- `policy`: versioned fail-on, evidence requirements, FP budget, waivers, LLM/privacy.
- `run`: engine/rules/profile/model/prompt hashes, seed, input SHA, budget, degraded.
- `SpanV2`: block ID, intra-block offsets, document offsets, quote hash, section path,
  table cell. Coordinate and normalization rules: decision D3.
- `Issue`: fingerprint, lifecycle status, first/last seen.
- `FactLedger`, `ClaimGraph`, `ChangeLog`.

### 8.3 Versioning

- Package SemVer and schema version are independent.
- Additive fields within a schema major are allowed; breaking changes require an RFC
  and a major schema version.
- **v0.2 target schema is `2.0.0`.** `coverage`, `policy`, `run`, and `SpanV2`
  change required/optional semantics, so they are not treated as additive. RFC-0001
  (#4) owns the final decision.
- **v1 compatibility (planned):** the v2 reader will accept v1 reports and upcast
  them: missing `coverage` → `not_audited`/`partial`; missing block IDs → quote-hash
  fallback; missing issue lifecycle → `legacy`. Migration fixtures will live in
  `tests/fixtures/schema/v1-to-v2/`; they are not implemented yet.
- v0.2 hard constraint: `not_audited` cannot produce `pass`. v0.1 uses
  `not_applicable` and does **not** yet block `pass`; tracked in #4.

## 9. Core flows

### 9.1 v0.1 single-document audit

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI
    participant I as Ingest
    participant R as Rules
    participant B as Report
    U->>C: doc-harness audit file --genre
    C->>I: extract text and blocks
    I-->>C: blocks and spans
    C->>R: deterministic analysis
    R-->>C: findings, scores, limitations
    C->>B: build AuditReport
    B-->>C: JSON/Markdown
    Note over C: compute exit code
    C-->>U: report + exit code
```

No LLM, no network, no source writes.

### 9.2 v0.2 full audit (planned)

```mermaid
sequenceDiagram
    participant C as CLI/MCP
    participant O as Orchestrator
    participant P as Profile
    participant L as Ledger
    participant D as Diagnose
    participant A as Argue
    participant G as Genre
    participant V as Verify
    participant H as Human
    C->>O: audit(document, policy)
    O->>P: genre/audience/purpose
    O->>L: facts/claims/spans
    O->>D: deterministic + semantic findings
    O->>A: claim-evidence, roadmap, contradictions
    O->>G: required elements, reader task
    A-->>O: L3 proposals (steelman, counterargument)
    O->>V: fidelity and over-edit checks
    V-->>O: pass/warn/needs_human
    O-->>H: L3 proposal + sign-off request
    H-->>O: approve/reject + rationale
    O-->>C: AuditReport + change log
```

### 9.3 Rewrite/fidelity diff (planned)

Source + rewrite → extract protected facts → compare numbers/dates/units/negations/
sources/risks → semantic audit → over-editing check → verdict. The engine never
writes the rewrite itself. `diff` is read-only; it never mutates either file.

### 9.4 L3 lifecycle (planned)

```text
finding → L3 proposal → steelman → counterargument → human sign-off
        → change log → optional external apply → rescan
```

If sign-off is missing, the proposal remains a proposal. Rejected proposals stay in
the report; they are not silently dropped. Applying an L2/L3 proposal is a separate
signed action; the engine never auto-applies it.

### 9.5 MCP flow (planned)

```text
client → tool call → allowlist/size check → runtime → artifact store → typed result
```

Tools are read-only except `rewrite_document`, which returns complete revised
content plus a diff and is still read-only by default. No tool writes source files
unless `allow_write=true` is present and, for L2/L3, a signed apply is also
present (D12).

### 9.6 Command-level rewrite and apply policy (v0.2.0)

```text
review / CI check ── audit only, no write
rewrite ──────────── proposal/redline, no write
fix ──────────────── complete revised copy + diff + summary + fact-drift, original unchanged
fix --in-place ───── explicit: confirmation + backup → write → diff + audit; L2/L3 signed apply
diff ─────────────── read-only source-vs-revision drift report
MCP rewrite_document complete revised content + diff; write only with allow_write=true
                      and, for L2/L3, a signed apply
```

- `review` and CI `check` audit only; they never write source or revision files.
- `rewrite` returns a proposal/redline, not a full document, and writes nothing.
- `fix` (author-facing) returns a complete revised copy, unified diff, change
  summary, and fact-drift report. The original file is byte-identical. L3 changes
  are included but marked and block publish until human sign-off.
- `fix --in-place` is the only source-writing path (Markdown/TXT; HTML apply is
  fail-closed with `E_HTML_APPLY_PENDING`). It requires
  confirmation and a backup; L2/L3 require a signed apply. DOCX is copy-only with
  Track Changes: `--in-place` is refused with `E_DOCX_IN_PLACE` and the original
  hash is unchanged. `--output` always writes a new file. Never a silent overwrite.
- `diff` is read-only; it never mutates either file.
- `rewrite` and `fix` are separate commands for separate intents; neither is the
  other's fallback.
- PDF is read-only; it has no apply path.

## 10. Rule engine

### 10.1 Registry (v0.2)

Each rule has:

```yaml
id: DH-ARG-ROADMAP-001
name: Unexecutable roadmap
dimension: argument
layer: L4
severity: P0
requires_llm: false
version: 1
fixtures: [tests/fixtures/rules/arg-roadmap-001.md]
false_positive_note: "A public strategy document may omit owners by design."
status: active
```

ID convention: `DH-<DIM>-<CAT>-<NNN>` (e.g. `DH-FACT-NUM-001`,
`DH-ARG-CLAIM-001`, `DH-GEN-REQ-001`, `DH-AI-SYN-001`). IDs are never reused;
deprecated rules keep their ID with `status: deprecated`.

### 10.2 Severity policy

- **P0**: blocks delivery/decision; needs evidence + span; cannot be triggered by an
  AI-tell signal alone.
- **P1**: fix before external use.
- **P2**: diagnostic/optional; grouped and ranked.

### 10.3 Context suppression

Soft words and AI-tell patterns are suppressed when:

- part of a technical compound (`开源生态`, `缓存机制`, `持续集成`);
- followed by a concrete object/number (`优化接口延迟`);
- inside headings, tables, quotes, or formal definitions;
- allowed by a genre profile.

The v0.1 scanner keeps total/effective/suppressed counts internally (including
suppressed hits); `AuditReport` v1 exposes only effective findings. v0.2 adds the
counts to the report (#4).

### 10.4 Lifecycle

`proposed → active → deprecated`. A rule PR needs a fixture, expected span/severity,
a false-positive note, a negative fixture, a regression test, and a benchmark delta
or an explicit no-public-case-change baseline.

Pipeline order, dedupe/fingerprint, severity aggregation, suppression/waiver
precedence, and truncation coverage are decision D7.

## 11. Agent runtime (v0.2)

### 11.1 State machine

```text
ingest → profile → ledger → diagnose → argue → genre → propose → verify → report
```

Each phase has typed input/output, a budget, a timeout, a failure mode, and a
degraded path. The runtime is resumable from a run directory. CLI and MCP must
share one application path (D1); the recommended v0.2.0-beta walking skeleton is D10.

### 11.2 Roles

| Role | Responsibility | Hard boundary |
|---|---|---|
| Profile | genre/audience/purpose/required elements | cannot invent requirements |
| Ingest | blocks/tables/comments/spans | cannot silently drop content |
| Ledger | facts/claims/evidence links | cannot judge truth alone |
| Diagnostician | find issues | cannot rewrite |
| Argument auditor | claim-evidence, roadmap, contradictions, L3 | cannot delete author thesis |
| Genre auditor | contract compliance | cannot require whole-doc elements from a section |
| Style auditor | AI-era signals | cannot decide verdict alone |
| Adversarial critic | residual tells/over-editing | cannot approve its own work |
| Fidelity auditor | fact drift veto | cannot rewrite |
| Reader advocate | decision/actionability | cannot judge prose quality |
| Report writer | render report | cannot change findings |

### 11.3 Handoffs and independence

- Handoffs use a typed artifact plus a `HANDOFF v1` YAML index with base SHA and
  artifact hashes. Free-text handoff is not a contract.
- Author and reviewer are different sessions/identities.
- Reviewer writes findings before reading the author summary.
- Agent review is advisory; it is never human sign-off.
- High-risk changes need two humans outside the author, including one external expert.

### 11.4 Failure and degradation

| Failure | Response |
|---|---|
| Parse error | report `not_audited`, include limitation |
| Unsupported format | `E_UNSUPPORTED_FORMAT` (exit 2); actionable error, no silent skip |
| PDF input | `E_FORMAT_READ_ONLY` (exit 2); read-only adapter not implemented, no apply path |
| Budget/timeout | partial report, `degraded=true` |
| LLM refusal/timeout | fall back to deterministic findings; no P0 from LLM alone |
| Missing evidence | `needs_human` / `needs_source`; never fabricate |
| Fact drift | reject rewrite; return to author |

## 12. Fact and claim subsystem (v0.2)

- **Facts**: numbers, dates, units, percentages, ranges, negations, modalities,
  conditions, sources, risks, entities, table cells, code, links.
- **Claims**: metric, causal, comparison, requirement, roadmap, risk, status,
  recommendation.
- **Evidence**: source, quote, span, confidence, freshness, attribution.
- **Adapters**: MiniCheck/FActScore/SelfCheckGPT/RAGAS/ProvenanceGuard; no custom
  factuality model.
- **Cross-section consistency**: the same metric/date/unit/owner must not conflict
  across sections; report both spans.
- **Abstention**: if evidence is missing or ambiguous, return `needs_source`/`abstain`,
  not a confident verdict.

## 13. Argument audit and L3 governance (v0.2)

Rules:

- `DH-ARG-CLAIM-001`: decision-relevant claim without evidence.
- `DH-ARG-ROADMAP-001`: roadmap missing owner/dependency/gate/stop/rollback.
- `DH-ARG-CONTRADICT-001`: plan contradicts diagnosis/resources/timeline.
- `DH-ARG-EMPTY-001`: empty advice (no object/condition/cost/owner).
- `DH-ARG-DECISION-001`: decision material missing request/options/criteria.

L3 proposal requirements:

- steelman: strongest version of the author argument;
- counterargument/alternatives;
- facts-to-preserve;
- action (`delete/replace/restructure/mark_needs_author`);
- human sign-off record using `docs/process/signoffs/TEMPLATE.md`, including signer
  role, decision, time, scope, dissent, expiry, and rollback;
- change log linking issue → proposal → sign-off → diff. A new commit after the
  signed head invalidates the sign-off until re-signed.

Sign-off trust levels, record fields, and invalidation rules are decision D4. A
local Markdown record is S0 (intent only), not proof of human approval.

Over-editing is measured and gated; L3 cannot be applied by the engine.

## 14. Genre profiles (v0.2)

Genre profiles are versioned YAML, not engine if/else:

- required elements;
- section scope (whole-document vs section);
- weights and severity overrides;
- waivers;
- reader tasks;
- outline vs finished-document rules.

Known profiles: proposal, architecture, white paper, analysis, decision material,
standard, PRD, report, discussion, brainstorm. Unknown genre → `needs_human`.

## 15. Security, privacy, and license

### 15.1 Untrusted input

Concrete controls and required tests are in decision D8. The minimum set:

- DOCX zip bombs, XXE, macros/OLE, external relationships, path traversal.
- Prompt injection in document text, comments, or hidden text.
- MCP path allowlists, size limits, timeouts, no network by default.
- No source writes from audit tools.

### 15.2 Privacy

- Local-first; no upload by default.
- Private corpora are gitignored and never used in CI or uploaded artifacts.
- Reports keep hashes/IDs, not document text, in logs.
- LLM use is opt-in, with provider/privacy configuration and redaction.

### 15.3 License

- Code: Apache-2.0. Docs/synthetic examples: CC-BY-4.0 (`LICENSE-docs`).
- `tech-deai` vendored rules are Apache-2.0 under the authorization recorded in
  issue #11; see the license inventory and `NOTICE`.
- Avoid GPL/AGPL code in the core (e.g., Marker, PyMuPDF).

## 16. Observability, cost, and performance (v0.2 target)

v0.1 only writes `--json`/`--markdown`; it does not persist run traces, budgets, or
cost. The following is the v0.2 target:

- Every run records: run ID, engine/rules/profile/model/prompt versions, input hash,
  budget, token/cost, latency, degraded state.
- Metrics: P0 recall/precision, false positives per document, over-editing rate,
  reader-task time, needs_human precision, L3 acceptance, cost p50/p95.
- Deterministic 10k-char p95 < 2s is a **target**, not a measured result; the
  current CI gate is a single 50k-char run under 5s.
- LLM audit p95 < 90s and cost ≤ ¥1/document are **v0.2 targets**, not yet measured.

## 17. Run artifacts and storage (v0.2 target)

v0.1 writes only `--json`/`--markdown`; it has no run directory or trace. The
following is the v0.2 target layout:

```text
.doc-harness/runs/<run_id>/
  source.txt
  doc-profile.json
  fact-ledger.json        # v0.2
  claim-graph.json        # v0.2
  scan-before.json
  findings.json
  l3-proposals.json
  rewrite-proposal.json   # v0.2.0: `rewrite` proposal/redline, no source write
  fix/
    revised.*              # v0.2.0: complete revised copy from `fix`
    change-summary.json    # what changed and why
    fact-drift.json        # protected-fact comparison
    fix.diff               # unified diff; original unchanged
  apply-log.json          # only after an authorized `fix --in-place`
  backup/                 # original source copy before apply
  change-log.json         # only for proposals/applications
  report.json
  report.md
  trace.jsonl
```

Artifacts are versioned by run. `review`, `rewrite`, `fix`, and `diff` runs never
mutate the source; an authorized `fix --in-place` writes after a backup and
records the original hash. L2/L3 writes require a signed apply.

## 18. Deployment and operations

- **Local CLI** (v0.1): `uv run doc-harness audit`; v0.2.0 adds `diff` and
  command-level rewrite commands: `review`, `rewrite`, `fix`, and explicit
  `fix --in-place`.
- **CI** (v0.2): GitHub Action / `--fail-on` / SARIF.
- **MCP** (v0.2.0): stdio first; streamable HTTP later; read-only default. Trust
  boundary and controls: decision D8. No source writes without explicit
  `allow_write=true` and a signed apply.
- **Private deployment** (v0.2/v0.3): local/on-prem; no SaaS requirement.
- **Release (v0.2+)**: release-please, TestPyPI dry run, PyPI Trusted Publishing,
  sigstore, SBOM, checksums, rollback plan. v0.1 has no release automation.

## 19. Testing and benchmark

- Unit: contracts, rules, suppression, parser fixtures.
- Integration: CLI (v0.1); MCP tools and run artifacts (v0.2 planned).
- E2E: clean wheel install, sample audit, exit codes.
- Golden: normalized reports for a fixed corpus.
- Mutation/gaming: changed number/unit/negation/source/risk; fake gate words.
- Benchmark: Sprint 2 beta = 10 cases; Sprint 3 = 30 dev cases; 300 frozen cases
  are the v0.3.0 exit. Human ratings, baselines, Wilson CIs. Measurement model
  (unit, matching, annotation, power): decision D5.
- Sprint 3 intermediate gate: P0 recall ≥0.85, precision ≥0.80.
- Final gates: P0 recall ≥0.90, precision ≥0.85, required elements ≥0.90, false
  positives ≤0.15/doc, over-editing ≤5%, reader task +20%.

## 20. Roadmap

| Release | Scope | Status |
|---|---|---|
| v0.1 | Deterministic audit, typed report, CLI, synthetic smoke | Implemented |
| v0.2.0-beta | `diff` + ledger-lite + roadmap + one argument rule + CLI + 10 cases | Planned (Sprint 2) |
| v0.2.0 | Claim graph + MiniCheck + genre + argument/L3 + command-level rewrite defaults + MCP + 30 cases | Planned (Sprint 3–4) |
| v0.3 | 300-case frozen test, Word/Feishu/editor integrations, domain packs, enterprise deployment | Planned |

Sprint 1 issues: [#4](https://github.com/Agentic-Harness-Stack/doc-harness/issues/4) –
[#12](https://github.com/Agentic-Harness-Stack/doc-harness/issues/12); plan in
[PLAN](../process/PLAN.md).

## 21. Risks and open questions

| Risk | Mitigation |
|---|---|
| Third-party license drift | inventory + `check_licenses.py`; keep vendor NOTICE |
| LLM cost/instability | deterministic first; small models; cache; pin/version; abstain |
| Benchmark validity | 30/300 cases, human ratings, frozen test, no SOTA claims |
| Single maintainer | agent roles + independent review; bootstrap rules; second maintainer |
| Scope creep | Sprint gates; one big bet; explicit non-goals |
| False positives erode trust | FP budget, negative fixtures, context suppression, grouped P2 |
| Over-editing | L3 sign-off, facts-to-preserve, over-editing metric ≤5% |
| Users expect direct rewrite | `fix` default returns a complete revised copy without touching the source; `rewrite` is proposal/redline; only explicit `fix --in-place` writes; D12 |

Open questions are tracked in the decision log with owners, target sprints, and
acceptance tests:

1. Publish a root meta package `doc-harness` or only `doc-harness-audit`?
2. MCP transport priority: stdio first, then HTTP?
3. Word vs Feishu vs VS Code integration order?
4. Which LLM providers are allowed for private deployments?
5. How to fund/maintain the 300-case benchmark?

The architectural gaps that block Sprint 1 (single application path, fact/claim
ontology, span coordinates, sign-off trust, benchmark measurement, determinism)
are D1–D6 in the decision log.

## 22. Appendices

### Rule ID convention

`DH-<DIM>-<CAT>-<NNN>`

- DIM: `FACT`, `ARG`, `GEN`, `AI`, `READ`, `IA`
- CAT: short category (`NUM`, `ROADMAP`, `REQ`, `SYN`)
- NNN: zero-padded sequence, never reused

### Abridged report example (required document/engine fields omitted)

```json
{
  "schema_version": "1.0.0",
  "verdict": {"status": "fail", "l3_required": true},
  "dimensions": [{"id": "argument", "status": "fail"}],
  "issues": [{
    "severity": "P0",
    "layer": "L3",
    "dimension": "argument",
    "title": "不可执行的计划/路线图",
    "why": "缺少负责人/依赖/停止条件",
    "fix": "改为 gate/owner/dependency/criteria/stop",
    "needs_human": true
  }]
}
```

### Glossary

- **Claim**: a statement that can be supported or refuted.
- **Evidence**: source, quote, data, or test supporting a claim.
- **L1/L2/L3**: expression edit / structural rewrite / substantive rewrite.
- **L3 proposal**: a proposed deletion/replacement requiring human sign-off.
- **Rewrite assist**: command-level defaults in D12: `review`/`check` audit only;
  `rewrite` proposal/redline; `fix` complete revised copy + diff; only explicit
  `fix --in-place` writes.
- **Apply**: a separate, explicitly authorized action. Only `fix --in-place` for
  Markdown/TXT (or an authorized MCP write) writes; HTML apply is fail-closed;
  L2/L3 require sign-off.
  DOCX is copy-only with Track Changes and refuses `--in-place`.
- **Document-only scope**: DOCX/MD/TXT/HTML writable; PDF read-only; no PPTX/XLSX (D13).
- **Genre contract**: required elements and structure freedom for a document type.
- **Effective hit**: a finding counted after context suppression.
- **Over-editing**: unjustified change to facts, claims, or author intent.

---

Revision history: v1.1, 2026-11-02, clarify v0.1 vs v0.2, schema 2.0.0 migration, L3 sign-off, and benchmark gates. v1.2, 2026-11-02, add the decision log, unify CI release mapping, clarify performance evidence and document hashing, and mark the v2 reader as planned. v1.3, 2026-11-03, add D12 rewrite assist and D13 document-only scope; no PPTX, PDF read-only, Track Changes apply, and explicit apply/signoff semantics. v1.4, 2026-11-03, add the input format matrix and stable `E_UNSUPPORTED_FORMAT` / `E_FORMAT_READ_ONLY` errors; PDF read-only remains unimplemented. v1.5, 2026-11-03, align D12 with command-level rewrite defaults: `review`/`check` audit only, `rewrite` proposal/redline, `fix` revised copy + diff, explicit `fix --in-place`, MCP `rewrite_document`.
