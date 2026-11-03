.PHONY: setup lint format type imports test privacy licenses check-rules check check-ci demo bench build clean

setup:
	uv sync --all-packages

lint:
	uv run ruff check .

format:
	uv run ruff format .

type:
	uv run mypy -p doc_harness.contracts -p doc_harness.audit

imports:
	uv run lint-imports

test:
	uv run pytest

privacy:
	python3 scripts/check_privacy.py

licenses:
	uv build --all-packages
	uv run python scripts/check_licenses.py --dist dist --require-deps

check-rules:
	uv run python scripts/check_rules.py

check: lint type imports test privacy check-rules

check-ci: check
	uv run ruff format --check .
	uv run python scripts/export_schema.py
	git diff --exit-code schema/
	uv run python benchmark/run.py
	uv build --all-packages
	uv run python scripts/check_licenses.py --dist dist --require-deps

demo:
	uv run doc-harness audit examples/quickstart/sample.md --genre proposal

bench:
	uv run python benchmark/run.py

build:
	uv build --all-packages

clean:
	rm -rf .venv dist build .pytest_cache .ruff_cache .mypy_cache benchmark/reports
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
