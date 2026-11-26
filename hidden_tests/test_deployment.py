"""Main-controlled deployment invariants for the doc-harness pilot."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeploymentInvariantTests(unittest.TestCase):
    def test_lightweight_policy_is_present_and_signed(self) -> None:
        policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
        self.assertEqual(policy["schema"], "change-harness/lightweight-policy/v0.1")
        self.assertTrue(policy["root_fingerprint"])
        self.assertTrue((ROOT / "root" / "lightweight-policy.bundle").is_file())
        self.assertTrue((ROOT / "root" / "trustees.public.pem").is_file())

    def test_verifier_public_keys_have_no_private_material(self) -> None:
        for path in (ROOT / "keys").glob("*.pub"):
            text = path.read_text(encoding="utf-8")
            self.assertIn("PUBLIC KEY", text)
            self.assertNotIn("PRIVATE KEY", text)

    def test_legacy_merge_authority_is_gone(self) -> None:
        for relative in (
            ".github/workflows/guardian.yml",
            ".github/workflows/review-gate.yml",
            ".github/reviewers.yml",
        ):
            self.assertFalse((ROOT / relative).exists(), relative)
        workflow = (ROOT / ".github/workflows/change-harness-pr.yml").read_text()
        self.assertNotIn("pull_request_target", workflow)

    def test_seat_registry_is_signed(self) -> None:
        registry = json.loads((ROOT / "root" / "seat-registry.json").read_text())
        self.assertEqual(registry["schema"], "change-harness/seat-registry/v0.1")
        self.assertTrue(registry.get("signature", {}).get("key_id"))
        self.assertGreaterEqual(len(registry.get("bindings", [])), 2)

    def test_consumer_config_points_at_change_harness(self) -> None:
        config = (ROOT / "change-harness.yaml").read_text(encoding="utf-8")
        self.assertIn("schema: change-harness/consumer/v0.1", config)
        self.assertIn("profile: profiles/doc-harness.json", config)
        self.assertIn("repo: Agentic-Harness-Stack/doc-harness", config)


if __name__ == "__main__":
    unittest.main()
