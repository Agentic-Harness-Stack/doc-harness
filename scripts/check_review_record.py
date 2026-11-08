#!/usr/bin/env python3
"""Validate a review-record: v1 body against an exact PR head."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARKER = "review-record: v1"
KNOWN = {
    "reviewer",
    "reviewer_login",
    "reviewer_session",
    "reviewer_kind",
    "author",
    "author_session",
    "head_sha",
    "verdict",
    "a6",
    "a7",
    "kilo_critical",
    "kilo_warning",
    "scope",
    "not_reviewed",
    "evidence",
    "blocking",
}
REQUIRED = tuple(sorted(KNOWN))


def _markers(lines: list[str]) -> list[int]:
    """Return marker line indexes.

    The caller must pass a single trusted review-record comment. Exactly one
    marker is required; multiple markers (including quoted templates) are
    rejected as ambiguous. Fence syntax is not interpreted. The main() entry
    point enforces the comment-author == trusted-author contract.
    """
    return [index for index, line in enumerate(lines) if line.strip() == MARKER]


def parse_record(text: str) -> dict[str, str]:
    lines = text.splitlines()
    markers = _markers(lines)
    if len(markers) > 1:
        raise ValueError("expected exactly one review-record marker")
    if not markers:
        return {}
    start = markers[0]
    fields: dict[str, str] = {}
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if not stripped:
            break
        match = re.match(r"^([a-z_][a-z0-9_]*):\s*(.*)$", stripped)
        if not match:
            break
        key, value = match.group(1), match.group(2).strip()
        if key not in KNOWN:
            continue
        if key in fields:
            raise ValueError(f"duplicate {key}")
        fields[key] = value
    return fields


def validate_record(
    record: dict[str, str],
    head_sha: str,
    author_session: str,
    reviewer_login: str | None = None,
    author_login: str | None = None,
) -> list[str]:
    errors: list[str] = []
    for key in REQUIRED:
        if not record.get(key):
            errors.append(f"missing {key}")
    if record.get("head_sha") != head_sha:
        errors.append("head_sha does not match")
    if record.get("verdict", "").upper() != "APPROVE":
        errors.append("verdict is not APPROVE")
    if record.get("a6", "").upper() != "PASS":
        errors.append("a6 is not PASS")
    if record.get("a7", "").upper() != "PASS":
        errors.append("a7 is not PASS")
    if record.get("reviewer_kind", "").lower() not in {"agent", "human"}:
        errors.append("reviewer_kind is invalid")
    if record.get("reviewer_kind", "").lower() == "human" and record.get("reviewer_login") == record.get("author"):
        errors.append("human reviewer cannot be the author")
    if reviewer_login is not None and record.get("reviewer_login") != reviewer_login:
        errors.append("reviewer_login does not match")
    if author_login is not None and record.get("author") != author_login:
        errors.append("author does not match")
    if record.get("reviewer_session") == author_session:
        errors.append("reviewer session matches author session")
    if record.get("author_session") != author_session:
        errors.append("author_session does not match")
    for key in ("kilo_critical", "kilo_warning", "blocking"):
        try:
            value = int(record.get(key, ""))
        except ValueError:
            errors.append(f"{key} is not an integer")
            continue
        if value != 0:
            errors.append(f"{key} is not 0")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-file", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--author-session", required=True)
    parser.add_argument("--reviewer-login", required=True)
    parser.add_argument("--author-login", required=True)
    parser.add_argument("--comment-author", required=True)
    parser.add_argument("--trusted-author", required=True)
    args = parser.parse_args()
    if args.comment_author != args.trusted_author:
        print("record comment author is not trusted")
        return 1
    try:
        text = Path(args.record_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"cannot read record: {exc}")
        return 1
    try:
        record = parse_record(text)
    except ValueError as exc:
        print(exc)
        return 1
    errors = validate_record(record, args.head, args.author_session, args.reviewer_login, args.author_login)
    if errors:
        for error in errors:
            print(error)
        return 1
    print("review record ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
