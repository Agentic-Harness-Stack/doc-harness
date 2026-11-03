"""Top-level audit report contract (schema v2)."""

from __future__ import annotations

import hashlib
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import (
    Artifact,
    Coverage,
    Dimension,
    DocumentInfo,
    EngineInfo,
    Evidence,
    NeedsHuman,
    Policy,
    RunInfo,
    Span,
    Verdict,
)
from .issue import Issue
from .l3 import L3Proposal
from .version import SCHEMA_VERSION


class AuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = SCHEMA_VERSION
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
    artifacts: list[Artifact] = Field(default_factory=list)
    coverage: Coverage
    policy: Policy
    run: RunInfo

    @model_validator(mode="after")
    def _invariants(self) -> AuditReport:
        for issue in self.issues:
            if issue.severity == "P0" and (issue.span is None or not issue.evidence):
                raise ValueError(f"P0 issue {issue.id} requires span and evidence")
        for item in self.coverage.items:
            if item.status == "not_audited" and self.verdict.status == "pass":
                raise ValueError(f"dimension {item.dimension} is not_audited; verdict cannot be pass")
        return self

    def to_dict(self) -> dict:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AuditReport:
        version = str(data.get("schema_version", "1.0.0"))
        if version.startswith("1."):
            data = upcast_v1(data)
        return cls.model_validate(data)


def _fingerprint(issue: dict[str, Any]) -> str:
    raw = "|".join(str(issue.get(k, "")) for k in ("dimension", "severity", "title", "why", "rule_id"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def upcast_v1(data: dict[str, Any]) -> dict[str, Any]:
    """Best-effort v1 -> v2 upcast.

    v1 has no coverage/policy/run, no block anchors, and no issue lifecycle.
    Legacy P0 findings receive a degraded span and a human evidence marker so
    the v2 invariant can be checked; callers should treat them as incomplete.
    """
    import copy

    out = copy.deepcopy(data)
    out["schema_version"] = SCHEMA_VERSION
    dims = out.get("dimensions", [])
    coverage_items = []
    for d in dims:
        status = "not_applicable" if d.get("status") == "not_applicable" else "partial"
        coverage_items.append(
            {
                "dimension": d.get("id"),
                "status": status,
                "scope": "upcast from v1",
                "truncated": False,
                "reason": "v1 had no coverage contract",
            }
        )
    out.setdefault("coverage", {"items": coverage_items, "truncated": False, "scope": "v1 upcast"})
    engine = out.get("engine", {})
    deterministic = bool(engine.get("deterministic_only", True))
    model = str(engine.get("model", ""))
    out.setdefault(
        "policy",
        {
            "llm_enabled": (not deterministic) or bool(model),
            "privacy": "local_only",
        },
    )
    out.setdefault(
        "run",
        {
            "run_id": out.get("report_id", ""),
            "engine_version": engine.get("version", ""),
            "ruleset_version": engine.get("ruleset_version", ""),
            "model": model,
            "deterministic_class": "D0" if deterministic and not model else "D2",
            "degraded": not deterministic or bool(model),
        },
    )
    for issue in out.get("issues", []):
        issue.setdefault("fingerprint", _fingerprint(issue))
        issue.setdefault("status", "open")
        if issue.get("span"):
            issue["span"]["span_quality"] = "degraded"
            issue["span"].setdefault(
                "quote_hash",
                hashlib.sha256(str(issue["span"].get("text", "")).encode("utf-8")).hexdigest()[:16],
            )
        if issue.get("severity") == "P0" and not issue.get("span"):
            issue["span"] = Span(
                start=0,
                end=0,
                text="",
                section="v1-migration",
                span_quality="degraded",
            ).model_dump(exclude_none=True)
        if issue.get("severity") == "P0" and not issue.get("evidence"):
            issue["evidence"] = [
                Evidence(type="human", ref="v1-upcast", text="legacy v1 report; location not recoverable")
            ]
    return out


def validate_report(report: dict) -> AuditReport:
    return AuditReport.model_validate(report)


def load_report(report: dict) -> AuditReport:
    """Read a v1 or v2 report."""
    return AuditReport.from_dict(report)
