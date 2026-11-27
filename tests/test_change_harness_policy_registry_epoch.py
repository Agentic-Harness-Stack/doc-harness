"""R1 canary: root policy and seat registry must share an epoch."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_policy_and_registry_epochs_match() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    registry = json.loads((ROOT / "root" / "seat-registry.json").read_text())
    assert policy["epoch"] == registry["epoch"]
    assert registry["version"] == 1
    assert registry["signature"]["key_id"] in (ROOT / "root" / "trustees.yaml").read_text(encoding="utf-8")
