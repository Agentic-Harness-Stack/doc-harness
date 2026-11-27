"""R1 canary: reviewer seats must be independent and root-signed."""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bindings_have_distinct_keys_and_a_distinct_dimension() -> None:
    registry = json.loads((ROOT / "root" / "seat-registry.json").read_text())
    bindings = registry["bindings"]
    assert len(bindings) >= 2
    assert len({binding["key_id"] for binding in bindings}) == len(bindings)
    for left, right in combinations(bindings, 2):
        dimensions = ("vendor", "model_family", "framework", "context")
        assert any(left[dimension] != right[dimension] for dimension in dimensions)
        assert left["context"] != right["context"]


def test_registry_carries_a_root_signature() -> None:
    registry = json.loads((ROOT / "root" / "seat-registry.json").read_text())
    signature = registry["signature"]
    assert signature["key_id"].startswith("doc-harness-root-")
    assert signature["digest"].startswith("sha256:")
    assert signature["value"]
