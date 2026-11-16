"""Read-only truth and grounding contracts.

These contracts describe *grounding and internal consistency*, not external fact
verification. A clean report means no deterministic inconsistency was found in
the audited scope; it does not mean the document is true.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .common import DeterminismClass, DocumentInfo, Evidence, Span
from .ledger import SourceKind

TruthCheckId = Literal["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]
TruthCheckStatus = Literal["audited", "partial", "not_audited", "abstained", "skipped"]
TruthSeverity = Literal["P0", "P1", "P2"]
TruthRelation = Literal["supports", "contradicts", "missing", "mentions"]
TruthVerdictStatus = Literal["clean", "review", "blocked", "not_audited"]
GroundingStatus = Literal["grounded", "attributed", "unverified", "contradicted", "not_checked"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TruthPolicy(_Strict):
    """Policy for a read-only truth report.

    The CLI defaults to no failing severities; callers opt in with ``--fail-on``.
    ``as_of`` records the evaluation baseline for auditability; no current check
    uses it. ``require_two_spans_for_p1`` is consumed by the follow-up check
    implementation.
    """

    version: str = "1.0"
    fail_on: list[TruthSeverity] = Field(default_factory=list)
    require_two_spans_for_p1: bool = True
    as_of: str = ""

    @field_validator("as_of")
    @classmethod
    def _check_as_of(cls, value: str) -> str:
        if value and (len(value) != 10 or date.fromisoformat(value).isoformat() != value):
            raise ValueError("as_of must be empty or an ISO YYYY-MM-DD date")
        return value


def _span_identity(span: Span) -> tuple[str, int, int, str]:
    if span.block_id:
        return (span.block_id, span.start, span.end, "")
    return ("", span.start, span.end, span.quote_hash)


class TruthFinding(_Strict):
    finding_id: str
    rule_id: str
    check_id: TruthCheckId
    severity: TruthSeverity
    relation: TruthRelation
    scope: Literal["span", "document"] = "span"
    title: str
    why: str
    fix: str
    spans: list[Span] = Field(min_length=1, max_length=2)
    claim_ids: list[str] = Field(default_factory=list)
    fact_ids: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = Field(default=0.7, ge=0, le=1)
    needs_human: bool = True
    determinism_class: DeterminismClass = "D0"
    false_positive_note: str = ""

    @model_validator(mode="after")
    def _check_evidence(self) -> TruthFinding:
        if self.severity in {"P0", "P1"} and not self.evidence:
            raise ValueError("P0/P1 truth findings require evidence")
        if self.severity == "P0" and len(self.spans) < 2:
            raise ValueError("P0 truth findings require two exact spans")
        if self.severity == "P0" and len({_span_identity(span) for span in self.spans}) < 2:
            raise ValueError("P0 truth findings require two distinct spans")
        if self.severity == "P0" and any(span.span_quality != "exact" for span in self.spans):
            raise ValueError("P0 truth findings require exact spans")
        return self


class ClaimGrounding(_Strict):
    claim_id: str
    status: GroundingStatus
    reason: str = ""
    source_kinds: list[SourceKind] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    fact_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_support(self) -> ClaimGrounding:
        strong_sources = {kind for kind in self.source_kinds if kind not in {"none", "vague"}}
        if self.status in {"grounded", "contradicted"} and not (self.fact_ids or self.evidence_ids):
            raise ValueError("grounded/contradicted claims require a fact or evidence reference")
        if self.status == "attributed" and not (self.fact_ids or self.evidence_ids or strong_sources):
            raise ValueError("attributed claims require a fact, evidence, or non-vague source kind")
        return self


class TruthCoverageItem(_Strict):
    check_id: TruthCheckId
    status: TruthCheckStatus
    scope: str = ""
    reason: str = ""


class TruthVerdict(_Strict):
    status: TruthVerdictStatus
    p0: int = Field(default=0, ge=0)
    p1: int = Field(default=0, ge=0)
    p2: int = Field(default=0, ge=0)
    grounded: int = Field(default=0, ge=0)
    unverified: int = Field(default=0, ge=0)
    contradicted: int = Field(default=0, ge=0)
    abstained: int = Field(default=0, ge=0)


class TruthReport(_Strict):
    schema_version: str = "1.0.0"
    report_id: str
    created_at: str
    document: DocumentInfo
    mode: Literal["deterministic", "rewrite"] = "deterministic"
    candidate_sha256: str = ""
    policy: TruthPolicy
    verdict: TruthVerdict
    findings: list[TruthFinding] = Field(default_factory=list)
    claim_grounding: list[ClaimGrounding] = Field(default_factory=list)
    coverage: list[TruthCoverageItem] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TruthReport:
        return cls.model_validate(data)
