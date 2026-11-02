.PHONY: setup lint format type imports test privacy check demo bench build clean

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

check: lint type imports test privacy

demo:
	uv run doc-harness audit examples/quickstart/sample.md --genre proposal

bench:
	uv run python benchmark/run.py

build:
	uv build --all-packages

clean:
	rm -rf .venv dist build .pytest_cache .ruff_cache .mypy_cache benchmark/reports
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
