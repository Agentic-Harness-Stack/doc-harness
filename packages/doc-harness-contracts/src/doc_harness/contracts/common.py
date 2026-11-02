"""Common contract objects."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DimensionId = Literal[
    "fact_fidelity",
    "argument",
    "genre",
    "ai_tells",
    "readability",
    "information_architecture",
]
Severity = Literal["P0", "P1", "P2", "info"]
Layer = Literal["D", "L4", "L3", "L2", "L1", "L0"]
Purpose = Literal["decide", "inform", "comply", "persuade", "record", "expand", "review", "unknown"]
Status = Literal["pass", "warn", "fail", "needs_human"]
DimensionStatus = Literal["pass", "warn", "fail", "not_applicable", "needs_human"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(_Strict):
    """A source anchor.

    v1 uses Unicode code point offsets into the extracted text. Block-aware
    anchors (block_id + intra-block offsets, table cells) are planned for v0.2.
    """

    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: str = ""
    paragraph: int | None = Field(default=None, ge=0)
    section: str = ""


class Evidence(_Strict):
    type: Literal["rule", "source", "fact", "claim", "counterexample", "metric", "human"]
    ref: str = ""
    text: str = ""


class DocumentInfo(_Strict):
    path: str
    genre: str = "unknown"
    audience: list[str] = Field(default_factory=list)
    purpose: Purpose = "unknown"
    title: str = ""
    version: str = ""
    sha256: str = ""
    chars: int = Field(default=0, ge=0)
    language: str = "zh-CN"


class EngineInfo(_Strict):
    name: str = "doc-harness"
    version: str = "0.1.0"
    ruleset_version: str = "tech-deai-v2.1"
    model: str = ""
    mode: str = "standard"
    deterministic_only: bool = True


class Verdict(_Strict):
    status: Status
    summary: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    quadrant: str | None = None
    l3_required: bool = False
    human_signoff_required: bool = False


class Dimension(_Strict):
    id: DimensionId
    name: str
    status: DimensionStatus
    score: float | None = Field(default=None, ge=0, le=100)
    summary: str = ""
    issue_count: int = Field(default=0, ge=0)


class NeedsHuman(_Strict):
    id: str
    question: str
    why: str
    blocking: bool = True
    owner: str | None = None


class Artifact(_Strict):
    type: Literal[
        "markdown_report",
        "json_report",
        "change_log",
        "fidelity_diff",
        "rescan",
        "fact_ledger",
        "style_profile",
    ]
    path: str
    description: str = ""
