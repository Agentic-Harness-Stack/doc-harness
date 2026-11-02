from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from doc_audit import audit, validate_report  # noqa: E402
from doc_audit.paths import find_workspace_root  # noqa: E402

WORKSPACE = find_workspace_root()


class TestEngine(unittest.TestCase):
    def test_ai_analysis_has_l3_roadmap(self):
        path = WORKSPACE / "AI在操作系统领域研发提效的能力分析.md"
        report = audit(path, genre="analysis", audience=["CTO"], purpose="decide")
        validate_report(report)
        self.assertEqual(report["verdict"]["status"], "fail")
        self.assertTrue(report["verdict"]["l3_required"])
        self.assertTrue(any(p["action"] == "restructure" for p in report["l3_proposals"]))

    def test_outline_is_not_a_finished_document(self):
        path = WORKSPACE / "智能体操作系统白皮书（系统架构篇）1026.docx"
        report = audit(path, genre="whitepaper", audience=["架构师"], purpose="expand")
        validate_report(report)
        self.assertEqual(report["verdict"]["status"], "needs_human")
        self.assertTrue(any(i["rule_id"] == "outline_mode" for i in report["issues"]))

    def test_manifest_paths_exist(self):
        if not (WORKSPACE / "AI在操作系统领域研发提效的能力分析.md").exists():
            self.skipTest("seed docs not available; set DAE_WORKSPACE")
        manifest = json.loads((ROOT / "benchmark" / "manifest.json").read_text(encoding="utf-8"))
        for case in manifest["cases"]:
            self.assertTrue((WORKSPACE / case["path"]).exists(), case["path"])


if __name__ == "__main__":
    unittest.main()
