from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from doc_harness.audit import build_truth_report, render_truth_markdown
from doc_harness.audit.claims import build_claim_graph
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.rewrite import OVER_EDIT_FAIL, OVER_EDIT_WARN
from doc_harness.audit.truth.checks import date_sanity, rewrite_preservation
from doc_harness.contracts import (
    DocumentInfo,
    FactGraph,
    ProtectedFact,
    RewriteDraft,
    RewritePlan,
    RewriteResult,
    RewriteVerification,
    Span,
    TruthPolicy,
    TruthReport,
)


def _report(text: str, candidate: str | None = None, *, policy: TruthPolicy | None = None):
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.md"
        source.write_text(text, encoding="utf-8", newline="\n")
        candidate_path = None
        if candidate is not None:
            candidate_path = root / "candidate.md"
            candidate_path.write_text(candidate, encoding="utf-8", newline="\n")
        return build_truth_report(source, candidate=candidate_path, policy=policy)


<<<<<<< HEAD
def test_t1_same_metric_conflict_and_bare_year_abstention() -> None:
=======
def _result(
    *,
    over_editing: float = 0.0,
    blocked: bool = False,
    reasons: list[str] | None = None,
    new_claim_count: int = 0,
) -> RewriteResult:
    plan = RewritePlan(plan_id="RP-test", document=DocumentInfo(path="source.md"))
    draft = RewriteDraft(
        draft_id="RD-test",
        plan_id="RP-test",
        source_sha256="source",
        draft_sha256="draft",
        text="",
    )
    verification = RewriteVerification(
        verdict="fail" if blocked else ("warn" if reasons else "pass"),
        over_editing=over_editing,
        new_claim_count=new_claim_count,
        blocked=blocked,
        reasons=list(reasons or []),
    )
    return RewriteResult(plan=plan, draft=draft, verification=verification, candidate_sha256="candidate")


def _empty_facts() -> FactGraph:
    return FactGraph(graph_id="FG-empty", document=DocumentInfo(path="source.md"))


def test_t1_same_metric_conflict_is_p1() -> None:
>>>>>>> 9eb7989 (fix(truth): address T8 review findings)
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
    assert [finding.check_id for finding in report.findings] == ["T8", "T8"]
    drift = next(finding for finding in report.findings if finding.title == "候选改写改变或丢失受保护事实")
    assert drift.rule_id == "DH-FACT-REWRITE-001"
    assert drift.severity == "P2"
    assert drift.scope == "span"
    assert "70%" in drift.why
    summary = next(finding for finding in report.findings if finding.title == "候选改写未通过验证")
    assert summary.severity == "P1"
    assert summary.scope == "document"
    assert "protected fact drift:" in summary.why


