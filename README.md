<div align="center">
  <img src="docs/assets/doc-harness.png" alt="Doc-Harness" width="112" />
</div>

# Doc-Harness

**English** | [Chinese](README.zh-CN.md)

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**Audit first. Then fix it.**

**You used AI to draft this. Run Doc-Harness before you send it to your tech lead.**

**Does your technical document survive a hard review?**

Doc-Harness is an audit-first tool for Chinese technical documents. v0.1 ships
`audit`, `ledger`, `diff`, `facts`, `claims`, `review`, `truth`, `rewrite`,
`apply`, and `signoff`. `truth` is a read-only grounding and internal-consistency
report; it does not verify external truth. `apply` writes the verified candidate
as a copy by default; explicit `--in-place` requires signed approval and a
verified backup. DOCX writes Track Changes; HTML apply is fail-closed. Before a
review, decision meeting, or publication, it finds the parts that look
professional but do not actually work.

For tech leads, architects, documentation teams, and reviewers.

`What` · `Demo` · `Quickstart` · `Status`

After install: `uv run doc-harness audit examples/quickstart/sample.md --genre proposal`

<div align="center">
  <img src="docs/assets/agentic-harness-stack-hero.jpg" alt="An agent at work inside a locked, policy-controlled enclosure" width="720" />
</div>

## Have you seen documents like this?

- A confident conclusion with no data, baseline, or source.
- A roadmap that looks reasonable, but nobody knows who owns it, what it depends
  on, what success means, or when to stop.
- A recommendation that contradicts the document's own evidence.
- A decision memo that never asks for a decision.
- A section that is generic: no specific object, action, or result.

The common pattern: **fluent text, unusable information.**

Chinese technical writing has its own failure modes: translationese, officialese,
template language, and “correct but useless” statements. Generic English tools
miss them. Doc-Harness is built for this kind of document.

It is not here to make text sound more human. It is here to find what prevents a
document from being **verifiable, decision-ready, and deliverable**.

## Core scenario

An ordinary engineer uses AI to draft a design doc or proposal. It reads well and
looks visibly AI-generated; its numbers and conclusions have no source. Rewriting
it takes hours, and it still feels risky to send to the tech lead.

Doc-Harness targets that gap: the goal is a leadership-ready document after
review; this is not a v0.1 shipped claim.

- It extracts claims and facts, checks internal consistency and source presence
  where implemented, and reports unverifiable gaps as `partial`/`not_applicable`
  plus `limitations`; `truth` reports the skeleton as `not_audited`; external truth checking is v0.2.
- It diagnoses AI style with dosage and genre suppression to reduce false
  positives on legal technical writing (strategy budget ≤0.15 findings/doc, not
  zero);
- It verifies candidate rewrites for fact and claim drift before a tamper-evident
  local `apply`; it does not silently rewrite.

**What v0.1 does not do:** external fact verification, source freshness, semantic
contradiction, full argument audit, auto-rewrite, or detector evasion. Those are
reported as `partial`/`not_applicable` plus `limitations`, not guessed
(`truth` reports `not_audited` in v0.1; external truth checking is v0.2).

## What it does

```text
Read the document → find problems → give a report
                                  ├─ where, why, and what to add
                                  ├─ `facts` / `claims`: typed slots and a claim→fact mention graph
                                  └─ `review` / `rewrite`: read-only audit and verified draft; `apply` writes a copy or a signed in-place update
```

`review` and `rewrite` never write the source. `apply` defaults to a verified
copy; `--in-place` is explicit, requires a signed `SignoffRecord`, makes a
verified backup, and replaces atomically. DOCX writes a copy with Track Changes
via `docx-revisions` and refuses `--in-place` with `E_DOCX_IN_PLACE`; HTML apply
is fail-closed with `E_HTML_APPLY_PENDING`. Blind auto-rewrite remains a non-goal.

## What it outputs

Output depends on the command: `audit` returns an **audit report**; `review`
returns audit + facts + claims, plus a truth payload with `--truth`;
`facts`/`claims` return typed graphs; `truth` returns a read-only grounding
report; `rewrite` returns a verified plan/draft;
`apply` returns an **ApplyResult** and a revised copy with the original untouched.

- a terminal summary;
- `report.json` / `report.md`: problems, locations, reasons, suggestions, severity;
- with `rewrite`, a verified plan/redline: which section changed, why, and what
  to preserve;
- with `apply`, a complete revised copy plus `ApplyResult`; **the original file
  is unchanged unless `--in-place` is explicit**;
- with `diff`, a read-only fact-drift report.

Report files are written only when you pass `--json` / `--markdown`. The source
file is never overwritten by `review`, `rewrite`, or `diff`; `apply` defaults to a
copy, and explicit `--in-place` requires a signed signoff and a verified backup.

## 30-second demo

```text
FAIL  examples/quickstart/sample.md
2 issues · 1 L3 proposal · signoff required
  P0  不可执行的计划/路线图
  P1  体裁必需件可能缺失：风险/应对
```

> Actual output shape from `examples/quickstart/sample.md`: Chinese issue titles,
> P0/P1 severity. See `examples/quickstart/expected_report.json` for the full report.

