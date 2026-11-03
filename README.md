# Doc-Harness

**English** | [Chinese](README.zh-CN.md)

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**Audit first. Rewrite last.**

Audit-first toolchain for **Chinese technical documents**: technical proposals, architecture docs, white papers, review materials, standards, and technical decision documents.

For architects, tech leads, documentation teams, reviewers, and standards/compliance teams. Not for detector evasion, one-click rewriting, or marketing copy.

AI makes documents fluent. It does not make them trustworthy. Doc-Harness audits what actually matters:

- Are the facts traceable?
- Do the claims have evidence?
- Is the plan executable (owner, dependency, gate, stop condition)?
- Does the document satisfy its genre contract?
- Is the writing specific, or just fluent?

It does **not** rewrite by default. It produces a typed audit report and, when needed, an **L3 proposal** that a human must sign off.

```text
FAIL  examples/quickstart/sample.md
2 issues · 1 L3 proposal · signoff required

P0  argument  Unexecutable roadmap   missing owner / dependency / stop condition
P1  genre     Missing required element: risk/mitigation

(Issue titles are translated here for readability; the CLI prints Chinese titles
for Chinese documents.)
```

## Why this exists

Most "AI writing" tools optimize style. They replace words, humanize tone, or chase detector scores. That is not the hard problem.

The hard problem is that a technical document can be fluent, well-formatted, and still be unusable:

- a number with no baseline or source;
- a roadmap with no owner, dependency, gate, or stop condition;
- a recommendation that contradicts the document's own evidence;
- a "decision memo" with no decision request;
- a section that would read the same if you replaced the company name.

Doc-Harness targets that layer.

## What it audits

| Dimension | v0.1 | Planned |
|---|---|---|
| Fact & evidence | **not implemented**; `fact_fidelity` is `not_applicable` | claim ledger, source routing, MiniCheck/ProvenanceGuard (v0.2) |
| Argument & decision | roadmap executability, outline/plan smell | claim-evidence graph, cross-section contradiction, steelman |
| Genre & reader task | required elements, outline detection | configurable genre packs, reader-task tests |
| AI-era writing quality | lexical/syntax/structure/cognitive tells with context suppression | calibrated, benchmarked |
| Readability | sentence/paragraph rhythm, scanability | layout-aware |
| Report contract | typed JSON Schema / Pydantic | SARIF, change log, MCP |

v0.1 is **deterministic** and **diagnostic**. It does not call an LLM and does not rewrite source files.

## Install (v0.1, from source)

```bash
git clone https://github.com/Agentic-Harness-Stack/doc-harness.git
cd doc-harness
uv sync --all-packages
uv run doc-harness --version
```

PyPI packages are planned after the v0.2 fact-ledger update.

## 30-second quickstart

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
```

Output:

```text
FAIL  examples/quickstart/sample.md
2 issues · 1 L3 proposal · signoff required
  P0  Unexecutable roadmap
  P1  Missing required element: risk/mitigation
```

Write machine-readable and human-readable reports:

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience "Technical lead" --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

## CLI

```text
doc-harness audit <file> [--genre] [--audience] [--purpose] [--mode]
                          [--json PATH] [--markdown PATH] [--validate]
doc-harness --version
```

Exit codes:

| Code | Meaning |
|---:|---|
| 0 | pass / warn |
| 1 | fail (P0 issue or failed dimension) |
| 2 | input error |
| 4 | internal error |
| 5 | blocking human sign-off required |

`diff` and `ledger` are planned for **v0.2.0-beta**; MCP and the full audit layer for **v0.2.0**.

## Architecture

```text
.md / .docx / .txt
        │ ingest
        ▼
deterministic rules  ──┐
                       ├──► AuditReport (Pydantic / JSON Schema)
optional LLM judges ───┘          │
                                  ├── L1 / L2 / L3 decision
                                  ├── report + proposal only
                                  └── human sign-off for L3

CLI · MCP · CI/SARIF · editor integrations
```

- **Engine** is deterministic first. LLM judges are opt-in and never the source of truth.
- **Audit and rewrite are separate.** The auditor does not edit source files.
- **L3 is a proposal.** It carries a steelman, a counterargument, and a sign-off requirement.
- **Reports are typed.** Every issue has a span, evidence, severity, confidence, and rule ID.

Design details: [`docs/architecture/system-design.md`](docs/architecture/system-design.md), [`docs/adr/0001-four-layer.md`](docs/adr/0001-four-layer.md), [`docs/architecture/related-work.md`](docs/architecture/related-work.md).

## Why not another humanizer

| | Humanizer | Doc-Harness |
|---|---|---|
| Goal | make text sound human / pass detectors | make claims verifiable and decisions executable |
| Unit | sentence | claim / section / document |
| Output | rewritten prose | report + proposal, source untouched |
| Evidence | none | span + rule + source |
| Success metric | detector score | missed facts, false positives, over-editing |
| Main risk | fabricated specifics | L3 sign-off, audit/rewrite separation |

Doc-Harness does **not** provide detector evasion, fake citations, fake experience, or "undetectable" output.

## Design principles

1. **Facts are invariant.** Numbers, dates, units, sources, negations, and risks are protected.
2. **Bad arguments must be fixed, not polished.** Unsupported claims and unexecutable plans are L3 candidates.
3. **Genre is a contract.** A standard, white paper, or architecture doc cannot lose required sections just to sound human.
4. **Report, don't overwrite.** The default output is a report and a proposal.
5. **No detector theater.** We audit documents; we do not optimize for authorship detectors.

## Status

- `v0.1.0-alpha`: deterministic audit, typed report, roadmap/L3 detection, synthetic smoke suite.
- **v0.2.0-beta** (planned): `diff`, ledger-lite, roadmap + one argument rule, CLI JSON/HTML, 10 cases; no runtime/MCP/claim graph.
- **v0.2.0** (planned): claim graph, MiniCheck, genre profiles, LLM argument/L3, MCP, 30 cases.
- **v0.3.0** (planned): 300 frozen cases, editor integrations, domain packs, enterprise.
- See [`ROADMAP.md`](ROADMAP.md).

## Benchmark

`benchmark/public/manifest.json` is a synthetic smoke suite. It is **not** a quality benchmark.

```bash
uv run python benchmark/run.py
```

A 10-case beta benchmark is planned for v0.2.0-beta; 30 dev cases for v0.2.0; 300 frozen cases for v0.3.0. Human ratings, precision/recall, false-positive and over-editing rates are required before any quality claim. Until then, we do not claim "state of the art".

## Related work

Doc-Harness reuses and learns from Vale, textlint, Docling, MarkItDown, MiniCheck, and the MCP ecosystem. It is not a fork of any humanizer. See [`docs/architecture/related-work.md`](docs/architecture/related-work.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Process: [working agreements](docs/process/WORKING-AGREEMENTS.md), [review checklist](docs/process/REVIEW.md), [agent team](docs/process/AGENT-TEAM.md). Rule contributions must include a minimal fixture, expected span, false-positive note, and a regression test.

## Security

See [`SECURITY.md`](SECURITY.md). Documents are untrusted input; do not paste confidential material into public issues.

## License

Apache-2.0 for code. Documentation and synthetic examples are CC-BY-4.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
