from __future__ import annotations

import hashlib
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from doc_harness.audit import build_truth_report
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.truth.checks import _same_scope, _time_parts, date_sanity, invalid_dates
from doc_harness.contracts import (
    DocumentInfo,
    FactGraph,
    ProtectedFact,
    Span,
    TruthPolicy,
)


def _report(text: str, *, policy: TruthPolicy | None = None):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        return build_truth_report(source, policy=policy)


def _fact_graph(text: str) -> FactGraph:
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        return build_fact_graph(source)


def _metric_facts(text: str) -> list[ProtectedFact]:
    facts = [fact for fact in _fact_graph(text).facts if fact.kind == "number" and fact.text in {"120", "180"}]
    return [fact.model_copy(update={"entity": "性能"}) for fact in facts]


def _fact(context: str) -> ProtectedFact:
    return ProtectedFact.model_construct(context=context, text="120", section_path=[])


def _date_fact_report(text: str, *, policy: TruthPolicy | None = None):
    start = text.index("2026-02-30")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        fact = ProtectedFact(
            fact_id="PF-DATE",
            kind="date",
            text="2026-02-30",
            normalized="invalid:2026-02-30",
            span=Span(
                start=start,
                end=start + len("2026-02-30"),
                text="2026-02-30",
                block_id="blk-test",
                block_offset_start=0,
                block_offset_end=len("2026-02-30"),
                quote_hash="q1",
                span_quality="exact",
            ),
            value="invalid:2026-02-30",
        )
        graph = FactGraph(
            graph_id="FG-TEST",
            document=DocumentInfo(path=str(source), sha256=hashlib.sha256(text.encode("utf-8")).hexdigest()),
            facts=[fact],
        )
        return build_truth_report(source, fact_graph=graph, policy=policy)


def test_supplied_graph_requires_a_document_sha(tmp_path: Path) -> None:
    source = tmp_path / "doc.md"
    source.write_text("# 性能\n\nP95 延迟为 120 ms。\n", encoding="utf-8")
    facts = build_fact_graph(source)
    missing = facts.model_copy(update={"document": facts.document.model_copy(update={"sha256": ""})})
    with pytest.raises(ValueError, match="sha256"):
        build_truth_report(source, fact_graph=missing)


def test_t1_context_year_wins_over_heading_year() -> None:
    text = "# 2025 年计划\n\nP95 延迟为 120 ms（2026 年）。\n\nP95 延迟为 180 ms（2027 年）。\n"
    facts = [fact for fact in _fact_graph(text).facts if fact.kind == "number"]
    assert sorted(_time_parts(fact)[0] for fact in facts) == [2026, 2027]
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_falls_back_to_heading_year_without_a_context_cue() -> None:
    text = "# 2025 年计划\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n"
    facts = [fact for fact in _fact_graph(text).facts if fact.kind == "number"]
    assert len(facts) == 2
    assert all("年" not in (fact.context or "") for fact in facts)
    assert {_time_parts(fact)[0] for fact in facts} == {2025}
    assert [finding.check_id for finding in _report(text).findings] == ["T1"]


def test_t1_millisecond_values_are_not_time_cues() -> None:
    report = _report("# 性能\n\nP95 延迟为 2000 ms。\n\nP95 延迟为 2020 ms。\n")
    assert [finding.check_id for finding in report.findings] == ["T1"]


def test_t1_quarters_are_distinct_time_cues() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms（2025 Q3）。\n\nP95 延迟为 180 ms（2025 Q4）。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_chinese_quarters_are_distinct_time_cues() -> None:
    text = "# 性能\n\nP95 延迟为 120 ms（2025 年一季度）。\n\nP95 延迟为 180 ms（2025 年第三季度）。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[3] for fact in (left, right)] == [1, 3]
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


@pytest.mark.parametrize("context", ["Q10", "Q2025", "13季度", "过去 3 季度"])
def test_quarter_tokens_require_a_real_quarter(context: str) -> None:
    assert _time_parts(_fact(context))[3] is None