For text-level findings, the report gives a quote/offset. For missing-content
findings, it names the requirement that failed. Both include:

1. **Why**: the reason, not a matter of taste.
2. **What to do**: add, delete, or restructure.

Text-level findings include a quote/offset in JSON; missing-content findings name
the requirement. Markdown summaries focus on problem, reason, and suggestion.

For a major rewrite, it names the section to restructure and why; `ledger`
provides a checkable facts list (partial), and full fact checking is v0.2.

## What it checks

In plain language, five things:

| Check | Plain-language question | Status |
|---|---|---|
| Facts | Do numbers have a baseline, definition, and source? Were dates, units, or negations changed? | **v0.1 partial** |
| Executable plans | Who owns it, what does it depend on, what counts as success, when should it stop, what does it cost? | **v0.1** |
| Required content | Does a proposal include risks and trade-offs? Does a decision memo include a decision request? | **v0.1 basic** |
| Argument quality | Is the conclusion supported? Does the recommendation contradict the evidence? Is “do both” hiding a missing priority? | v0.2 |
| Writing quality | Empty phrases, repeated structures, translationese, uniform paragraphs, replaceable sections | **v0.1** |

If you came here because “the document sounds too AI-generated”: that is usually a
symptom. The deeper problem is missing facts, missing judgment, and missing
boundaries. Doc-Harness surfaces those first, then the tone.

## An example

Original:

> Phase 1 pilot, Phase 2 scale, Phase 3 full coverage; resources split 70/20/10.

It looks like a plan, but it cannot answer four questions:

- Who owns it?
- What does it depend on?
- What counts as success?
- When should it stop?

Doc-Harness marks this as “roadmap is not executable” and suggests adding an
owner, dependencies, success criteria, stop conditions, and a rollback plan.

**It will not invent those details.** If they are missing, the report says
“needs input”.

## How is this different from a style checker (linter)?

Vale and textlint check wording and style. Doc-Harness checks whether the
document can be used: does the plan have an owner, does the decision memo ask for
a decision, does the proposal include risks and trade-offs, is the conclusion
supported.

## Why not a humanizer or a blind overwriter

| | Generic rewriter | Doc-Harness |
|---|---|---|
| Goal | sound more human, smoother | conclusions supported, plans executable, documents deliverable |
| Unit | sentence | document, section, plan, decision |
| Default action | rewrite in place | `review` audit only; `rewrite` verified draft; `apply` copy without touching the source, explicit signed in-place |
| Facts | may be changed or invented | not modified in v0.1; `ledger` extracts, `audit --ledger` runs candidate rules (partial); full fact checking is v0.2 |
| Major rewrite | overwrite | complete verified copy by default; only explicit signed `apply --in-place` writes |
| Success metric | “sounds human” | fewer missed facts, fewer false positives, less over-editing |

ChatGPT can rewrite, but it may invent facts and cannot give you a repeatable
audit.

No detector evasion. No promise to “pass AI detection”. No invented data, quotes,
cases, or experience.

## Who it is for

- People writing technical proposals, architecture docs, white papers, standards,
  and decision materials;
- Tech leads, architects, and reviewers who review those documents;
- Documentation teams auditing AI-generated drafts;
- Engineering teams that want document checks in CI.

**Not for**: marketing copy, creative writing, detector evasion, or people who
want to overwrite without review and sign-off.

## What works today, and what does not

**v0.1 (current alpha, deterministic, no LLM)**

Works:

- Roadmap / plan executability;
- Outline vs finished document;
- Required content for a document type;
- AI-style writing signals (empty phrases, repeated structures, translationese);
- Readability and scanability;
- Fact ledger (`ledger`): explicit numbers, percentages, dates, units,
  negations, modalities, conditions, and sources, with spans; `audit --ledger`
  adds deterministic candidate rules and marks `fact_fidelity` as `partial`;
- Fact v2 graph (`facts`) and a claim→fact mention graph (`claims`), read-only;
  neither verifies truth or source quality yet;
- Source-vs-rewrite drift (`diff`): protected facts and roadmap markers.

Not yet:

- Full fact checking (truth, freshness, completeness, source quality) —
  `ledger` extracts facts and `audit --ledger` flags candidates, but neither
  verifies them (v0.2);
- Full argument audit: does each conclusion have evidence? (v0.2);
- MCP / editor integrations (v0.2+).

## Quickstart

Install from source (v0.1):

```bash
git clone https://github.com/Agentic-Harness-Stack/doc-harness.git
cd doc-harness
uv sync --all-packages
uv run doc-harness --version
```

Audit the example:

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
# proposal = proposal-style document
```

Use `--genre` for the document type: proposal, architecture, report, standard,
prd, weekly, minutes, summary, academic, discussion, brainstorm. Decision
materials currently use `--genre report` to check the decision request.

Write JSON / Markdown reports for CI:

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience "Technical lead" --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

The sample is designed to fail: see [`docs/reference/cli.md`](docs/reference/cli.md)
for exit codes.

## How it works

```text
document
  │
  ▼
