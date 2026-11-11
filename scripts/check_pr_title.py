"""Validate a pull request title."""

from __future__ import annotations

import os
import re
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Load the sibling type list by path rather than through `sys.path`: importing it
# as a sibling would mean mutating the global import path, and every shared
# helper module (this one included) is a standalone script.
_SPEC = spec_from_file_location("commit_types", Path(__file__).with_name("commit_types.py"))
assert _SPEC is not None and _SPEC.loader is not None  # narrowing for type checkers
_COMMIT_TYPES = module_from_spec(_SPEC)
_SPEC.loader.exec_module(_COMMIT_TYPES)

SUBJECT_PATTERN = _COMMIT_TYPES.SUBJECT_PATTERN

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
