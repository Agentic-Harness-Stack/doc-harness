.PHONY: setup lint format type test check demo bench build clean

setup:
	uv sync --all-packages

lint:
	uv run ruff check .

format:
	uv run ruff format .

type:
	uv run mypy -p doc_harness.contracts -p doc_harness.audit

test:
	uv run pytest

check: lint type test

demo:
	uv run doc-harness audit examples/quickstart/sample.md --genre proposal

bench:
	uv run python benchmark/run.py

build:
	uv build --all-packages

clean:
	rm -rf .venv dist build .pytest_cache .ruff_cache .mypy_cache benchmark/reports
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
