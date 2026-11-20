# AGENTS.md

## Project

Doc-Harness is an audit-first toolchain for Chinese technical documents. The
repository owns deterministic gates and a Kilo-first agent workflow.

Read first:

1. `docs/process/UNIFIED-AGENT-WORKFLOW.md`
2. `docs/process/MERGE-GUARDIAN.md`
3. `docs/process/REVIEW.md`
4. `docs/process/CI.md`
5. `docs/process/PR-ISSUE-SOP.md`
6. `.kilo/agent/`

## Workflow

- One issue, one branch, one concern. Author and reviewer differ.
- R0/R1: `CI gate` + Kilo clean + `review-gate`; the guardian merges.
- R2: head-bound human approval; R2a also adversarial review. Hard-protected paths require
  head-bound approval; gate-critical changes also need adversarial review and post-merge canary.
- Labels and `review-record` comments are not merge evidence; the exact-head
  `review-gate` check is.
- Never force-push `main`, bypass required checks, or merge an R2 change without
  a head-bound approval.
- Kilo CRITICAL blocks; WARNING needs a fix or a head-bound human waiver.

## Hard-protected

.github/workflows/**, .github/reviewers.yml, .github/actions/**, .kilo/agent/**,
.kilo/command/**, .kilo/skills/**, AGENTS.md, Makefile,
pyproject.toml, **/conftest.py, sitecustomize*.py, GOVERNANCE.md,
policy docs under docs/process/, packages/doc-harness-contracts/**, schema/**, and truth docs.
These require head-bound approval; guardian bot-merges after review-gate success. Release/status docs, ADRs, uv.lock and dependabot config are R2b.

- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run mypy -p doc_harness.contracts -p doc_harness.audit`
- `uv run lint-imports`
- `uv run pytest tests -q`
- `uv run pytest packages/doc-harness-contracts/tests -q --cov=doc_harness.contracts --cov-fail-under=90`
- `uv run pytest packages/doc-harness-audit/tests -q --cov=doc_harness.audit --cov-fail-under=85`
- `uv run python scripts/export_schema.py && git diff --exit-code schema/`
- `uv run python scripts/perf_gate.py`
- `uv run python benchmark/run.py`
- `uv build --all-packages`

## Style

- Python 3.11+, type annotations, deterministic behavior, no hidden network/LLM.
- No secrets, real PII, private documents, or production credentials.
- Every task leaves a durable asset: fixture, negative test, decision entry,
  review record, or runbook.
