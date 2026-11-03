# Doc-Harness

**English** | [Chinese](README.zh-CN.md)

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**Audit first. Rewrite last.**

**Does your technical document survive a hard review?**

Doc-Harness is an audit tool for Chinese technical documents. Before a review,
decision meeting, or publication, it finds the parts that look professional but
do not actually work.

## Have you seen documents like this?

- A confident conclusion with no data, baseline, or source.
- A roadmap that looks reasonable, but nobody knows who owns it, what it depends
  on, what success means, or when to stop.
- A recommendation that contradicts the document's own evidence.
- A decision memo that never asks for a decision.
- A section that still reads the same after you replace the company name.

The common pattern: **fluent text, unusable information.**

Chinese technical writing has its own failure modes: translationese, officialese,
template language, and “correct but useless” statements. Generic English tools
miss them. Doc-Harness is built for this genre.

It is not here to make text sound more human. It is here to make documents
**verifiable, decision-ready, and deliverable**.

## What it does

```text
Read the document → find problems → give a report
                                  ├─ where, why, and what to add
                                  └─ for major rework: a proposal, approved by a human
```

It does **not** edit your source by default. You get an audit report first; a
rewrite only happens after you approve a proposal.

## 30-second demo

```text
FAIL  examples/quickstart/sample.md
2 problems · 1 rewrite proposal · human approval required

MUST FIX    Roadmap is not executable: missing owner, dependencies, success criteria, stop condition
SHOULD FIX  Missing required content: risks and mitigations
```

> The demo uses "must fix / should fix" for readability; the CLI prints P0/P1
> severity codes and shows a major rewrite as an L3 proposal.

Every finding gives you:

1. **Where**: a quote or section you can locate.
2. **Why**: the reason, not a matter of taste.
3. **What to do**: add, delete, or restructure.

For a major rewrite, the proposal also lists the facts, numbers, sources, and
risks that must stay.

## What it checks

In plain language, five things:

| Check | Plain-language question | Status |
|---|---|---|
| Facts | Do numbers have a baseline, definition, and source? Were dates, units, or negations changed? | v0.2 |
| Executable plans | Who owns it, what does it depend on, what counts as success, when should it stop, what does it cost? | **v0.1** |
| Required content | Does a proposal include risks and trade-offs? Does a decision memo include a decision request? | **v0.1 basic** |
| Argument quality | Is the conclusion supported? Does the recommendation contradict the evidence? Is “do both” hiding a missing priority? | v0.2 |
| Writing quality | Empty phrases, repeated structures, translationese, uniform paragraphs, replaceable sections | **v0.1** |

If you came here because “the document sounds too AI-generated”: that is usually a
symptom. The deeper problem is missing facts, missing judgment, and missing
boundaries. Doc-Harness fixes those first, then the tone.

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

## How is this different from a linter?

Vale and textlint check wording and style. Doc-Harness checks whether the
document can be used: does the plan have an owner, does the decision memo ask for
a decision, does the proposal include risks and trade-offs, is the conclusion
supported.

## Why not a humanizer or a one-click rewriter

| | Generic rewriter | Doc-Harness |
|---|---|---|
| Goal | sound more human, smoother | conclusions supported, plans executable, documents deliverable |
| Unit | sentence | document, section, plan, decision |
| Default action | rewrite | audit first, report + proposal |
| Facts | may be changed or invented | protected; missing facts are marked “needs input” |
| Major rewrite | overwrite | human approval required |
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

**Not for**: marketing copy, creative writing, detector evasion, or one-click
full-document generation.

## What works today, and what does not

**v0.1 (current alpha, deterministic, no LLM)**

Works:

- Roadmap / plan executability;
- Outline vs finished document;
- Required content for a document type;
- AI-style writing signals (empty phrases, repeated structures, translationese);
- Readability and scanability.

Not yet:

- Automatic fact, number, date, unit, and source checks (v0.2);
- Source-vs-rewrite fact-drift checks (v0.2);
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
# proposal = proposal-style document; see --genre for other types
```

Write JSON / Markdown reports for CI:

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience "Technical lead" --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

## How it works

```text
document
  │
  ▼
ingest (docx / md / txt)
  │
  ▼
rules (plan, required content, writing quality, readability)
  │
  ▼
audit report (problem + location + reason + suggestion)
  │
  └─ major rework: rewrite proposal → human approval
```

- Local-first: no network, no LLM by default, no source edits.
- Reports record engine/rule versions for traceability.
- Reports are structured JSON, ready for CI; MCP and editor integrations are v0.2+.

## Status

- **v0.1.0-alpha**: usable, but deterministic checks only; fact audit is not done.
- **v0.2.0-beta** (planned): `diff`, fact ledger, roadmap + one argument rule,
  CLI JSON/HTML, 10-case benchmark.
- **v0.2.0** (planned): full argument audit, document-type packs, LLM argument
  audit, MCP, 30-case benchmark.
- **v0.3.0** (planned): 300-case public benchmark, editor integrations, domain
  packs, enterprise deployment.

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

## Glossary for contributors

- **Rewrite proposal (L3)**: a proposed delete/replace/restructure, with reasons
  and facts to preserve; a human must approve it.
- **Must fix / should fix / note (P0/P1/P2)**: severity.
- **Fact ledger**: a checkable list of numbers, dates, units, sources, negations,
  and risks.
- **Required content**: the questions a document type must answer, e.g. a proposal
  needs risks and trade-offs; a decision memo needs a decision request.
- **Audit / rewrite separation**: audit finds problems; it does not edit the source.

## If this project is useful

Star the repo, or file an issue with a real “looks professional but is useless”
document pattern (anonymized). Real failure cases are more valuable than feature
wishes.

## Design docs

- Chinese summary: [`docs/architecture/system-design.zh-CN.md`](docs/architecture/system-design.zh-CN.md)
- Full design: [`docs/architecture/system-design.md`](docs/architecture/system-design.md)
- Decisions: [`docs/architecture/system-design-decisions.md`](docs/architecture/system-design-decisions.md)
- Related work: [`docs/architecture/related-work.md`](docs/architecture/related-work.md)
