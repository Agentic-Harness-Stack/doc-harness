"""Claim and evidence graph contracts.

A claim is an atomic assertion extracted from a block. Evidence links point to
facts, sources, or quotes. The graph is intentionally read-only: it records what
the document says, not whether it is true.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import DocumentInfo, Span

ClaimType = Literal[
    "metric",
    "causal",
    "comparison",
    "requirement",
    "roadmap",
    "risk",
    "status",
    "recommendation",
    "decision",
    "fact",
]
Polarity = Literal["positive", "negative", "uncertain"]
EvidenceKind = Literal["fact", "source", "quote", "metric", "human"]
EvidenceRelation = Literal["supports", "contradicts", "mentions", "missing"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceLink(_Strict):
    evidence_id: str
    claim_id: str
    kind: EvidenceKind
    relation: EvidenceRelation = "mentions"
    ref: str = ""
    fact_id: str = ""
    span: Span | None = None
    quote_hash: str = ""
    confidence: float = Field(default=0.5, ge=0, le=1)


class Claim(_Strict):
    claim_id: str
    type: ClaimType
    text: str
    normalized: str
    span: Span
    section_path: list[str] = Field(default_factory=list)
    fact_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0, le=1)
    polarity: Polarity = "uncertain"
    modality: str = ""
    conditions: list[str] = Field(default_factory=list)


class ClaimGraph(_Strict):
    schema_version: str = "1.0.0"
    graph_id: str
    document: DocumentInfo
    claims: list[Claim] = Field(default_factory=list)
    links: list[EvidenceLink] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ClaimGraph:
        return cls.model_validate(data)
