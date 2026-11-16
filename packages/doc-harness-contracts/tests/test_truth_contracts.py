from __future__ import annotations

import pytest
from doc_harness.contracts import (
    ClaimGrounding,
    DocumentInfo,
    Evidence,
    Span,
    TruthCoverageItem,
    TruthFinding,
    TruthPolicy,
    TruthReport,
    TruthVerdict,
)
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


def _report(finding: TruthFinding | None = None, *, candidate_sha256: str = "") -> TruthReport:
    findings = [finding] if finding else []
    return TruthReport(
        report_id="TR-1",
        created_at="2026-01-01T00:00:00+00:00",
        document=DocumentInfo(path="sample.md"),
        candidate_sha256=candidate_sha256,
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


def test_scope_defaults_to_span_and_roundtrips_document() -> None:
    finding = _finding()
    assert finding.scope == "span"
    data = _report(finding).to_dict()
    assert data["findings"][0]["scope"] == "span"
    document = finding.model_copy(update={"scope": "document"})
    assert TruthReport.from_dict(_report(document).to_dict()).findings[0].scope == "document"


def test_candidate_sha256_roundtrip() -> None:
    digest = "a" * 64
    report = _report(_finding(), candidate_sha256=digest)
    data = report.to_dict()
    assert data["candidate_sha256"] == digest
    assert TruthReport.from_dict(data).candidate_sha256 == digest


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


def test_as_of_requires_iso_date() -> None:
    assert TruthPolicy(as_of="2026-11-15").as_of == "2026-11-15"
    for value in ("2026/11/15", "2026-02-30"):
        with pytest.raises(ValidationError):
            TruthPolicy(as_of=value)


def test_attributed_requires_support() -> None:
    with pytest.raises(ValidationError):
        ClaimGrounding(claim_id="C-1", status="attributed")
    grounding = ClaimGrounding(claim_id="C-1", status="attributed", source_kinds=["attribution"])
    assert grounding.source_kinds == ["attribution"]
    for status in ("grounded", "contradicted"):
        with pytest.raises(ValidationError):
            ClaimGrounding(claim_id="C-1", status=status, source_kinds=["none"])
    ClaimGrounding(claim_id="C-1", status="grounded", fact_ids=["F-1"])
    ClaimGrounding(claim_id="C-1", status="contradicted", evidence_ids=["E-1"])
    with pytest.raises(ValidationError):
        ClaimGrounding(claim_id="C-1", status="attributed", source_kinds=["vague"])
