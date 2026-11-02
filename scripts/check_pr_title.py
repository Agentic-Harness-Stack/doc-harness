#!/usr/bin/env python3
"""Validate a pull request title."""

from __future__ import annotations

import os
import re
import sys

TITLE_RE = re.compile(
    r"^(feat|fix|rule|contract|docs|test|ci|chore|refactor|perf|revert)"
    r"(\([a-z0-9-]+\))?!?: .{1,72}$"
)


def main() -> int:
    title = os.environ.get("PR_TITLE", "").strip()
    if not title:
        print("PR_TITLE not set; skipping")
        return 0
    if not TITLE_RE.match(title):
        print(f"invalid PR title: {title!r}")
        print("expected: <type>(<scope>): <subject> (subject <=72 chars)")
        return 1
    print("PR title ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
