"""Issue contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .common import DimensionId, Evidence, Layer, Severity, Span


class Issue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    dimension: DimensionId
    severity: Severity
    layer: Layer
    title: str
    why: str
    fix: str
    needs_human: bool = False
    confidence: float = Field(default=0.7, ge=0, le=1)
    span: Span | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    rule_id: str = ""
    tags: list[str] = Field(default_factory=list)
