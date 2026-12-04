"""R1 canary: deployment invariants for the Change Harness pilot."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_lightweight_policy_binds_root_apps_and_verifiers() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    assert policy["schema"] == "change-harness/lightweight-policy/v0.1"
    assert policy["root_fingerprint"]
    assert policy["reuse"]["repository"] == "Agentic-Harness-Stack/change-harness"
    assert policy["apps"]["adjudicator"]["app_id"] > 0
    assert policy["apps"]["merger"]["app_id"] > 0
    assert policy["evidence"]["digest"].startswith("sha256:")
    assert policy["permit"]["digest"].startswith("sha256:")


def test_seat_registry_has_two_independent_reviewers() -> None:
    registry = json.loads((ROOT / "root" / "seat-registry.json").read_text())
    assert registry["signature"]["key_id"]
    bindings = registry["bindings"]
    assert len(bindings) == 2
    assert len({binding["principal"] for binding in bindings}) == 2
    assert len({binding["context"] for binding in bindings}) == 2


def test_change_harness_owns_the_gate_workflows() -> None:
    workflows = ROOT / ".github" / "workflows"
    assert (workflows / "change-harness-pr.yml").is_file()
    assert (workflows / "change-harness-verdict.yml").is_file()
    assert not (workflows / "guardian.yml").exists()
    assert not (workflows / "review-gate.yml").exists()
    assert not (ROOT / ".github" / "reviewers.yml").exists()
    assert "pull_request_target" not in (workflows / "change-harness-pr.yml").read_text(encoding="utf-8")


def test_public_reviewer_keys_only() -> None:
    for path in (ROOT / "keys").glob("*.pub"):
        text = path.read_text(encoding="utf-8")
        assert "PUBLIC KEY" in text
        assert "PRIVATE KEY" not in text


def test_enforce_mode_is_bound_to_the_signed_policy() -> None:
    config = (ROOT / "change-harness.yaml").read_text(encoding="utf-8")
    pr = (ROOT / ".github" / "workflows" / "change-harness-pr.yml").read_text(encoding="utf-8")
    verdict = (ROOT / ".github" / "workflows" / "change-harness-verdict.yml").read_text(encoding="utf-8")
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    assert "\nmode: enforce\n" in config
    assert "mode: enforce" in pr
    assert "test_mode: profile" in pr
    assert 'python_extras: ""' in pr
    assert "change-harness-enforce.yml@" in verdict
    assert "test_mode: profile" in verdict
    assert policy["constraints"]["max_permit_ttl_seconds"] == 600
