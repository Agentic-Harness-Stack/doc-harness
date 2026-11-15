from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_truth_report, render_truth_markdown
from doc_harness.contracts import TruthPolicy, TruthReport


def _report(text: str, candidate: str | None = None, *, policy: TruthPolicy | None = None):
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        candidate_path = None
        if candidate is not None:
            candidate_path = root / "candidate.md"
            candidate_path.write_text(candidate, encoding="utf-8", newline="\n")
        return build_truth_report(source, candidate=candidate_path, policy=policy)


def test_t1_same_metric_conflict_and_bare_year_abstention() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    assert report.verdict.status == "review"
    assert [finding.check_id for finding in report.findings] == ["T1"]
    finding = report.findings[0]
    assert (finding.severity, finding.rule_id) == ("P1", "DH-FACT-NUM-002")
    assert [span.text for span in finding.spans] == ["120", "180"]
    bare = _report("# 性能\n\nP95 延迟为 120 ms，2025。\n\nP95 延迟为 180 ms，2026。\n")
    assert not [finding for finding in bare.findings if finding.check_id == "T1"]


def test_t2_reversed_range_and_share_percentage() -> None:
    report = _report("# 容量\n\n支持 1–0 个实例。\n\n当前覆盖率达到 120%。\n")
    checks = {(finding.check_id, finding.rule_id) for finding in report.findings}
    assert {("T2", "DH-FACT-RANGE-001"), ("T2", "DH-FACT-PCT-001")} <= checks
    assert (report.verdict.p1, report.verdict.p2) == (0, 2)


def test_t2_single_span_policy_clean_and_absolute_growth_cases() -> None:
    reversed_range = "# 容量\n\n支持 1–0 个实例。\n\n当前覆盖率达到 120%。\n"
    relaxed = _report(reversed_range, policy=TruthPolicy(require_two_spans_for_p1=False))
    assert relaxed.verdict.p1 == 2
    clean = _report("# 容量\n\n支持 0–6 个实例。\n\n当前覆盖率达到 80%。\n")
    growth = _report("# 覆盖率\n\n覆盖率提升至 120%。\n")
    assert not [finding for finding in clean.findings if finding.check_id == "T2"]
    assert any(finding.rule_id == "DH-FACT-PCT-001" for finding in growth.findings)


<<<<<<< HEAD
def test_t3_invalid_date_and_unchecked_claims_are_honest() -> None:
    date_report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    assert any(finding.rule_id == "DH-FACT-DATE-002" for finding in date_report.findings)
=======
def test_t3_end_to_end_invalid_date() -> None:
    report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    assert any(finding.rule_id == "DH-FACT-DATE-002" for finding in report.findings)


def test_t8_surfaces_candidate_fact_drift() -> None:
    report = _report(
        "# 方案\n\n资源按 70% 用于平台开发，20% 用于试点。\n",
        candidate="# 方案\n\n资源按 50% 用于平台开发，20% 用于试点。\n",
    )
    assert report.mode == "rewrite"
    assert [finding.check_id for finding in report.findings] == ["T8"]
    assert report.findings[0].rule_id == "DH-FACT-REWRITE-001"
    assert report.findings[0].severity == "P2"
    assert "70%" in report.findings[0].why


def test_t8_p1_when_policy_allows_single_span() -> None:
    report = _report(
        "# 方案\n\n资源按 70% 用于平台开发。\n",
        candidate="# 方案\n\n资源按 50% 用于平台开发。\n",
        policy=TruthPolicy(require_two_spans_for_p1=False),
    )
    assert report.findings[0].severity == "P1"


def test_t8_identical_candidate_has_no_findings() -> None:
    source = "# 方案\n\n资源按 70% 用于平台开发，20% 用于试点。\n"
    report = _report(source, candidate=source)
    assert report.mode == "rewrite"
    assert report.findings == []


def test_t8_report_id_changes_with_candidate() -> None:
    source = "# 方案\n\n资源按 70% 用于平台开发。\n"
    first = _report(source, candidate="# 方案\n\n资源按 50% 用于平台开发。\n")
    second = _report(source, candidate="# 方案\n\n资源按 60% 用于平台开发。\n")
    assert first.report_id != second.report_id


def test_t8_claim_drift_uses_registered_rule() -> None:
    report = _report(
        "# 结果\n\n覆盖率提升 20%，来源：2026 Q3 监控报告。\n",
        candidate="# 结果\n\n覆盖率有所提升。\n",
    )
    rules = {finding.rule_id for finding in report.findings}
    assert "DH-FACT-CLAIM-001" in rules
    claim_finding = next(finding for finding in report.findings if finding.rule_id == "DH-FACT-CLAIM-001")
    assert claim_finding.claim_ids
    assert claim_finding.severity in {"P1", "P2"}



def test_unchecked_claims_are_honest() -> None:
>>>>>>> 18a8e82 (feat(truth): add T8 rewrite preservation checks)
    report = _report("# 方案\n\n建议在现有机房建设边缘平台。\n")
    assert (report.verdict.status, report.findings) == ("review", [])
    assert report.claim_grounding and all(item.status == "not_checked" for item in report.claim_grounding)
    assert any(item.check_id == "T4" and item.status == "not_audited" for item in report.coverage)
    assert any("does not mean the document is true" in item for item in report.limitations)


def test_markdown_and_roundtrip() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    markdown = render_truth_markdown(report)
    assert "Truth report: REVIEW" in markdown
    assert "DH-FACT-NUM-002" in markdown
    assert "not external fact verification" in markdown
    assert TruthReport.from_dict(report.to_dict()).report_id == report.report_id
