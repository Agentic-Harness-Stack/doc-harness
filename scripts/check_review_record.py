#!/usr/bin/env python3
"""Validate a review-record: v1 body against an exact PR head."""

from __future__ import annotations

import re

REQUIRED = (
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
)


def parse_record(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^([a-z_]+):\s*(.*)$", line.strip())
        if match:
            fields[match.group(1)] = match.group(2).strip()
    return fields


def validate_record(record: dict[str, str], head_sha: str, author_session: str) -> list[str]:
    errors: list[str] = []
    for key in REQUIRED:
        if not record.get(key):
            errors.append(f"missing {key}")
    if record.get("head_sha") != head_sha:
        errors.append("head_sha does not match")
    if record.get("verdict", "").upper() != "APPROVE":
        errors.append("verdict is not APPROVE")
    if record.get("a6") != "PASS":
        errors.append("a6 is not PASS")
    if record.get("a7") != "PASS":
        errors.append("a7 is not PASS")
    if record.get("reviewer_kind") not in {"agent", "human"}:
        errors.append("reviewer_kind is invalid")
    if record.get("reviewer_session") == author_session or record.get("reviewer_session") == record.get(
        "author_session"
    ):
        errors.append("reviewer session matches author session")
    if record.get("author_session") != author_session:
        errors.append("author_session does not match")
    try:
        if int(record.get("kilo_critical", "-1")) != 0:
            errors.append("kilo_critical is not 0")
        if int(record.get("kilo_warning", "-1")) != 0:
            errors.append("kilo_warning is not 0")
        if int(record.get("blocking", "-1")) != 0:
            errors.append("blocking is not 0")
    except ValueError:
        errors.append("non-integer kilo/blocking field")
    return errors


def main() -> int:
    print("review-record validator: import validate_record")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
