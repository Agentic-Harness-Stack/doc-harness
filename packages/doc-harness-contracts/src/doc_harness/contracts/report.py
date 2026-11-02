"""Top-level audit report contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .common import Artifact, Dimension, DocumentInfo, EngineInfo, NeedsHuman, Verdict
from .issue import Issue
from .l3 import L3Proposal
from .version import SCHEMA_VERSION


class AuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = SCHEMA_VERSION
    report_id: str
    created_at: str
    document: DocumentInfo
    engine: EngineInfo
    verdict: Verdict
    dimensions: list[Dimension]
    issues: list[Issue]
    l3_proposals: list[L3Proposal]
    needs_human: list[NeedsHuman]
    limitations: list[str]
    artifacts: list[Artifact] = Field(default_factory=list)

    def to_dict(self) -> dict:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict) -> AuditReport:
        return cls.model_validate(data)


def validate_report(report: dict) -> AuditReport:
    return AuditReport.model_validate(report)
