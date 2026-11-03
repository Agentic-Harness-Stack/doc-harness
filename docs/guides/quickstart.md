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

## Write reports

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience 技术负责人 --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | pass / warn |
| 1 | fail (no required sign-off) |
| 2 | input error |
| 4 | internal error |
| 5 | fail + required sign-off, or needs_human |

## Limitations

v0.1 is deterministic and diagnostic. It does not audit factual accuracy, does
not call an LLM, and does not rewrite source files.

## Extract a fact ledger (ledger-lite)

```bash
uv run doc-harness ledger examples/quickstart/sample.md
uv run doc-harness ledger examples/quickstart/sample.md --format markdown
uv run doc-harness ledger examples/quickstart/sample.md \
  --json /tmp/ledger.json --markdown /tmp/ledger.md
```

The ledger lists explicit numbers, dates, units, percentages, ranges, negation,
modality, conditions, and sources with their spans. It records what the
document says; it does not verify whether the facts are true.

Audit with the ledger scope:

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal --ledger
```

With `--ledger`, `fact_fidelity` becomes `partial` and the coverage/limitations
state the ledger-only scope. Ledger-only findings cannot be P0. Only unsourced
numeric claims are checked in this slice; the remaining issue #7 rule families
are planned separately.