@pytest.mark.parametrize(
    "context",
    [
        "2025 台积电",
        "2025台积电",
        "2025 人民币",
        "2024 分季度",
        "2025 台州",
        "2025 天津",
        "2025 万达",
        "2025 元宇宙",
        "2025 分店",
        "2025 周年",
        "2025 页岩",
        "2025 SLO 达成率",
        "2025 个人数据保护法",
        "2025 个税改革",
        "2025 个股",
        "2025 万一",
        "2025 亿万富翁",
        "2025 万众一心",
    ],
)
def test_bare_years_before_word_like_units_are_years(context: str) -> None:
    assert _time_parts(_fact(context))[0] == int(re.search(r"\d{4}", context).group(0))


@pytest.mark.parametrize(
    "context",
    [
        "2025 分钟",
        "2000 ms",
        "2025 万元",
        "营收 2025 万",
        "销售额 2025 万",
        "工期 2025 天",
        "建设期 2025 天",
        "超时 2025 秒",
        "达到 2025 个节点",
        "共计 2025 台",
        "提升至 2025 台",
        "人数 2025 人",
        "单价 2025 元",
        "营收 2025 万台",
        "合计 2025 万人次",
        "营收 2025 万美元",
        "费用 2025 亿美元",
        "日志量 2025 万条",
        "累计 2025 万名用户",
        "用电量 2025 万千瓦时",
        "2025 个月",
        "共 2025 个人",
        "共 2024 个人",
    ],
)
def test_strong_units_suppress_year_cues(context: str) -> None:
    assert _time_parts(_fact(context))[0] is None


@pytest.mark.parametrize("context", ["2025 项目", "2025 元数据", "2025 台湾", "2025 天气"])
def test_word_like_unit_starts_stay_years(context: str) -> None:
    assert _time_parts(_fact(context))[0] == 2025


def test_t1_bare_years_before_word_like_units_stay_distinct() -> None:
    text = "# 性能\n\n2025 台积电 P95 延迟为 120 ms。\n\n2026 台积电 P95 延迟为 180 ms。\n"
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_amount_units_are_not_year_cues() -> None:
    text = "# 营收\n\n营收 2024 万，P95 延迟为 120 ms。\n\n营收 2025 万，P95 延迟为 180 ms。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[0] for fact in (left, right)] == [None, None]
    assert any(
        finding.check_id == "T1" and {span.text for span in finding.spans} == {"120", "180"}
        for finding in _report(text).findings
    )


def test_t1_count_units_are_not_year_cues() -> None:
    text = "# 性能\n\n共 2024 个节点，P95 延迟为 120 ms。\n\n共 2025 个节点，P95 延迟为 180 ms。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[0] for fact in (left, right)] == [None, None]
    assert any(
        finding.check_id == "T1" and {span.text for span in finding.spans} == {"120", "180"}
        for finding in _report(text).findings
    )


def test_t1_chapter_numbers_are_not_quarters() -> None:
    text = "# 性能\n\nP95 延迟为 120 ms（第2章）。\n\nP95 延迟为 180 ms（第3章）。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[3] for fact in (left, right)] == [None, None]
    assert _same_scope(left, right)
    assert any(
        finding.check_id == "T1" and {span.text for span in finding.spans} == {"120", "180"}
        for finding in _report(text).findings
    )


def test_t1_year_month_cues_derive_month_granularity() -> None:
    text = "# 性能\n\n2025-03 P95 延迟为 120 ms。\n\n2025-04 P95 延迟为 180 ms。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[:2] for fact in (left, right)] == [(2025, 3), (2025, 4)]
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


