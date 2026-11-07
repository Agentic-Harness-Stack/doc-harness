"""Fact ledger contracts (ledger-lite).

A ledger records what the document says. It does not judge whether the facts
are true. Fact IDs are stable for the same extracted fact in the same document.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import DocumentInfo, Span

FactType = Literal[
    "number",
    "date",
    "unit",
    "percentage",
    "range",
    "negation",
    "modality",
    "condition",
    "source",
]
SourceKind = Literal["none", "inline", "document", "url", "citation", "attribution", "vague"]


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: SourceKind = "none"
    locator: str = ""
    note: str = ""


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact_id: str
    type: FactType
    text: str
    normalized: str
    span: Span
    source: Source = Field(default_factory=Source)
    protected: bool = True
    note: str = ""
    context: str = ""


class FactLedger(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.1.0"
    ledger_id: str
    created_at: str
    document: DocumentInfo
    facts: list[Fact] = Field(default_factory=list)
    counts: dict[str, int] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)

    def to_dict(self) -> dict:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FactLedger:
        return cls.model_validate(data)
