from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_truth_report, render_truth_markdown
from doc_harness.contracts import TruthPolicy, TruthReport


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


def test_t2_p1_when_policy_allows_single_span() -> None:
    report = _report(
        "# 容量\n\n支持 1–0 个实例。\n\n当前覆盖率达到 120%。\n",
        policy=TruthPolicy(require_two_spans_for_p1=False),
    )
    assert report.verdict.p1 == 2


def test_t2_clean_and_absolute_growth_cases() -> None:
    clean = _report("# 容量\n\n支持 0–6 个实例。\n\n当前覆盖率达到 80%。\n")
    assert not [finding for finding in clean.findings if finding.check_id == "T2"]
    growth = _report("# 覆盖率\n\n覆盖率提升至 120%。\n")
    assert any(finding.rule_id == "DH-FACT-PCT-001" for finding in growth.findings)


def test_t3_end_to_end_invalid_date() -> None:
    report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    assert any(finding.rule_id == "DH-FACT-DATE-002" for finding in report.findings)


def test_unchecked_claims_are_honest() -> None:
    report = _report("# 方案\n\n建议在现有机房建设边缘平台。\n")
    assert report.verdict.status == "review"
    assert report.findings == []
    assert report.claim_grounding
    assert all(item.status == "not_checked" for item in report.claim_grounding)
    assert any(item.check_id == "T5" and item.status == "not_audited" for item in report.coverage)
    assert any("does not mean the document is true" in item for item in report.limitations)


def test_markdown_and_roundtrip() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    markdown = render_truth_markdown(report)
    assert "Truth report: REVIEW" in markdown
    assert "DH-FACT-NUM-002" in markdown
    assert "not external fact verification" in markdown
    assert TruthReport.from_dict(report.to_dict()).report_id == report.report_id


def test_t4_grounds_factual_claim_without_evidence() -> None:
    report = _report("# 结论\n\n系统稳定性显著提升。\n")
    rules = {finding.rule_id for finding in report.findings}
    assert "DH-FACT-GROUND-001" in rules
    finding = next(item for item in report.findings if item.rule_id == "DH-FACT-GROUND-001")
    assert finding.check_id == "T4"
    assert finding.severity == "P2"
    assert finding.claim_ids


def test_t4_skips_recommendation_claims() -> None:
    report = _report("# 方案\n\n建议在现有机房建设边缘平台。\n")
    assert not [item for item in report.findings if item.check_id == "T4"]


def test_t6_flags_absolute_claim_with_local_evidence() -> None:
    report = _report("# 结果\n\n所有节点均达到 99.9% 可用性。\n")
    rules = {finding.rule_id for finding in report.findings}
    assert "DH-FACT-ABS-001" in rules
    finding = next(item for item in report.findings if item.rule_id == "DH-FACT-ABS-001")
    assert finding.check_id == "T6"
    assert finding.severity == "P2"
    assert finding.fact_ids


def test_claim_grounding_reflects_local_attribution() -> None:
    report = _report("# 结果\n\n所有节点均达到 99.9% 可用性。\n\n建议继续观察。\n")
    statuses = {item.status for item in report.claim_grounding}
    assert "attributed" in statuses
    assert "not_checked" in statuses
