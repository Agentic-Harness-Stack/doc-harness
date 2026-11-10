"""Validate every commit in BASE_REF..HEAD for Conventional Commits."""

from __future__ import annotations

import os
import re
import subprocess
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

COMMIT_RE = re.compile(SUBJECT_PATTERN)


def validate_subject(subject: str) -> bool:
    return bool(COMMIT_RE.match(subject.strip()))


def read_subjects(base: str) -> list[tuple[str, str]] | None:
    proc = subprocess.run(
        ["git", "log", "--no-merges", "--format=%H%x00%s", f"{base}..HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(proc.stderr.strip() or "git log failed", file=sys.stderr)
        return None
    commits: list[tuple[str, str]] = []
    for line in proc.stdout.splitlines():
        if "\x00" in line:
            sha, subject = line.split("\x00", 1)
            commits.append((sha, subject))
    return commits


def main() -> int:
    base = os.environ.get("BASE_REF", "origin/main")
    commits = read_subjects(base)
    if commits is None:
        return 1
    if not commits:
        print(f"no commits in {base}..HEAD")
        return 0
    bad = [(sha, subject) for sha, subject in commits if not validate_subject(subject)]
    if bad:
        for sha, subject in bad:
            print(f"invalid commit {sha[:12]}: {subject!r}")
        print("expected: <type>(<scope>): <subject> (subject <=72 chars)")
        return 1
    print(f"commit messages ok ({len(commits)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
