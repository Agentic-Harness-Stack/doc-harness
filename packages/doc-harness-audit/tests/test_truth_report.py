from __future__ import annotations

from pathlib import Path

import pytest
from doc_harness.audit.claims import build_claim_graph
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.truth.report import _downgrade_single_span_p1, _report_id, _verdict, build_truth_report
from doc_harness.contracts import (
    ClaimGrounding,
    Evidence,
    Span,
    TruthCoverageItem,
    TruthFinding,
    TruthPolicy,
)


def _cov(*statuses: str) -> list[TruthCoverageItem]:
    return [TruthCoverageItem(check_id="T1", status=status) for status in statuses]


def test_verdict_requires_every_check_audited() -> None:
    assert _verdict(_cov("partial"), []).status == "review"
    assert _verdict(_cov("audited", "partial"), []).status == "review"
    assert _verdict(_cov("audited"), []).status == "clean"


def test_report_id_covers_full_finding_and_grounding() -> None:
    finding = TruthFinding.model_construct(
        finding_id="TF-1", rule_id="DH-TRUTH", check_id="T1", severity="P2", relation="contradicts", title="title"
    )
    grounding = ClaimGrounding(claim_id="C-1", status="not_checked", reason="a")
    base = _report_id("sha", TruthPolicy(), [finding], _cov("audited"), [grounding])
    evidence = finding.model_copy(update={"evidence": [Evidence(type="fact", ref="F-1")]})
    assert _report_id("sha", TruthPolicy(), [evidence], _cov("audited"), [grounding]) != base
    changed = grounding.model_copy(update={"reason": "b"})
    assert _report_id("sha", TruthPolicy(), [finding], _cov("audited"), [changed]) != base


def test_supplied_graphs_must_match_the_source(tmp_path: Path) -> None:
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    first.write_text("# 性能\n\nP95 为 120 ms。\n", encoding="utf-8")
    second.write_text("# 性能\n\nP95 为 180 ms。\n", encoding="utf-8")
    facts = build_fact_graph(first)
    other = build_claim_graph(second, fact_graph=build_fact_graph(second))
    with pytest.raises(ValueError, match="path"):
        build_truth_report(first, fact_graph=facts, claim_graph=other)
    same = other.model_copy(update={"document": other.document.model_copy(update={"path": str(first)})})
    with pytest.raises(ValueError, match="sha256"):
        build_truth_report(first, fact_graph=facts, claim_graph=same)


def test_single_span_p1_exemption_uses_explicit_document_scope() -> None:
    empty_span = Span(start=0, end=0, text="", quote_hash="", span_quality="degraded")
    finding = TruthFinding(
        finding_id="TF-1",
        rule_id="DH-FACT-REWRITE-001",
        check_id="T8",
        severity="P1",
        relation="contradicts",
        title="t",
        why="w",
        fix="f",
        spans=[empty_span],
        evidence=[Evidence(type="rule", ref="rewrite.blocked")],
    )
    assert finding.scope == "span"
    assert _downgrade_single_span_p1([finding], TruthPolicy())[0].severity == "P2"
    document = finding.model_copy(update={"scope": "document"})
    assert _downgrade_single_span_p1([document], TruthPolicy())[0].severity == "P1"
