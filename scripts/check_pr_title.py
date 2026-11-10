#!/usr/bin/env python3
"""Validate a pull request title."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    # Appended, not inserted: this module is importable by other tooling, and a
    # future `scripts/` file must never shadow stdlib or site-packages for it.
    sys.path.append(_SCRIPTS_DIR)

from commit_types import SUBJECT_PATTERN  # noqa: E402 - resolved by the append above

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
