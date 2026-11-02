"""Data models for the Document Audit Engine v0.1.

The JSON schema in `schema/audit_report.schema.json` is the source of truth;
these dataclasses are a convenient Python representation. `validate_report`
checks a report dict against the schema.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class DocumentInfo:
    path: str
    genre: str
    audience: list[str] = field(default_factory=list)
    purpose: str = "unknown"
    title: str = ""
    version: str = ""
    sha256: str = ""
    chars: int = 0
    language: str = "zh-CN"


@dataclass
class EngineInfo:
    name: str = "doc-audit-engine"
    version: str = "0.1.0"
    ruleset_version: str = "tech-deai-v2.1"
    model: str = ""
    mode: str = "standard"
    deterministic_only: bool = True


@dataclass
class Verdict:
    status: str
    summary: str
    confidence: float | None = None
    quadrant: str | None = None
    l3_required: bool = False
    human_signoff_required: bool = False


@dataclass
class Dimension:
    id: str
    name: str
    status: str
    score: float | None = None
    summary: str = ""
    issue_count: int = 0


@dataclass
class Span:
    start: int
    end: int
    text: str = ""
    paragraph: int | None = None
    section: str = ""


@dataclass
class Evidence:
    type: str
    ref: str = ""
    text: str = ""


@dataclass
class Issue:
    id: str
    dimension: str
    severity: str
    layer: str
    title: str
    why: str
    fix: str
    needs_human: bool = False
    confidence: float = 0.7
    span: Span | None = None
    evidence: list[Evidence] = field(default_factory=list)
    rule_id: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class L3Proposal:
    id: str
    issue_id: str
    section: str
    action: str
    reason: str
    steelman: str
    proposal: str
    counterargument: str = ""
    facts_to_preserve: list[str] = field(default_factory=list)
    needs_signoff: bool = True
    signoff_by: str | None = None


@dataclass
class NeedsHuman:
    id: str
    question: str
    why: str
    blocking: bool = True
    owner: str | None = None


@dataclass
class Artifact:
    type: str
    path: str
    description: str = ""


@dataclass
class AuditReport:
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
    artifacts: list[Artifact] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for issue in data["issues"]:
            span = issue.get("span")
            if span is None:
                issue.pop("span", None)
            else:
                for key in ("paragraph",):
                    if span.get(key) is None:
                        span.pop(key, None)
        return data


def validate_report(report: dict[str, Any], schema_path: str | None = None) -> None:
    """Validate a report dict against the JSON schema. Raises jsonschema.ValidationError."""
    import json
    from pathlib import Path

    import jsonschema

    if schema_path is None:
        schema_path = str(Path(__file__).resolve().parents[2] / "schema" / "audit_report.schema.json")
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    jsonschema.validate(report, schema)
