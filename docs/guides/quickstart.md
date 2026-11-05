# Quickstart

## From source

```bash
git clone https://github.com/Agentic-Harness-Stack/doc-harness.git
cd doc-harness
uv sync --all-packages
uv run doc-harness --version
```

## Audit the synthetic example

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
```

Expected shape:

```text
FAIL  examples/quickstart/sample.md
2 issues · 1 L3 proposal · signoff required
  P0  不可执行的计划/路线图
  P1  体裁必需件可能缺失：风险/应对
```

## Extract the fact ledger

```bash
uv run doc-harness ledger examples/quickstart/sample.md --format markdown
uv run doc-harness audit examples/quickstart/sample.md --genre proposal --ledger
```

`ledger` extracts explicit facts (numbers, percentages, dates, units, sources)
without an LLM or network access. It is extraction, not a truth verdict;
`audit --ledger` also marks `fact_fidelity` as `partial`.

## Write reports

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience 技术负责人 --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

## Check drift in a rewrite

```bash
uv run doc-harness diff examples/quickstart/before.md examples/quickstart/after.md
uv run doc-harness diff examples/quickstart/before.md examples/quickstart/after.md \
  --json /tmp/diff.json
```

The two synthetic examples differ by one protected percentage on purpose, so
the first command exits `1` (hard drift). `diff` compares explicit numbers,
percentages, dates, units, ranges, negations, modalities, conditions, and
sources, plus roadmap owner/dependency/acceptance/stop markers. It returns `0`
when clean and `1` when hard drift (P0/P1) is found. It does not call an LLM or
the network and never writes either input file.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | pass / warn; ledger: extracted; diff: no hard drift |
| 1 | fail (no required sign-off); diff: hard drift (P0/P1) |
| 2 | input error |
| 4 | internal error |
| 5 | fail + required sign-off, or needs_human |

## Limitations

v0.1 is deterministic and diagnostic. It does not audit factual accuracy, does
not call an LLM, and does not rewrite source files.