@pytest.mark.parametrize(
    ("left_cue", "right_cue"),
    [("（2025）", "（2026）"), ("2025", "2026")],
)
def test_t1_parenthesised_and_bare_years_are_time_cues(left_cue: str, right_cue: str) -> None:
    text = f"# 性能\n\nP95 延迟为 120 ms，{left_cue}。\n\nP95 延迟为 180 ms，{right_cue}。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[0] for fact in (left, right)] == [2025, 2026]
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_mixed_cue_granularity_does_not_conflict() -> None:
    text = "# 性能\n\nP95 延迟为 120 ms（2025 年）。\n\nP95 延迟为 180 ms（2025 年 3 月）。\n"
    left, right = _metric_facts(text)
    assert _time_parts(left)[:3] == (2025, None, None)
    assert _time_parts(right)[:3] == (2025, 3, None)
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_one_sided_time_cue_does_not_conflict() -> None:
    text = "# 性能\n\n2025 年 P95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n"
    left, right = _metric_facts(text)
    assert _time_parts(left)[0] == 2025
    assert _time_parts(right)[0] is None
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_full_date_day_granularity_does_not_conflict() -> None:
    text = "# 性能\n\n2025-03-01 P95 延迟为 120 ms。\n\n2025-03-15 P95 延迟为 180 ms。\n"
    left, right = _metric_facts(text)
    assert [_time_parts(fact)[:3] for fact in (left, right)] == [(2025, 3, 1), (2025, 3, 15)]
    assert not _same_scope(left, right)
    assert not [finding for finding in _report(text).findings if finding.check_id == "T1"]


def test_t1_different_metrics_do_not_conflict() -> None:
    report = _report("# 性能\n\nP95 延迟为 120 ms。\n\nP99 延迟为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_different_time_context_does_not_conflict() -> None:
    report = _report("# 性能\n\n2025 年 P95 延迟为 120 ms。\n\n2026 年 P95 延迟为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t1_target_vs_actual_same_sentence_does_not_conflict() -> None:
    report = _report("# 性能\n\nP95 延迟当前为 120 ms，P95 延迟目标为 180 ms。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T1"]


def test_t2_relative_growth_is_not_a_share_finding() -> None:
    report = _report("# 增长\n\n收入同比增长 120%。\n")
    assert not [finding for finding in report.findings if finding.check_id == "T2"]


def test_single_span_policy_keeps_two_span_t1_p1_but_changes_single_span() -> None:
    t1_text = "# 2025 年计划\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n"
    default_t1 = [finding for finding in _report(t1_text).findings if finding.check_id == "T1"]
    relaxed_t1 = [
        finding
        for finding in _report(t1_text, policy=TruthPolicy(require_two_spans_for_p1=False)).findings
        if finding.check_id == "T1"
    ]
    assert [(finding.severity, len(finding.spans)) for finding in default_t1] == [("P1", 2)]
    assert [(finding.severity, len(finding.spans)) for finding in relaxed_t1] == [("P1", 2)]

    date_text = "# 计划\n\n计划于 2026-02-30 上线。\n"
    default_date = [
        finding for finding in _date_fact_report(date_text).findings if finding.rule_id == "DH-FACT-DATE-002"
    ]
    relaxed_date = [
        finding
        for finding in _date_fact_report(date_text, policy=TruthPolicy(require_two_spans_for_p1=False)).findings
        if finding.rule_id == "DH-FACT-DATE-002"
    ]
    assert [(finding.severity, len(finding.spans)) for finding in default_date] == [("P2", 1)]
    assert [(finding.severity, len(finding.spans)) for finding in relaxed_date] == [("P1", 1)]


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


def test_t3_invalid_date_is_reported_once() -> None:
    report = _report("# 计划\n\n计划于 2026-02-30 上线。\n")
    findings = [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]
    assert len(findings) == 1
    assert report.verdict.p2 == 1


def test_t3_text_fallback_suppresses_dates_already_emitted_by_date_sanity() -> None:
    text = "# 计划\n\n计划于 2026-02-30 上线。\n"
    report = _date_fact_report(text)
    findings = [finding for finding in report.findings if finding.rule_id == "DH-FACT-DATE-002"]
    assert len(findings) == 1
    assert findings[0].severity == "P2"
    assert findings[0].spans[0].span_quality == "exact"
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
