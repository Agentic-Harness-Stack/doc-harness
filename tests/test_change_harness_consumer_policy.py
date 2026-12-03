"""R1 canary: the consumer policy must not loosen the universal floor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "policies" / "change-harness.policy.json"


def test_consumer_policy_is_an_additive_overlay() -> None:
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    assert policy["schema"] == "change-harness/policy-overlay/v0.1"
    assert policy["extends"] == "default"
    assert policy["demotions"] == []
    assert "root/**" not in policy["r0"] + policy["r1"] + policy["r2"]
    assert ".github/**" not in policy["r0"] + policy["r1"] + policy["r2"]
    assert "tests/**" in policy["r1"]
    assert "packages/*/src/**" in policy["r2"]
    assert "docs/**" in policy["r0"]