def test_t8_custom_graphs_still_surface_drift_with_candidate(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    source.write_text("# 方案\n\n资源按 70% 用于平台开发。\n", encoding="utf-8")
    candidate = tmp_path / "candidate.md"
    candidate.write_text("# 方案\n\n资源按 50% 用于平台开发。\n", encoding="utf-8")
    fact_graph = build_fact_graph(source)
    claim_graph = build_claim_graph(source, fact_graph=fact_graph)
    custom_facts = fact_graph.model_copy(
        update={"facts": [fact.model_copy(update={"fact_id": "CUSTOM-" + fact.fact_id}) for fact in fact_graph.facts]}
    )
    custom_claims = claim_graph.model_copy(
        update={
            "claims": [
                claim.model_copy(
                    update={
                        "claim_id": "CUSTOM-" + claim.claim_id,
                        "fact_ids": ["CUSTOM-" + fact_id for fact_id in claim.fact_ids],
                    }
                )
                for claim in claim_graph.claims
            ]
        }
    )
    report = build_truth_report(source, candidate=candidate, fact_graph=custom_facts, claim_graph=custom_claims)
    drift = next(finding for finding in report.findings if finding.title == "候选改写改变或丢失受保护事实")
    assert drift.fact_ids
    assert all(fact_id.startswith("PF-") for fact_id in drift.fact_ids)
    assert "70%" in drift.why


def test_t8_p1_when_policy_allows_single_span() -> None:
    report = _report(
        "# 方案\n\n资源按 70% 用于平台开发。\n",
        candidate="# 方案\n\n资源按 50% 用于平台开发。\n",
        policy=TruthPolicy(require_two_spans_for_p1=False),
    )
    drift = next(finding for finding in report.findings if finding.title == "候选改写改变或丢失受保护事实")
    assert drift.severity == "P1"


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


def test_t8_records_candidate_sha256() -> None:
    source = "# 方案\n\n资源按 70% 用于平台开发。\n"
    candidate = "# 方案\n\n资源按 50% 用于平台开发。\n"
    report = _report(source, candidate=candidate)
    expected = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
    assert report.candidate_sha256 == expected
    assert TruthReport.from_dict(report.to_dict()).candidate_sha256 == expected
    assert _report(source).candidate_sha256 == ""


def test_t8_blocked_summary_survives_without_source_facts_or_claims() -> None:
    report = _report(
        "# 说明\n",
        candidate="# 说明\n\n平台采用多区域主动容灾架构，并通过持续演练验证恢复能力。\n",
    )
    assert report.mode == "rewrite"
    summary = next(finding for finding in report.findings if finding.title == "候选改写未通过验证")
    assert summary.severity == "P1"
    assert summary.scope == "document"
    assert summary.spans == [Span(start=0, end=0, text="", quote_hash="", span_quality="degraded")]
    assert summary.fact_ids == []
    assert summary.claim_ids == []
    assert "over-editing" in summary.why
    assert any(finding.title == "候选新增 claim 未验证" for finding in report.findings)
    assert any(finding.title == "候选改写过度改写" for finding in report.findings)


def test_t8_warn_summary_uses_document_scope() -> None:
    result = _result(reasons=["manual review warning"])
    findings = rewrite_preservation(result, _empty_facts(), [])
    summary = next(finding for finding in findings if finding.title == "候选改写有警告")
    assert summary.severity == "P2"
    assert summary.scope == "document"
    assert summary.spans == [Span(start=0, end=0, text="", quote_hash="", span_quality="degraded")]
    assert summary.fact_ids == []
    assert summary.claim_ids == []
    assert "manual review warning" in summary.why


def test_t8_dedicated_findings_suppress_generic_warn_summary() -> None:
    over_editing = rewrite_preservation(_result(reasons=["over-editing: 10.00%"], over_editing=0.1), _empty_facts(), [])
    assert not any(finding.title == "候选改写有警告" for finding in over_editing)
    assert any(finding.title == "候选改写过度改写" for finding in over_editing)

    new_claims = rewrite_preservation(
        _result(reasons=["new unsupported claims: 1"], new_claim_count=1), _empty_facts(), []
    )
    assert not any(finding.title == "候选改写有警告" for finding in new_claims)
    assert any(finding.title == "候选新增 claim 未验证" for finding in new_claims)


@pytest.mark.parametrize(
    ("ratio", "severity"),
    [(OVER_EDIT_WARN + 0.01, "P2"), (OVER_EDIT_FAIL + 0.01, "P1")],
)
def test_t8_over_editing_uses_shared_thresholds(ratio: float, severity: str) -> None:
    findings = rewrite_preservation(_result(over_editing=ratio), _empty_facts(), [])
    over_editing = next(finding for finding in findings if finding.title == "候选改写过度改写")
    assert over_editing.severity == severity
    assert over_editing.scope == "document"
    assert over_editing.spans == [Span(start=0, end=0, text="", quote_hash="", span_quality="degraded")]
    assert over_editing.fact_ids == []
    assert over_editing.claim_ids == []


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
