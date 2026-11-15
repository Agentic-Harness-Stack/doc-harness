from __future__ import annotations

import pytest
from doc_harness.contracts import (
    ClaimGrounding,
    DocumentInfo,
    Evidence,
    GroundingStatus,
    Span,
    TruthCoverageItem,
    TruthFinding,
    TruthPolicy,
    TruthRelation,
    TruthReport,
    TruthVerdict,
)
from doc_harness.contracts.truth import _span_identity
from pydantic import ValidationError


def _span(text: str = "120", start: int = 0) -> Span:
    return Span(
        start=start,
        end=start + len(text),
        text=text,
        block_id="b1",
        block_offset_start=0,
        block_offset_end=len(text),
        quote_hash="q1",
        span_quality="exact",
    )


def _finding(severity: str = "P1") -> TruthFinding:
    return TruthFinding(
        finding_id="TF-1",
        rule_id="DH-FACT-NUM-002",
        check_id="T1",
        severity=severity,
        relation="contradicts",
        title="t",
        why="w",
        fix="f",
        spans=[_span()],
        evidence=[Evidence(type="fact", ref="PF-1", text="120")],
        needs_human=True,
    )


def _report(finding: TruthFinding | None = None) -> TruthReport:
    findings = [finding] if finding else []
    return TruthReport(
        report_id="TR-1",
        created_at="2026-01-01T00:00:00+00:00",
        document=DocumentInfo(path="sample.md"),
        policy=TruthPolicy(),
        verdict=TruthVerdict(status="review" if findings else "clean", p1=len(findings)),
        findings=findings,
        claim_grounding=[ClaimGrounding(claim_id="C-1", status="not_checked")],
        coverage=[TruthCoverageItem(check_id="T1", status="partial", scope="test")],
        limitations=["not external fact verification"],
    )


def test_roundtrip() -> None:
    report = _report(_finding())
    data = report.to_dict()
    assert data["schema_version"] == "1.0.0"
    assert TruthReport.from_dict(data).findings[0].rule_id == "DH-FACT-NUM-002"


def test_p1_requires_evidence() -> None:
    with pytest.raises(ValidationError):
        TruthFinding(
            finding_id="TF-1",
            rule_id="DH-FACT-NUM-002",
            check_id="T1",
            severity="P1",
            relation="contradicts",
            title="t",
            why="w",
            fix="f",
            spans=[_span()],
        )


def test_p0_requires_two_exact_spans() -> None:
    with pytest.raises(ValidationError):
        _finding("P0")

    finding = TruthFinding(
        finding_id="TF-2",
        rule_id="DH-FACT-NUM-002",
        check_id="T1",
        severity="P0",
        relation="contradicts",
        title="t",
        why="w",
        fix="f",
        spans=[_span("120", 0), _span("180", 10)],
        evidence=[Evidence(type="fact", ref="PF-1", text="120")],
    )
    assert len(finding.spans) == 2


def _p0_finding(spans: list[Span]) -> TruthFinding:
    return TruthFinding(
        finding_id="TF-3",
        rule_id="DH-FACT-NUM-002",
        check_id="T1",
        severity="P0",
        relation="contradicts",
        title="t",
        why="w",
        fix="f",
        spans=spans,
        evidence=[Evidence(type="fact", ref="PF-1", text="120")],
    )


def test_p0_rejects_duplicate_spans() -> None:
    with pytest.raises(ValidationError, match="distinct spans"):
        _p0_finding([_span("120", 0), _span("120", 0)])


def test_span_identity_uses_quote_hash_when_block_id_is_empty() -> None:
    first = _span("120", 0).model_copy(update={"block_id": "", "quote_hash": "q1", "span_quality": "degraded"})
    second = _span("120", 0).model_copy(update={"block_id": "", "quote_hash": "q2", "span_quality": "degraded"})
    assert _span_identity(first) != _span_identity(second)
    assert _span_identity(first) == _span_identity(first.model_copy(update={"text": "other"}))


def test_truth_policy_rejects_info_fail_on() -> None:
    with pytest.raises(ValidationError):
        TruthPolicy(fail_on=["info"])


def test_truth_policy_records_as_of_without_inert_llm_field() -> None:
    policy = TruthPolicy(as_of="2026-11-15")
    assert policy.as_of == "2026-11-15"
    assert policy.require_two_spans_for_p1 is True
    assert "llm_enabled" not in TruthPolicy.model_fields


@pytest.mark.parametrize("status", ["grounded", "contradicted"])
def test_grounding_requires_support_ids(status: GroundingStatus) -> None:
    with pytest.raises(ValidationError):
        ClaimGrounding(claim_id="C-1", status=status)

    assert ClaimGrounding(claim_id="C-1", status=status, fact_ids=["PF-1"]).fact_ids == ["PF-1"]
    assert ClaimGrounding(claim_id="C-1", status=status, evidence_ids=["E-1"]).evidence_ids == ["E-1"]


def test_truth_relation_and_grounding_status_are_exported() -> None:
    assert TruthRelation is not None
    assert GroundingStatus is not None
