"""Validate a pull request title."""

from __future__ import annotations

import os
import re
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def _commit_types():
    """Load the sibling type list by path, without touching `sys.path`."""
    spec = spec_from_file_location("commit_types", Path(__file__).with_name("commit_types.py"))
    if spec is None or spec.loader is None:  # pragma: no cover - broken checkout
        raise ImportError("scripts/commit_types.py is missing")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SUBJECT_PATTERN = _commit_types().SUBJECT_PATTERN

TITLE_RE = re.compile(SUBJECT_PATTERN)


def validate_title(title: str) -> bool:
    return bool(TITLE_RE.match(title.strip()))


def main() -> int:
    title = os.environ.get("PR_TITLE", "").strip()
    if not title:
        print("PR_TITLE not set; skipping")
        return 0
    if not validate_title(title):
        print(f"invalid PR title: {title!r}")
        print("expected: <type>(<scope>): <subject> (subject <=72 chars)")
        return 1
    print("PR title ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
