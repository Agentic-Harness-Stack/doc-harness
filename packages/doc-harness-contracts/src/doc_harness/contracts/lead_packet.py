"""Read-only handoff contract for a technical document review."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import DocumentInfo, Span

PacketTrustLevel = Literal["self-asserted", "local-signoff", "human-approved"]
PacketVerdict = Literal["leadership-ready", "review", "blocked", "not_audited"]
PacketItemKind = Literal["blocker", "unverified", "change"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PacketItem(_Strict):
    item_id: str
    kind: PacketItemKind
    source: Literal["audit", "truth", "rewrite", "signoff"]
    severity: Literal["P0", "P1", "P2", "info"]
    title: str
    detail: str
    refs: list[str] = Field(default_factory=list)
    span: Span | None = None


class PacketEvidence(_Strict):
    audit_report_id: str = ""
    truth_report_id: str = ""
    rewrite_report_id: str = ""
    ruleset_version: str = ""
    coverage: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class LeadPacket(_Strict):
    schema_version: str = "1.0.0"
    packet_id: str
    created_at: str
    document: DocumentInfo
    trust_level: PacketTrustLevel = "self-asserted"
    verdict: PacketVerdict
    blockers: list[PacketItem] = Field(default_factory=list)
    unverified: list[PacketItem] = Field(default_factory=list)
    open_decisions: list[str] = Field(default_factory=list)
    changes: list[PacketItem] = Field(default_factory=list)
    evidence: PacketEvidence
    limitations: list[str] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LeadPacket:
        return cls.model_validate(data)
