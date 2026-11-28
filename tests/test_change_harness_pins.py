"""R1 canary: keep the consumer workflow pins and signed policy aligned."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN_RE = re.compile(r"@([0-9a-f]{40})\b")


def test_workflow_pins_match_the_signed_policy() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    expected = policy["reuse"]["ref"]
    for name in ("change-harness-pr.yml", "change-harness-verdict.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        pins = set(PIN_RE.findall(text))
        assert pins, f"{name} has no pinned change-harness ref"
        assert pins == {expected}, f"{name} pins {pins}, policy expects {expected}"


def test_consumer_config_reuses_the_signed_ref() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    expected = policy["reuse"]["ref"]
    config = (ROOT / "change-harness.yaml").read_text(encoding="utf-8")
    assert f"  ref: {expected}" in config
