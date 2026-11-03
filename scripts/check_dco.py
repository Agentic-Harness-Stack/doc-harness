#!/usr/bin/env python3
"""Require Signed-off-by on every non-merge commit in a PR."""

from __future__ import annotations

import os
import subprocess
import sys


def run(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def has_signoff(body: str) -> bool:
    return "Signed-off-by:" in body


def main() -> int:
    base = os.environ.get("BASE_REF", "origin/main")
    try:
        commits = run("git", "rev-list", "--no-merges", f"{base}..HEAD").splitlines()
    except subprocess.CalledProcessError:
        print(f"cannot resolve base ref: {base}")
        return 2
    missing = []
    for sha in commits:
        body = run("git", "log", "-1", "--format=%B", sha)
        if not has_signoff(body):
            missing.append(sha[:12])
    if missing:
        print("missing DCO sign-off:")
        for sha in missing:
            print("-", sha)
        print("fix: git commit -s --amend (or rebase with -s)")
        return 1
    print(f"DCO ok ({len(commits)} commits)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
