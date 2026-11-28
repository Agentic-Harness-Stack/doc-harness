"""R1 canary: the signed policy and App manifest must not drift."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_policy_app_ids_match_the_app_manifest() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    apps = (ROOT / "root" / "apps.yaml").read_text(encoding="utf-8")
    for role in ("adjudicator", "merger"):
        entry = policy["apps"][role]
        assert f"app_id: {entry['app_id']}" in apps, role
        assert f"installation_id: {entry['installation_id']}" in apps, role
        assert f"role: {role}" in apps, role
