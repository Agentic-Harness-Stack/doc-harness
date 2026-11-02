# Contributing

## Setup

```bash
uv sync --all-packages
uv run pre-commit install
```

## Checks

```bash
make lint     # ruff
make type     # mypy
make test     # pytest
make check    # lint + type + test
```

## Rule contributions

A rule PR must include:

1. A minimal fixture under `tests/fixtures/` (no private documents).
2. The expected span, severity, and rule ID.
3. A false-positive note: when should this rule NOT fire?
4. A regression test.
5. If the rule changes benchmark behavior, a before/after benchmark delta.

Rules must have stable IDs (e.g. `ZH-AI-001`, `ARG-ROADMAP-001`) and metadata:
dimension, default severity, docs URL, version.

## DCO

Commits must be signed off (`git commit -s`). By contributing, you certify the
Developer Certificate of Origin 1.1.

## Privacy

Never paste confidential documents, customer data, or internal paths into
issues, PRs, fixtures, or benchmark data. Use synthetic minimal reproductions.
