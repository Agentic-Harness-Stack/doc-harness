#!/usr/bin/env python3
"""The commit types both linters accept, in one place.

`check_commits` (every commit) and `check_pr_title` (the PR title) enforce the
same Conventional Commits shape; the list used to be hardcoded in both files, so
adding a type to one of them silently split the two gates. `build` matters in
practice: dependabot writes `build(deps): ...`, and its absence made every
dependency PR red.

`docs/process/WORKING-AGREEMENTS.md` §2 quotes the same list. Changing this
tuple is a governance change (that file is R2), not a local edit.
"""

from __future__ import annotations

import re

#: Conventional Commits types, plus this project's `rule` and `contract`.
COMMIT_TYPES = (
    "feat",
    "fix",
    "rule",
    "contract",
    "docs",
    "test",
    "ci",
    "chore",
    "refactor",
    "perf",
    "revert",
    "build",
    "style",
)


def subject_pattern(types: tuple[str, ...] = COMMIT_TYPES) -> str:
    """`<type>(<scope>)?!?: <subject>`, subject at most 72 characters.

    Every type is escaped, so a member that is not a bare lowercase literal (say
    `c++` or `ci/v2`) matches itself instead of changing the alternation — a raw
    `c++` reads as a possessive quantifier and a raw `(` fails to compile, which
    would take both gates down at import time.

    Blank members and an empty list are rejected: both would compile to a pattern
    that matches almost anything (`^()...` accepts every subject), and a gate that
    accepts everything is worse than one that fails loudly.
    """

    if not types:
        raise ValueError("subject_pattern needs at least one commit type")
    # Padded members are rejected too: `" feat "` would compile to an alternation
    # branch that needs the spaces, so the type would stop matching silently.
    bad = [commit_type for commit_type in types if commit_type != commit_type.strip() or not commit_type]
    if bad:
        raise ValueError(f"commit types must be non-blank and unpadded: {bad!r}")
    alternation = "|".join(re.escape(commit_type) for commit_type in types)
    return rf"^({alternation})(\([a-z0-9-]+\))?!?: .{{1,72}}$"


#: The shared pattern; both gates compile this and nothing else.
SUBJECT_PATTERN = subject_pattern()
