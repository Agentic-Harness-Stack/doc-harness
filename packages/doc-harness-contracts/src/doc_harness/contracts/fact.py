"""Slot-complete protected facts.

`FactLedger` records surface cues. A `ProtectedFact` keeps the slots needed for
rewrite verification: value, unit, dimension, time, polarity, modality,
conditions, context, and source. It is a separate artifact so the v1 ledger
contract stays compatible.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import DocumentInfo, Span

FactKind = Literal[
    "number",
    "percentage",
    "range",
    "date",
    "negation",
    "modality",
    "condition",
    "source",
]
Polarity = Literal["positive", "negative", "uncertain"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProtectedFact(_Strict):
    fact_id: str
    kind: FactKind
    text: str
    normalized: str
    span: Span
    section_path: list[str] = Field(default_factory=list)
    context: str = ""
    entity: str = ""
    metric: str = ""
    value: str = ""
    unit: str = ""
    dimension: str = ""
    time: str = ""
    polarity: Polarity = "positive"
    modality: str = ""
    conditions: list[str] = Field(default_factory=list)
    source: str = ""
    protected: bool = True


class FactGraph(_Strict):
    schema_version: str = "1.0.0"
    graph_id: str
    document: DocumentInfo
    facts: list[ProtectedFact] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FactGraph:
        return cls.model_validate(data)
