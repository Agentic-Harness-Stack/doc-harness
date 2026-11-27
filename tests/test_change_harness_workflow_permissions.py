"""R1 canary: consumer gate workflows must stay read-only in shadow mode."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def test_shadow_callers_do_not_request_write_contents() -> None:
    for name in ("change-harness-pr.yml", "change-harness-verdict.yml"):
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        assert "contents: write" not in text, name
        assert "pull_request_target" not in text, name


def test_legacy_gate_is_not_reintroduced() -> None:
    assert not (WORKFLOWS / "guardian.yml").exists()
    assert not (WORKFLOWS / "review-gate.yml").exists()
    assert not (ROOT / ".github" / "reviewers.yml").exists()
