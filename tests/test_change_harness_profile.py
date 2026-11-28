"""R1 canary: the consumer profile must match the change-harness contract."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "doc-harness.json"


def test_profile_is_r1_and_uses_junit() -> None:
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    assert profile["schema"] == "change-harness/verification-profile/v0.1"
    assert profile["autonomy_ceiling"] == "R1"
    assert "tests" in profile["risks"]["R1"]
    assert "tests" in profile["cadences"]["verify"]
    tests = profile["phases"]["tests"]
    assert tests["junit"] == ".junit.xml"
    assert "--junitxml=.junit.xml" in tests["command"]


def test_profile_has_no_placeholder_commands() -> None:
    text = PROFILE.read_text(encoding="utf-8")
    assert "REPLACE_WITH_" not in text
    profile = json.loads(text)
    for name, phase in profile["phases"].items():
        assert phase["command"].strip(), f"{name} has no command"
