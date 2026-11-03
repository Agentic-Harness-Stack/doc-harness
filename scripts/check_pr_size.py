#!/usr/bin/env python3
"""Check PR size. Allows a one-time `size:bootstrap` exception."""

from __future__ import annotations

import os
import subprocess
import sys

MAX_LINES = 800
JUSTIFY_MIN = 400
EXCLUDE_PREFIXES = ("schema/", "tests/fixtures/", "benchmark/public/cases/", "LICENSE-docs")
EXCLUDE_FILES = {"uv.lock"}


def run(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def bootstrap_exception_allowed(labels: set[str], pr_number: str) -> bool:
    """size:bootstrap is restricted to the one-time process-adoption PR #13."""
    return "size:bootstrap" in labels and pr_number == "13"


def main() -> int:
    base = os.environ.get("BASE_REF", "origin/main")
    pr_number = os.environ.get("PR_NUMBER", "")
    labels = {x.strip() for x in os.environ.get("PR_LABELS", "").split(",") if x.strip()}
    try:
        numstat = run("git", "diff", "--numstat", f"{base}...HEAD")
    except subprocess.CalledProcessError:
        print(f"cannot resolve base ref: {base}")
        return 2
    total = 0
    for line in numstat.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        if path in EXCLUDE_FILES or path.startswith(EXCLUDE_PREFIXES) or "/tests/fixtures/" in path:
            continue
        if added.isdigit():
            total += int(added)
        if deleted.isdigit():
            total += int(deleted)
    print(f"PR size: {total} lines (excluding generated schema/fixtures/uv.lock/LICENSE-docs)")
    if total > MAX_LINES:
        if bootstrap_exception_allowed(labels, pr_number):
            print("size:bootstrap exception present for PR #13; one-time bootstrap only")
            return 0
        print(f"FAIL: >{MAX_LINES} lines; split the PR or use the one-time size:bootstrap exception (PR #13 only)")
        return 1
    if total > JUSTIFY_MIN and "size:justified" not in labels:
        print(f"FAIL: >{JUSTIFY_MIN} lines requires the size:justified label and a split rationale")
        return 1
    print("PR size ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
