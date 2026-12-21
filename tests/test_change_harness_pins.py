"""R1 canary: keep consumer workflow pins and the public distribution aligned."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN_RE = re.compile(r"@([0-9a-f]{40})\b")
DISTRIBUTION_REF = "ed30c5ee60871c1f425a652d0a5bcd6405289bc1"
AUDITED_REUSE_REFS = {
    "260fe9effa16346061df520c8f0eff14bcfc5a04",
    "3462ecf7c885e8f30d70aded6c70d455ac2ad2e2",
    "4e1536cb0d0875b5a6c50c3033e0bb836817bd68",
}


def test_workflow_pins_match_distribution_ref() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    assert policy["reuse"]["repository"] == "Agentic-Harness-Stack/change-harness"
    assert policy["reuse"]["ref"] in AUDITED_REUSE_REFS
    for name in ("change-harness-pr.yml", "change-harness-verdict.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        pins = set(PIN_RE.findall(text))
        assert pins, f"{name} has no pinned distribution ref"
        assert pins == {DISTRIBUTION_REF}, f"{name} pins {pins}, expected {DISTRIBUTION_REF}"


def test_consumer_config_reuses_the_signed_ref() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    expected = policy["reuse"]["ref"]
    config = (ROOT / "change-harness.yaml").read_text(encoding="utf-8")
    assert f"  ref: {expected}" in config
