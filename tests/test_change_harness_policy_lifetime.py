"""R1 canary: the signed lightweight policy must still be live."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_policy_window_is_live_and_ordered() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    valid_from = _timestamp(policy["valid_from"])
    valid_until = _timestamp(policy["valid_until"])
    now = datetime.now(UTC)
    assert valid_from <= now < valid_until
    assert policy["epoch"] > 0


def test_policy_reuse_ref_is_immutable() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    ref = policy["reuse"]["ref"]
    assert len(ref) == 40
    assert all(char in "0123456789abcdef" for char in ref)
    assert ref != "main"
