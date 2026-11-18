from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_truth_report
from doc_harness.contracts import TruthPolicy


def _report(text: str, *, policy: TruthPolicy | None = None):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        return build_truth_report(source, policy=policy)


def test_t1_same_metric_conflict_is_p1() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    assert report.verdict.status == "review"
    assert [finding.check_id for finding in report.findings] == ["T1"]
    finding = report.findings[0]
    assert finding.severity == "P1"
    assert finding.rule_id == "DH-FACT-NUM-002"
    assert [span.text for span in finding.spans] == ["120", "180"]


def test_t2_reversed_range_and_share_percentage() -> None:
    report = _report("# 容量\n\n支持 1–0 个实例。\n\n当前覆盖率达到 120%。\n")
    checks = {(finding.check_id, finding.rule_id) for finding in report.findings}
    assert ("T2", "DH-FACT-RANGE-001") in checks
    assert ("T2", "DH-FACT-PCT-001") in checks
    assert report.verdict.p1 == 0
    assert report.verdict.p2 == 2
