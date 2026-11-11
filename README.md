# Doc-Harness

**English** | [Chinese](README.zh-CN.md)

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**Audit first. Then fix it.**

**Does your technical document survive a hard review?**

Doc-Harness is an audit-first tool for Chinese technical documents. v0.1 ships
`audit`, `ledger`, and `diff`; `review`/CI and the author-facing `fix` path are
planned for v0.2. When `fix` ships it will produce a complete revised copy with
a diff and fact-drift report, leaving the original untouched. Before a review,
decision meeting, or publication, it finds the parts that look professional but
do not actually work.

For tech leads, architects, documentation teams, and reviewers.

`What` · `Demo` · `Quickstart` · `Status`

After install: `uv run doc-harness audit examples/quickstart/sample.md --genre proposal`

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

It is not here to make text sound more human. It is here to make documents
**verifiable, decision-ready, and deliverable**.

## What it does

```text
Read the document → find problems → give a report
                                  ├─ where, why, and what to add
                                  └─ for major rework: `rewrite` proposal or `fix` revised copy; human approves before any in-place apply
```

v0.1 never edits your source and has no automated rewrite. You get an audit report
first; for a roadmap problem it also produces a rewrite proposal for a human to
apply. v0.2 adds **command-level rewrite defaults** (D12): `review`/CI `check`
audit only; `rewrite` returns a proposal/redline; `fix` returns a complete revised
copy plus diff, change summary, and fact-drift report while leaving the original
unchanged; only explicit `fix --in-place` writes for Markdown/TXT, with L2/L3
sign-off. HTML apply is fail-closed with `E_HTML_APPLY_PENDING`. DOCX apply is
copy-only with Track Changes and refuses `--in-place` with `E_DOCX_IN_PLACE`.
Blind auto-rewrite remains a non-goal.

## What it outputs

Output depends on the command: v0.1 `audit` returns an **audit report**; the
planned v0.2 `review`/CI also return an audit report, while `fix` will return a
**complete revised copy** with the original untouched.

- a terminal summary;
- `report.json` / `report.md`: problems, locations, reasons, suggestions, severity;
- with the planned `rewrite` (v0.2), a proposal/redline: which section to change,
  why, and what to preserve;
- with the planned `fix` (v0.2), a complete revised copy plus diff, change
  summary, and fact-drift report; **the original file is unchanged**;
- with `diff` (shipped), a read-only fact-drift report.

Report files are written only when you pass `--json` / `--markdown`. The source
file is never overwritten by `review`, `check`, `rewrite`, `fix`, or `diff`; v0.2
adds explicit `fix --in-place`, which requires confirmation, a backup, and L2/L3
sign-off where required.

## 30-second demo

```text
FAIL  examples/quickstart/sample.md
2 problems · 1 rewrite proposal · human approval required

MUST FIX    Roadmap is not executable: missing owner, dependencies, success criteria, stop condition
SHOULD FIX  Missing required content: risks and mitigations
```

> Illustrative output: the actual CLI prints Chinese issue titles and P0/P1;
> a major rewrite is shown as an L3 proposal.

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
| Default action | rewrite in place | `review`/`check` audit only; `rewrite` proposal; `fix` revised copy without touching the source (`review`/`check`/`rewrite`/`fix` are planned v0.2; `diff` ships) |
| Facts | may be changed or invented | not modified in v0.1; `ledger` extracts, `audit --ledger` runs candidate rules (partial); full fact checking is v0.2 |
| Major rewrite | overwrite | complete revised copy by default (planned v0.2); only explicit `fix --in-place` writes, with sign-off |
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
  adds deterministic candidate rules and marks `fact_fidelity` as `partial`; no
  claim graph yet;
- Source-vs-rewrite drift (`diff`): protected facts and roadmap markers.

Not yet:

- Full fact checking (truth, freshness, completeness, source quality) —
  `ledger` extracts facts and `audit --ledger` flags candidates, but neither
  verifies them (v0.2);
- Command-level rewrite assist: `review`/`check`, `rewrite`, `fix`, and
  `fix --in-place` are planned (v0.2); `diff` is already read-only and shipped;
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
ingest (docx / md / txt / html; PDF read-only)
  │
  ▼
rules (plan, required content, writing quality, readability)
  │
  ▼
audit report (problem + location + reason + suggestion)
  │
  └─ major rework: rewrite proposal (L3) → human approval;
     planned v0.2 `fix`: revised copy + diff, `--in-place` explicit
```

- Local-first: no network, no LLM in v0.1, no source edits in v0.1.
- Reports record engine/rule versions for traceability.
- Reports are structured JSON, ready for CI; MCP and editor integrations are v0.2+.

## Design principles

1. **Facts are never rewritten.** v0.1 extracts a fact ledger and flags
   candidates; full automatic fact checking is v0.2.
2. **Fix bad arguments, don't polish them.** Produce a revised copy or proposal;
   do not hide the problem.
3. **A document type has required content.** Do not delete risks, decisions, or
   verification just to sound human.
4. **Report first, don't silently overwrite.** `diff` ships read-only; the
   planned v0.2 `review`, `check`, `rewrite`, and `fix` commands never write the
   source; only explicit `fix --in-place` writes, after confirmation + backup and
   L2/L3 sign-off.
5. **No detector theater.** Audit documents; do not optimize authorship detectors.

## Status

- **v0.1.0 (alpha)**: `audit`, `ledger`, and `diff` ship with deterministic
  checks only; full fact checking is not done.
- **v0.2.0-beta** (planned): command-level rewrite assist (`review`/`check`,
  `rewrite`, `fix`), HTML report (JSON ships), roadmap + one argument rule,
  10-document public benchmark with human ratings.
- **v0.2.0** (planned): full argument audit, document-type packs, LLM argument
  audit, `fix --in-place` with L2/L3 sign-off, MCP (Model Context Protocol)
  integrations, 30-document public benchmark.
- **v0.3.0** (planned): 300-document public benchmark, editor integrations,
  domain packs, enterprise deployment. DOCX Track Changes apply is already part
  of the v0.2.0 rewrite path.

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

- **Rewrite proposal (L3)**: `audit` already emits an L3 proposal in v0.1; the
  planned v0.2 `rewrite` command exposes it as a redline/patch. It proposes a
  delete/replace/restructure, with reasons and facts to preserve; a human must
  approve it.
- **`fix` (planned v0.2)**: the author-facing output: a complete revised copy
  plus diff, change summary, and fact-drift report; the original is unchanged.
  `fix --in-place` is the explicit write path.
- **Must fix / should fix / note (P0/P1/P2)**: severity.
- **Fact ledger**: a checkable list of numbers, dates, units, sources, negations,
  and risks.
- **Required content**: the questions a document type must answer, e.g. a proposal
  needs risks and trade-offs; a decision memo needs a decision request.
- **Audit / rewrite separation**: audit finds problems; it does not edit the source.
  Only explicit `fix --in-place` writes, with L2/L3 sign-off.

## If this project is useful

Star the repo, or file an issue with a real “looks professional but is useless”
document pattern (anonymized). Real failure cases are more valuable than feature
wishes.

## Design docs

- Chinese summary: [`docs/architecture/system-design.zh-CN.md`](docs/architecture/system-design.zh-CN.md)
- Full design: [`docs/architecture/system-design.md`](docs/architecture/system-design.md)
- Decisions: [`docs/architecture/system-design-decisions.md`](docs/architecture/system-design-decisions.md)
- Related work: [`docs/architecture/related-work.md`](docs/architecture/related-work.md)
