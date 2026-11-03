#!/usr/bin/env python3
"""Validate the rule registry: unique IDs, fixtures, and legacy mapping."""

from __future__ import annotations

import sys
from pathlib import Path

from doc_harness.audit.rules.registry import RegistryError, load_registry, registry_path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    path = registry_path()
    if path is None:
        print("FAIL: rules/registry.json not found")
        return 1
    print(f"registry: {path.relative_to(ROOT)}")
    try:
        registry = load_registry(path)
    except RegistryError as exc:
        print(f"FAIL: {exc}")
        return 1
    errors = registry.validate(ROOT)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    active = sum(1 for rule in registry.rules.values() if rule.status == "active")
    print(
        f"ok: {len(registry.rules)} rules ({active} active), "
        f"{len(registry.legacy)} legacy patterns, {len(registry.retired)} retired ids"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
