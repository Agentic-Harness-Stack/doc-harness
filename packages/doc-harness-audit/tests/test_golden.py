from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from doc_harness.audit import audit

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = Path(__file__).resolve().parent / "golden"

CASES = [
    ("sample", ROOT / "examples/quickstart/sample.md", "proposal"),
    ("fail-roadmap", FIXTURES / "fail-roadmap.md", "proposal"),
    ("clean-proposal", FIXTURES / "clean-proposal.md", "proposal"),
    ("outline", FIXTURES / "outline.md", "proposal"),
    ("genre-missing", FIXTURES / "genre-missing.md", "proposal"),
    ("analysis", FIXTURES / "analysis.md", "analysis"),
]


def project(report: dict) -> dict:
    """Stable projection: no IDs, timestamps, scores, or absolute paths."""
    verdict = report["verdict"]
    return {
        "verdict": {
            "status": verdict["status"],
            "l3_required": verdict.get("l3_required", False),
            "human_signoff_required": verdict.get("human_signoff_required", False),
        },
        "dimensions": {
            d["id"]: {"status": d["status"], "issue_count": d.get("issue_count", 0)} for d in report["dimensions"]
        },
        "issues": [
            {
                "severity": i["severity"],
                "dimension": i["dimension"],
                "title": i["title"],
                "rule_id": i["rule_id"],
            }
            for i in report["issues"]
            if i["severity"] in {"P0", "P1"}
        ],
        "p2_count": sum(1 for i in report["issues"] if i["severity"] == "P2"),
        "l3_actions": [{"action": p["action"], "section": p["section"]} for p in report["l3_proposals"]],
        "needs_human": sorted(q["id"] for q in report["needs_human"]),
    }


@pytest.mark.parametrize(("name", "path", "genre"), CASES, ids=[c[0] for c in CASES])
def test_golden_report(name: str, path: Path, genre: str):
    projected = project(audit(path, genre=genre))
    golden_path = GOLDEN / f"{name}.json"

    if os.environ.get("UPDATE_GOLDEN") == "1":
        GOLDEN.mkdir(parents=True, exist_ok=True)
        with golden_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(projected, ensure_ascii=False, sort_keys=True) + "\n")

    assert golden_path.exists(), f"missing golden: {golden_path}"
    assert projected == json.loads(golden_path.read_text(encoding="utf-8"))
