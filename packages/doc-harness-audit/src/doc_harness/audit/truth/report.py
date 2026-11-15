"""Build and render read-only truth reports.

This module is the contract-and-CLI skeleton. Grounding checks are added in the
follow-up implementation PR; until then every check is reported as
``not_audited`` rather than silently passing.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from doc_harness.contracts import (
    ClaimGraph,
    ClaimGrounding,
    FactGraph,
    TruthCoverageItem,
    TruthFinding,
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


def _verdict(
    coverage: list[TruthCoverageItem] | list[TruthFinding],
    findings: list[TruthFinding] | list[TruthCoverageItem] | None = None,
    grounding: list[ClaimGrounding] | None = None,
) -> TruthVerdict:
    """Compute the verdict and counters from coverage, findings, and grounding.

    Both ``(coverage, findings)`` and ``(findings, coverage)`` call orders are
    accepted so the helper stays usable from the follow-up check implementation.
    """
    if (coverage and isinstance(coverage[0], TruthFinding)) or (
        findings and isinstance(findings[0], TruthCoverageItem)
    ):
        coverage, findings = findings or [], coverage
    coverage_items = cast(list[TruthCoverageItem], coverage)
    finding_items = cast(list[TruthFinding], findings or [])
    grounding_items = grounding or []
    p0 = sum(1 for finding in finding_items if finding.severity == "P0")
    p1 = sum(1 for finding in finding_items if finding.severity == "P1")
    p2 = sum(1 for finding in finding_items if finding.severity == "P2")
    audited = any(item.status in {"audited", "partial"} for item in coverage_items)
    incomplete = any(item.status in {"not_audited", "skipped", "abstained"} for item in coverage_items)

    status: TruthVerdictStatus
    if p0:
        status = "blocked"
    elif not audited:
        status = "not_audited"
    elif incomplete or p1 or p2 or finding_items:
        status = "review"
    else:
        status = "clean"

    return TruthVerdict(
        status=status,
        p0=p0,
        p1=p1,
        p2=p2,
        grounded=sum(1 for item in grounding_items if item.status == "grounded"),
        unverified=sum(1 for item in grounding_items if item.status in {"attributed", "unverified", "not_checked"}),
        contradicted=sum(1 for item in grounding_items if item.status == "contradicted"),
        abstained=sum(1 for item in coverage_items if item.status == "abstained"),
    )


def _report_id(
    document_sha256: str,
    policy: TruthPolicy,
    findings: list[TruthFinding],
    coverage: list[TruthCoverageItem],
    grounding: list[ClaimGrounding],
) -> str:
    payload = {
        "document_sha256": document_sha256,
        "policy": policy.model_dump(mode="json"),
        "findings": [
            {
                "severity": finding.severity,
                "rule_id": finding.rule_id,
                "spans": [
                    {
                        "block_id": span.block_id,
                        "start": span.start,
                        "end": span.end,
                        "quote_hash": span.quote_hash,
                    }
                    for span in finding.spans
                ],
            }
            for finding in findings
        ],
        "coverage": [{"check_id": item.check_id, "status": item.status} for item in coverage],
        "grounding": [{"claim_id": item.claim_id, "status": item.status} for item in grounding],
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "TR-" + _sha(serialized)[:16]


def build_truth_report(
    path: str | Path,
    *,
    policy: TruthPolicy | None = None,
    fact_graph: FactGraph | None = None,
    claim_graph: ClaimGraph | None = None,
) -> TruthReport:
    """Build a read-only truth report with explicit not-audited coverage.

    ``fact_graph`` and ``claim_graph`` may be supplied by callers that already
    extracted them, which avoids a second extraction pass.
    """
    path = Path(path)
    policy = policy or TruthPolicy()
    if fact_graph is None or claim_graph is None:
        text, blocks = extract(path)
        if fact_graph is None:
            fact_graph = build_fact_graph(path, text=text, blocks=blocks)
        if claim_graph is None:
            claim_graph = build_claim_graph(path, text=text, blocks=blocks, fact_graph=fact_graph)
    facts = fact_graph
    claims = claim_graph
    coverage = [item.model_copy() for item in _COVERAGE]
    findings: list[TruthFinding] = []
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
    report_id = _report_id(facts.document.sha256, policy, findings, coverage, grounding)
    return TruthReport(
        report_id=report_id,
        created_at=datetime.now(UTC).isoformat(),
        document=facts.document,
        policy=policy,
        verdict=_verdict(coverage, findings, grounding),
        findings=findings,
        claim_grounding=grounding,
        coverage=coverage,
        limitations=[
            "This is a read-only contract/CLI skeleton; no truth or grounding check is implemented yet.",
            "A clean report would not mean the document is true; absence of findings is not evidence of truth.",
            "No LLM, network, source retrieval, or source write is used.",
        ],
    )


_NEWLINE = re.compile(r"\r?\n")


def _cell(text: object) -> str:
    return _NEWLINE.sub(" ", str(text)).replace("|", "\\|")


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
        reason = item.get("reason") or item.get("scope") or ""
        lines.append(f"| {_cell(item['check_id'])} | {_cell(item['status'])} | {_cell(reason)} |")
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
    parsed = report if isinstance(report, TruthReport) else TruthReport.from_dict(report)
    data = parsed.to_dict()
    if out_json:
        path = Path(out_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_md:
        path = Path(out_md)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_truth_markdown(parsed), encoding="utf-8")
