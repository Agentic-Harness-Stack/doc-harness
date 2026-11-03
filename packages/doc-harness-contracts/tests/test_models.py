from __future__ import annotations

import pytest
from doc_harness.contracts import (
    AuditReport,
    Coverage,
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


def minimal_report() -> AuditReport:
    return AuditReport(
        report_id="r1",
        created_at="2026-01-01T00:00:00Z",
        document=DocumentInfo(path="sample.md", genre="proposal", audience=["技术负责人"], purpose="decide"),
        engine=EngineInfo(),
        verdict=Verdict(status="pass", summary="ok"),
        dimensions=[Dimension(id="argument", name="论证", status="pass")],
        issues=[],
        l3_proposals=[],
        needs_human=[],
        limitations=[],
        coverage=Coverage(),
        policy=Policy(),
        run=RunInfo(),
    )


def test_roundtrip():
    report = minimal_report()
    data = report.to_dict()
    assert data["schema_version"] == "2.0.0"
    assert AuditReport.from_dict(data).report_id == "r1"


def test_span_offsets_are_non_negative():
    with pytest.raises(ValidationError):
        Span(start=-1, end=2, text="x")


def test_invalid_severity_rejected():
    with pytest.raises(ValidationError):
        Issue(
            id="i1",
            dimension="argument",
            severity="critical",
            layer="L3",
            title="x",
            why="y",
            fix="z",
        )
