#!/usr/bin/env python3
"""Fail when a generated schema removes or retypes fields without a major bump."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schema/v1/audit-report.schema.json"


def previous_schema(base: str) -> dict | None:
    proc = subprocess.run(
        ["git", "show", f"{base}:{SCHEMA.relative_to(ROOT).as_posix()}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return json.loads(proc.stdout)


def walk(old: dict, new: dict, path: str, errors: list[str]) -> None:
    old_props = old.get("properties") or {}
    new_props = new.get("properties") or {}
    for key in sorted(set(old_props) - set(new_props)):
        errors.append(f"{path}/properties/{key}: removed")
    for key in sorted(set(old_props) & set(new_props)):
        old_child = old_props[key]
        new_child = new_props[key]
        if old_child.get("type") != new_child.get("type"):
            errors.append(f"{path}/properties/{key}: type {old_child.get('type')!r} -> {new_child.get('type')!r}")
        if old_child.get("$ref") != new_child.get("$ref"):
            errors.append(f"{path}/properties/{key}: $ref {old_child.get('$ref')!r} -> {new_child.get('$ref')!r}")
        walk(old_child, new_child, f"{path}/properties/{key}", errors)

    old_required = set(old.get("required") or [])
    new_required = set(new.get("required") or [])
    for key in sorted(old_required - new_required):
        errors.append(f"{path}/required/{key}: no longer required")

    old_defs = old.get("$defs") or {}
    new_defs = new.get("$defs") or {}
    for key in sorted(set(old_defs) - set(new_defs)):
        errors.append(f"{path}/$defs/{key}: removed")
    for key in sorted(set(old_defs) & set(new_defs)):
        walk(old_defs[key], new_defs[key], f"{path}/$defs/{key}", errors)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main", help="git ref for the released schema")
    ap.add_argument("--require-base", action="store_true", help="fail when the base schema is missing")
    args = ap.parse_args(argv)

    old = previous_schema(args.base)
    if old is None:
        print(f"schema compatibility: no schema at {args.base}", file=sys.stderr)
        return 1 if args.require_base else 0
    new = json.loads(SCHEMA.read_text(encoding="utf-8"))
    if old.get("$id") != new.get("$id"):
        print("schema compatibility: schema id changed, treated as major bump")
        return 0

    errors: list[str] = []
    walk(old, new, "#", errors)
    if errors:
        print("schema compatibility failed (breaking change needs a major schema version):", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("schema compatibility passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
