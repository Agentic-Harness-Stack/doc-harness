from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_truth_report, render_truth_markdown
from doc_harness.audit.truth.checks import date_sanity, invalid_dates
from doc_harness.contracts import (
    DocumentInfo,
    FactGraph,
    ProtectedFact,
    Span,
    TruthPolicy,
    TruthReport,
)


def _report(text: str, *, policy: TruthPolicy | None = None):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "source.md"
        source.write_text(text, encoding="utf-8")
        return build_truth_report(source, policy=policy)


def test_t1_same_metric_conflict_is_p1() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    assert report.verdict.status == "review"
    assert [finding.check_id for finding in report.findings] == ["T1"]
    finding = report.findings[0]
    assert finding.severity == "P1"
    assert finding.rule_id == "DH-FACT-NUM-002"
    assert [span.text for span in finding.spans] == ["120", "180"]


def test_t1_different_metrics_do_not_conflict() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP99 延迟为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_different_time_context_does_not_conflict() -> None:
    report = _report("# 性能\n\n2025 年 P95 延迟为 120 ms。\n\n2026 年 P95 延迟为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_context_year_wins_over_heading_year() -> None:
    report = _report("# 2025 计划\n\nP95 延迟为 120 ms（2026 年）。\n\nP95 延迟为 180 ms（2027 年）。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_falls_back_to_heading_year_without_a_context_cue() -> None:
    report = _report("# 2025 计划\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    assert [finding.check_id for finding in report.findings] == ["T1"]


def test_t1_millisecond_values_are_not_time_cues() -> None:
    report = _report("# 性能\n\nP95 延迟为 2000 ms。\n\nP95 延迟为 2020 ms。\n")
    assert [finding.check_id for finding in report.findings] == ["T1"]


def test_t1_quarters_are_distinct_time_cues() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms（2025 Q3）。\n\nP95 延迟为 180 ms（2025 Q4）。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_two_spans_stay_p1_when_single_span_downgrade_is_disabled() -> None:
    report = _report(
        "# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n",
        policy=TruthPolicy(require_two_spans_for_p1=False),
    )
    findings = [finding for finding in report.findings if finding.check_id == "T1"]
    assert len(findings) == 1
    assert findings[0].severity == "P1"


def test_t1_target_vs_actual_same_sentence_does_not_conflict() -> None:
    report = _report("# 性能\n\nP95 延迟当前为 120 ms，P95 延迟目标为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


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


def test_t2_valid_range_and_share_percentage_are_clean() -> None:
    report = _report("# 容量\n\n支持 0–6 个实例。\n\n当前覆盖率达到 80%。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T2"]


def test_t2_share_over_100_with_absolute_growth_wording_still_fires() -> None:
    report = _report("# 覆盖率\n\n覆盖率提升至 120%。\n")
    assert any(finding.rule_id == "DH-FACT-PCT-001" for finding in report.findings)


def test_t2_relative_growth_is_not_a_share_finding() -> None:
    report = _report("# 增长\n\n收入同比增长 120%。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T2"]


def test_t3_end_to_end_invalid_date() -> None:
    report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    assert any(finding.rule_id == "DH-FACT-DATE-002" for finding in report.findings)


def test_t3_invalid_date_is_reported_once() -> None:
    report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    findings = [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]
    assert len(findings) == 1
    assert report.verdict.p2 == 1


def test_t3_text_fallback_suppresses_dates_already_emitted_by_date_sanity() -> None:
    text = "# 计划\n\n计划于 2026-02-30 上线。\n"
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.md"
        source.write_text(text, encoding="utf-8")
        fact = ProtectedFact(
            fact_id="PF-DATE",
            kind="date",
            text="2026-02-30",
            normalized="invalid:2026-02-30",
            span=Span(
                start=text.index("2026-02-30"),
                end=text.index("2026-02-30") + len("2026-02-30"),
                text="2026-02-30",
                block_id="blk-test",
                block_offset_start=0,
                block_offset_end=10,
                quote_hash="q1",
                span_quality="exact",
            ),
            value="invalid:2026-02-30",
        )
        graph = FactGraph(graph_id="FG-TEST", document=DocumentInfo(path=str(source)), facts=[fact])
        report = build_truth_report(source, fact_graph=graph)
    findings = [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]
    assert len(findings) == 1
    assert findings[0].severity == "P2"
    assert report.verdict.p2 == 1


def test_t3_text_fallback_skips_code_tables_comments_and_revisions() -> None:
    prose = "计划于 2026-02-30 上线。"
    text = "\n\n".join(
        [
            prose,
            "<!-- 备注 2026-02-30 -->",
            "```\n2026-02-30\n```",
            "| 日期 |\n|---|\n| 2026-02-30 |",
        ]
    )
    blocks = [
        {"type": "paragraph", "text": prose},
        {"type": "paragraph", "text": "<!-- 备注 2026-02-30 -->"},
        {"type": "code", "text": "2026-02-30"},
        {"type": "table", "rows": [["日期"], ["2026-02-30"]]},
        {"type": "comment", "text": "2026-02-30"},
        {"type": "revision", "text": "2026-02-30"},
    ]
    findings = invalid_dates(text, blocks)
    assert len(findings) == 1
    assert findings[0].spans[0].start == text.index("2026-02-30")


def test_t3_end_to_end_skips_code_tables_and_comments() -> None:
    report = _report(
        "# 计划\n\n<!-- 备注 2026-02-30 -->\n\n```\n计划于 2026-02-30 上线。\n```\n\n| 日期 |\n|---|\n| 2026-02-30 |\n"
    )
    assert not [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]


def test_t3_p1_when_policy_allows_single_span() -> None:
    report = _report(
        "# 计划\n\n计划于 13月 上线。\n",
        policy=TruthPolicy(require_two_spans_for_p1=False),
    )
    findings = [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]
    assert len(findings) == 1
    assert findings[0].severity == "P1"
    assert report.verdict.p1 == 1


def test_t3_invalid_date_fact_is_p1() -> None:
    fact = ProtectedFact(
        fact_id="PF-DATE",
        kind="date",
        text="2026-02-30",
        normalized="2026-02-30",
        span=Span(
            start=0,
            end=10,
            text="2026-02-30",
            block_id="b1",
            block_offset_start=0,
            block_offset_end=10,
            quote_hash="q1",
            span_quality="exact",
        ),
        value="invalid:2026-02-30",
    )
    findings = date_sanity([fact])
    assert len(findings) == 1
    assert findings[0].severity == "P1"
    assert findings[0].rule_id == "DH-FACT-DATE-002"


def test_unchecked_claims_are_honest() -> None:
    report = _report("# 方案\n\n建议在现有机房建设边缘平台。\n")
    assert report.verdict.status == "review"
    assert report.findings == []
    assert report.claim_grounding
    assert all(item.status == "not_checked" for item in report.claim_grounding)
    assert any(item.check_id == "T4" and item.status == "not_audited" for item in report.coverage)
    assert any("does not mean the document is true" in item for item in report.limitations)


def test_markdown_and_roundtrip() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    markdown = render_truth_markdown(report)
    assert "Truth report: REVIEW" in markdown
    assert "DH-FACT-NUM-002" in markdown
    assert "not external fact verification" in markdown
    assert TruthReport.from_dict(report.to_dict()).report_id == report.report_id
