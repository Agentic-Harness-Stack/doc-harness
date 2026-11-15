"""Build and render read-only truth reports.

This module is the contract-and-CLI skeleton. Grounding checks are added in the
follow-up implementation PR; until then every check is reported as
``not_audited`` rather than silently passing.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from doc_harness.contracts import (
    ClaimGrounding,
    TruthCoverageItem,
    TruthPolicy,
    TruthReport,
    TruthVerdict,
    TruthVerdictStatus,
)

from ..claims import build_claim_graph
from ..facts import build_fact_graph
from ..ingest import extract

_COVERAGE = [
    TruthCoverageItem(check_id="T1", status="not_audited", reason="numeric consistency check is not implemented yet"),
    TruthCoverageItem(check_id="T2", status="not_audited", reason="unit/range/percentage check is not implemented yet"),
    TruthCoverageItem(check_id="T3", status="not_audited", reason="date validity check is not implemented yet"),
    TruthCoverageItem(check_id="T4", status="not_audited", reason="claim grounding is not implemented yet"),
    TruthCoverageItem(check_id="T5", status="not_audited", reason="cross-claim contradiction is not implemented yet"),
    TruthCoverageItem(check_id="T6", status="not_audited", reason="absolute-claim analysis is not implemented yet"),
    TruthCoverageItem(check_id="T7", status="not_audited", reason="roadmap-vs-status conflict is not implemented yet"),
    TruthCoverageItem(check_id="T8", status="not_audited", reason="rewrite preservation is not implemented yet"),
]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _verdict(coverage: list[TruthCoverageItem]) -> TruthVerdict:
    status: TruthVerdictStatus = "not_audited" if all(item.status == "not_audited" for item in coverage) else "clean"
    return TruthVerdict(status=status)


def build_truth_report(
    path: str | Path,
    *,
    policy: TruthPolicy | None = None,
) -> TruthReport:
    """Build a read-only truth report with explicit not-audited coverage."""
    path = Path(path)
    policy = policy or TruthPolicy()
    text, blocks = extract(path)
    facts = build_fact_graph(path, text=text, blocks=blocks)
    claims = build_claim_graph(path, text=text, blocks=blocks, fact_graph=facts)
    coverage = [item.model_copy() for item in _COVERAGE]
    grounding = [
        ClaimGrounding(
            claim_id=claim.claim_id,
            status="not_checked",
            reason="grounding checks are not implemented in this slice; local fact mentions are not evidence of truth.",
            fact_ids=list(claim.fact_ids),
            evidence_ids=list(claim.evidence_ids),
        )
        for claim in claims.claims
    ]
    report_id = (
        "TR-"
        + _sha(
            "|".join(
                [
                    facts.document.sha256,
                    *(f"{item.check_id}:{item.status}" for item in coverage),
                ]
            )
        )[:16]
    )
    return TruthReport(
        report_id=report_id,
        created_at=datetime.now(UTC).isoformat(),
        document=facts.document,
        policy=policy,
        verdict=_verdict(coverage),
        findings=[],
        claim_grounding=grounding,
        coverage=coverage,
        limitations=[
            "This is a read-only contract/CLI skeleton; no truth or grounding check is implemented yet.",
            "A clean report would not mean the document is true; absence of findings is not evidence of truth.",
            "No LLM, network, source retrieval, or source write is used.",
        ],
    )


def render_truth_markdown(report: TruthReport) -> str:
    data = report.to_dict()
    document = data["document"]
    verdict = data["verdict"]
    lines = [
        f"# Truth report: {verdict['status'].upper()}",
        "",
        f"- Report ID: `{data['report_id']}`",
        f"- Document: `{document['path']}`",
        f"- Findings: P0={verdict['p0']} · P1={verdict['p1']} · P2={verdict['p2']}",
        "",
        "## Coverage",
        "",
        "| Check | Status | Reason |",
        "|---|---|---|",
    ]
    for item in data["coverage"]:
        reason = str(item.get("reason") or item.get("scope") or "").replace("|", "\\|")
        lines.append(f"| {item['check_id']} | {item['status']} | {reason} |")
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in data["limitations"]]
    lines += [
        "",
        "> This is a grounding and internal-consistency report, not external fact verification.",
        "",
    ]
    return "\n".join(lines)


def write_truth(
    report: TruthReport | dict[str, Any],
    out_json: str | Path | None = None,
    out_md: str | Path | None = None,
) -> None:
    data = report.to_dict() if isinstance(report, TruthReport) else report
    if out_json:
        path = Path(out_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_md:
        path = Path(out_md)
        path.parent.mkdir(parents=True, exist_ok=True)
        rendered = render_truth_markdown(report if isinstance(report, TruthReport) else TruthReport.from_dict(report))
        path.write_text(rendered, encoding="utf-8")