ingest (docx / md / txt / html; PDF rejected with `E_FORMAT_READ_ONLY` in v0.1)
  │
  ▼
rules (plan, required content, writing quality, readability)
  │
  ▼
audit report (problem + location + reason + suggestion)
  │
  └─ major rework: rewrite proposal (L3) → human approval;
     `apply`: verified copy + ApplyResult; `--in-place` explicit and signed
```

- Local-first: no network, no LLM in v0.1; `review`/`rewrite`/`diff` never write the source, `apply` defaults to a copy.
- Reports record engine/rule versions for traceability.
- Reports are structured JSON, ready for CI; MCP and editor integrations are v0.2+.

## Design principles

1. **Facts are never rewritten.** v0.1 extracts a fact ledger and flags
   candidates; full automatic fact checking is v0.2.
2. **Fix bad arguments, don't polish them.** Produce a revised copy or proposal;
   do not hide the problem.
3. **A document type has required content.** Do not delete risks, decisions, or
   verification just to sound human.
4. **Report first, don't silently overwrite.** `review`/`rewrite`/`diff` never
   write the source; `apply` defaults to a copy; only explicit signed
   `apply --in-place` writes, after a verified backup.
5. **No detector theater.** Audit documents; do not optimize authorship detectors.

## Status

- **v0.1.0 (alpha)**: `audit`, `ledger`, `diff`, `facts`, `claims`, `review`,
  `truth`, `rewrite`, `apply`, and `signoff` ship; the `truth` contract/CLI
  skeleton reports every check as `not_audited`; full argument audit and truth
  checking are not done.
- **v0.2.0-beta** (planned): HTML report, roadmap + one argument rule, 10-document
  public benchmark with human ratings.
- **v0.2.0** (planned): full argument audit, document-type packs, LLM argument
  audit, MCP integrations, 30-case public dev benchmark.
- **v0.3.0** (planned): 300-case frozen benchmark, editor integrations,
  domain packs, enterprise deployment.

We will not claim “state of the art” before a public benchmark. See
[`ROADMAP.md`](ROADMAP.md).

## Contributing, security, license

- Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Working agreements: [`docs/process/WORKING-AGREEMENTS.md`](docs/process/WORKING-AGREEMENTS.md)
- Review checklist: [`docs/process/REVIEW.md`](docs/process/REVIEW.md)
- Security: [`SECURITY.md`](SECURITY.md). Do not paste confidential documents into
  public issues.
- Code: Apache-2.0. Docs and synthetic examples: CC-BY-4.0. See
  [`LICENSE`](LICENSE) and [`LICENSE-docs`](LICENSE-docs).
- Data split: public benchmark cases require a license and provenance; private
  seeds live only in the gitignored `benchmark/private/` and never enter CI or
  artifacts. See [`docs/process/DATA-POLICY.md`](docs/process/DATA-POLICY.md).
- Dependencies and vendored code: see
  [`docs/process/LICENSE-INVENTORY.md`](docs/process/LICENSE-INVENTORY.md). Public
  wheels/sdists must pass `python3 scripts/check_licenses.py --dist dist
  --require-deps`.

## Glossary for contributors

- **Rewrite proposal (L3)**: `audit` emits an L3 proposal; `rewrite` verifies a
  candidate and returns a plan/draft. A human approves the apply.
- **`apply`**: the author-facing output: a complete verified copy plus
  `ApplyResult`; the original is unchanged unless `--in-place` is explicit.
- **Must fix / should fix / note (P0/P1/P2)**: severity.
- **Fact ledger**: a checkable list of numbers, dates, units, sources, negations,
  and risks.
- **Required content**: the questions a document type must answer, e.g. a proposal
  needs risks and trade-offs; a decision memo needs a decision request.
- **Audit / rewrite separation**: audit finds problems; it does not edit the source.
  Only explicit `apply --in-place` writes, with L2/L3 sign-off.

## If this project is useful

Star the repo, or file an issue with a real “looks professional but is useless”
document pattern (anonymized). Real failure cases are more valuable than feature
wishes.

## Design docs

- Excellence strategy: [`docs/architecture/excellence-strategy.md`](docs/architecture/excellence-strategy.md)
- Style layer: [`docs/architecture/style-layer.md`](docs/architecture/style-layer.md)
- Lead packet / FixPlan: [`docs/architecture/lead-packet.md`](docs/architecture/lead-packet.md)
- Chinese summary: [`docs/architecture/system-design.zh-CN.md`](docs/architecture/system-design.zh-CN.md)
- Full design: [`docs/architecture/system-design.md`](docs/architecture/system-design.md)
- Decisions: [`docs/architecture/system-design-decisions.md`](docs/architecture/system-design-decisions.md)
- Related work: [`docs/architecture/related-work.md`](docs/architecture/related-work.md)
- Skill ecosystem boundary: [`docs/adr/0011-skill-ecosystem-boundary.md`](docs/adr/0011-skill-ecosystem-boundary.md)

## Agent workflow

See `docs/process/UNIFIED-AGENT-WORKFLOW.md` for the Kilo-first review gate and merge policy.

