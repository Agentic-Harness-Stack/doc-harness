"""Common contract objects."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
DimensionStatus = Literal["pass", "warn", "fail", "partial", "not_applicable", "needs_human"]
CoverageStatus = Literal["audited", "partial", "not_audited", "skipped", "not_applicable"]
DeterminismClass = Literal["D0", "D1", "D2"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(_Strict):
    """A source anchor.

    `start`/`end` are code-point offsets into the extracted text. v2 adds block
    anchors; when block_id is empty, span_quality is "degraded".
    """

    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: str = ""
    paragraph: int | None = Field(default=None, ge=0)
    section: str = ""
    block_id: str = ""
    block_offset_start: int | None = Field(default=None, ge=0)
    block_offset_end: int | None = Field(default=None, ge=0)
    quote_hash: str = ""
    section_path: list[str] = Field(default_factory=list)
    table_cell: str | None = None
    span_quality: Literal["exact", "degraded"] = "degraded"

    @model_validator(mode="after")
    def _check(self) -> Span:
        if self.end < self.start:
            raise ValueError("span end must be >= start")
        if self.span_quality == "exact" and not self.block_id:
            raise ValueError("exact span requires a block_id")
        return self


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


class CoverageItem(_Strict):
    dimension: DimensionId
    status: CoverageStatus
    scope: str = ""
    truncated: bool = False
    reason: str = ""


class Coverage(_Strict):
    items: list[CoverageItem] = Field(default_factory=list)
    truncated: bool = False
    scope: str = ""


DEFAULT_FAIL_ON: list[Severity] = ["P0", "P1"]
DEFAULT_REQUIRE_EVIDENCE: list[Severity] = ["P0"]


class Policy(_Strict):
    version: str = "1.0"
    fail_on: list[Severity] = Field(default_factory=lambda: list(DEFAULT_FAIL_ON))
    require_evidence_for: list[Severity] = Field(default_factory=lambda: list(DEFAULT_REQUIRE_EVIDENCE))
    waiver_file: str = ""
    llm_enabled: bool = False
    privacy: Literal["local_only", "redacted", "upstream_allowed"] = "local_only"


class RunInfo(_Strict):
    run_id: str = ""
    engine_version: str = ""
    ruleset_version: str = ""
    profile_version: str = ""
    model: str = ""
    prompt_hash: str = ""
    seed: int | None = None
    input_sha256: str = ""
    budget_seconds: float | None = Field(default=None, ge=0)
    degraded: bool = False
    deterministic_class: DeterminismClass = "D0"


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
