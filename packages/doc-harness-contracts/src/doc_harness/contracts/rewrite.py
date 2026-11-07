"""Read-only rewrite plan, draft, and verification contracts."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import DocumentInfo

RewriteLevel = Literal["L1", "L2", "L3"]
RewriteVerdict = Literal["pass", "warn", "fail"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RewriteUnit(_Strict):
    unit_id: str
    level: RewriteLevel
    start: int
    end: int
    original: str
    replacement: str
    reason: str = ""
    fact_ids: list[str] = Field(default_factory=list)
    claim_ids: list[str] = Field(default_factory=list)


class RewritePlan(_Strict):
    schema_version: str = "1.0.0"
    plan_id: str
    document: DocumentInfo
    units: list[RewriteUnit] = Field(default_factory=list)
    protected_fact_ids: list[str] = Field(default_factory=list)
    claim_ids: list[str] = Field(default_factory=list)
    issue_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class RewriteDraft(_Strict):
    schema_version: str = "1.0.0"
    draft_id: str
    plan_id: str
    source_sha256: str
    draft_sha256: str
    text: str
    applied_unit_ids: list[str] = Field(default_factory=list)
    rejected_units: list[str] = Field(default_factory=list)


class FactDrift(_Strict):
    kind: str
    fact_id: str
    before: str
    after: str = ""
    reason: str


class ClaimDrift(_Strict):
    claim_id: str
    reason: str
    fact_ids: list[str] = Field(default_factory=list)


class RewriteVerification(_Strict):
    schema_version: str = "1.0.0"
    verdict: RewriteVerdict
    fact_drifts: list[FactDrift] = Field(default_factory=list)
    claim_drifts: list[ClaimDrift] = Field(default_factory=list)
    over_editing: float = Field(default=0, ge=0, le=1)
    new_claim_count: int = 0
    blocked: bool = False
    reasons: list[str] = Field(default_factory=list)


class RewriteResult(_Strict):
    schema_version: str = "1.0.0"
    plan: RewritePlan
    draft: RewriteDraft
    verification: RewriteVerification
    verification_sha256: str = ""
    candidate_b64: str = ""
    candidate_sha256: str = ""
    candidate_suffix: str = ""

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RewriteResult:
        return cls.model_validate(data)
