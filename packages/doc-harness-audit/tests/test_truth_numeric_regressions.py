from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_truth_report
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.truth.checks import _time_parts, invalid_dates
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
