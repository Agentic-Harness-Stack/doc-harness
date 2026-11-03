from __future__ import annotations

import pytest
from doc_harness.contracts import (
    AuditReport,
    Coverage,
    CoverageItem,
    Dimension,
    DocumentInfo,
    EngineInfo,
    Issue,
    Policy,
    RunInfo,
    Span,
    Verdict,
)
from pydantic import ValidationError


def base_report(**kwargs):
    data = dict(
        report_id="r2",
        created_at="2026-01-01T00:00:00Z",
        document=DocumentInfo(path="sample.md"),
        engine=EngineInfo(),
        verdict=Verdict(status="pass", summary="ok"),
        dimensions=[Dimension(id="argument", name="argument", status="pass")],
        issues=[],
        l3_proposals=[],
        needs_human=[],
        limitations=[],
        coverage=Coverage(),
        policy=Policy(),
        run=RunInfo(),
    )
    data.update(kwargs)
    return AuditReport(**data)


def test_p0_requires_span_and_evidence():
    issue = Issue(
        id="I1",
        dimension="argument",
        severity="P0",
        layer="L3",
        title="x",
        why="y",
        fix="z",
    )
    with pytest.raises(ValidationError):
        base_report(issues=[issue])


def test_not_audited_cannot_pass():
    coverage = Coverage(items=[CoverageItem(dimension="fact_fidelity", status="not_audited")])
    with pytest.raises(ValidationError):
        base_report(coverage=coverage)


def test_v1_upcast():
    v1 = {
        "schema_version": "1.0.0",
        "report_id": "legacy",
        "created_at": "2026-01-01T00:00:00Z",
        "document": {"path": "legacy.md", "genre": "proposal", "audience": [], "purpose": "decide"},
        "engine": {"name": "doc-harness", "version": "0.1.0", "ruleset_version": "x"},
        "verdict": {"status": "fail", "summary": "legacy"},
        "dimensions": [{"id": "argument", "name": "argument", "status": "fail"}],
        "issues": [
            {
                "id": "I1",
                "dimension": "argument",
                "severity": "P0",
                "layer": "L3",
                "title": "legacy",
                "why": "y",
                "fix": "z",
            }
        ],
        "l3_proposals": [],
        "needs_human": [],
        "limitations": [],
    }
    report = AuditReport.from_dict(v1)
    assert report.schema_version == "2.0.0"
    assert report.issues[0].status == "open"
    assert report.issues[0].fingerprint
    assert report.issues[0].span is not None
    assert report.issues[0].span.span_quality == "degraded"
    assert report.issues[0].evidence


def test_v1_existing_span_is_degraded():
    v1 = {
        "schema_version": "1.0.0",
        "report_id": "legacy",
        "created_at": "2026-01-01T00:00:00Z",
        "document": {"path": "legacy.md"},
        "engine": {"name": "doc-harness", "version": "0.1.0", "ruleset_version": "x"},
        "verdict": {"status": "warn", "summary": "legacy"},
        "dimensions": [],
        "l3_proposals": [],
        "needs_human": [],
        "limitations": [],
        "issues": [
            {
                "id": "I1",
                "dimension": "argument",
                "severity": "P1",
                "layer": "L2",
                "title": "x",
                "why": "y",
                "fix": "z",
                "span": {"start": 1, "end": 3, "text": "abc"},
                "evidence": [{"type": "rule", "ref": "R1"}],
            }
        ],
    }
    report = AuditReport.from_dict(v1)
    assert report.issues[0].span.span_quality == "degraded"
    assert report.issues[0].span.quote_hash


def test_p0_with_span_and_evidence_passes():
    issue = Issue(
        id="I1",
        dimension="argument",
        severity="P0",
        layer="L3",
        title="x",
        why="y",
        fix="z",
        span=Span(start=0, end=1, text="x", block_id="b1", span_quality="exact"),
        evidence=[{"type": "rule", "ref": "R1", "text": "e"}],
    )
    report = base_report(issues=[issue])
    assert report.issues[0].severity == "P0"


def test_v2_requires_coverage_policy_run():
    data = dict(
        report_id="r3",
        created_at="2026-01-01T00:00:00Z",
        document=DocumentInfo(path="x.md"),
        engine=EngineInfo(),
        verdict=Verdict(status="pass", summary="ok"),
        dimensions=[],
        issues=[],
        l3_proposals=[],
        needs_human=[],
        limitations=[],
    )
    with pytest.raises(ValidationError):
        AuditReport(**data)


def test_v1_upcast_maps_determinism_and_model():
    v1 = {
        "schema_version": "1.0.0",
        "report_id": "legacy",
        "created_at": "2026-01-01T00:00:00Z",
        "document": {"path": "legacy.md"},
        "engine": {
            "name": "doc-harness",
            "version": "0.1.0",
            "ruleset_version": "x",
            "deterministic_only": False,
            "model": "gpt-x",
        },
        "verdict": {"status": "warn", "summary": "legacy"},
        "dimensions": [],
        "issues": [],
        "l3_proposals": [],
        "needs_human": [],
        "limitations": [],
    }
    report = AuditReport.from_dict(v1)
    assert report.run.deterministic_class == "D2"
    assert report.run.degraded is True
    assert report.policy.llm_enabled is True
    assert report.run.model == "gpt-x"
