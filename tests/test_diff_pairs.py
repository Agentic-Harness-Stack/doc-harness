from __future__ import annotations

import json
from pathlib import Path

import pytest
from doc_harness.audit import diff_documents

BENCHMARK = Path(__file__).resolve().parents[1] / "benchmark" / "diff"
MANIFEST = BENCHMARK / "manifest.json"
CASES = json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]


def _resolve(relative: str) -> Path:
    return BENCHMARK / relative


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_synthetic_diff_case(case: dict) -> None:
    report = diff_documents(_resolve(case["source"]), _resolve(case["rewrite"]))
    data = report.to_dict()

    if case["expected"] == "clean":
        assert report.has_hard_drift is False
        assert data["verdict"] == {"status": "clean", "hard_drift": False, "p0": 0, "p1": 0, "warnings": 0}
        assert data["hard_drift"] == []
        return

    assert case["expected"] == "drift"
    assert report.has_hard_drift is True
    assert data["verdict"]["status"] == "drift"
    assert data["verdict"]["p0"] + data["verdict"]["p1"] > 0

    expected = case["expected_finding"]
    detected = {(item["kind"], item["fact_type"], item["severity"]) for item in data["hard_drift"]}
    assert (expected["kind"], expected["fact_type"], expected["severity"]) in detected
    assert len({item["fact_type"] for item in data["hard_drift"]}) == 1
