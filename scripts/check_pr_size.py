#!/usr/bin/env python3
"""Check PR size. Allows a time-boxed `size:bootstrap` exception."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from datetime import date

MAX_LINES = 800
JUSTIFY_MIN = 400
EXCLUDE_PREFIXES = (".kilo/claims/", "schema/", "tests/fixtures/", "benchmark/public/cases/", "LICENSE-docs")
EXCLUDE_FILES = {"uv.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock"}
BOOTSTRAP_RE = re.compile(r"Bootstrap-Exception:\s*(\d{4}-\d{2}-\d{2})")


def run(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def bootstrap_exception_allowed(labels: set[str], pr_body: str, today: date | None = None) -> bool:
    if "size:bootstrap" not in labels:
        return False
    match = BOOTSTRAP_RE.search(pr_body)
    if not match:
        return False
    try:
        expiry = date.fromisoformat(match.group(1))
    except ValueError:
        return False
    return expiry >= (today or date.today())


def main() -> int:
    base = os.environ.get("BASE_REF", "origin/main")
    labels = {x.strip() for x in os.environ.get("PR_LABELS", "").split(",") if x.strip()}
    pr_body = os.environ.get("PR_BODY", "")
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
        if bootstrap_exception_allowed(labels, pr_body):
            print("size:bootstrap exception is present and unexpired; owner approval still required")
            return 0
        if "size:atomic" in labels:
            print("size:atomic is present; review-gate will require adversarial review")
            return 0
        print(f"FAIL: >{MAX_LINES} lines; split the PR or add size:atomic with a rationale")
        return 1
    if total > JUSTIFY_MIN and "size:justified" not in labels:
        print(f"FAIL: >{JUSTIFY_MIN} lines requires the size:justified label and a split rationale")
        return 1
    print("PR size ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
