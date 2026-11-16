"""Build and render read-only truth reports."""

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
from ..rewrite import rewrite_document
from .checks import (
    date_sanity,
    invalid_dates,
    numeric_inconsistencies,
    percentage_sanity,
    range_sanity,
    rewrite_preservation,
)

_COVERAGE = [
    TruthCoverageItem(
        check_id="T1",
        status="partial",
        scope="numbers/percentages with an extracted metric/entity/unit/dimension and matching scope",
        reason="entity-only facts, coreference, and cross-section normalization are not resolved",
    ),
    TruthCoverageItem(
        check_id="T2",
        status="partial",
        scope="reversed ranges and share/coverage percentages outside 0–100%",
        reason="unit conflicts stay in the ledger rules; growth rates are excluded",
    ),
    TruthCoverageItem(
        check_id="T3",
        status="partial",
        scope="invalid canonical dates",
        reason="chronological ordering and relative-time normalization are not checked",
    ),
    TruthCoverageItem(check_id="T4", status="not_audited", reason="claim grounding is not implemented in this slice"),
    TruthCoverageItem(check_id="T5", status="not_audited", reason="cross-claim contradiction is not implemented"),
    TruthCoverageItem(check_id="T6", status="not_audited", reason="absolute-claim analysis is not implemented"),
    TruthCoverageItem(check_id="T7", status="not_audited", reason="roadmap-vs-status conflict is not implemented"),
]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _verdict(
    coverage: list[TruthCoverageItem],
    findings: list[TruthFinding],
    grounding: list[ClaimGrounding] | None = None,
) -> TruthVerdict:
    """Compute the verdict and counters from coverage, findings, and grounding.

    ``clean`` is only possible when every check is ``audited`` and there are no
    findings. Any ``partial``/``not_audited``/``skipped``/``abstained`` coverage
    keeps the report in ``review``; it never becomes a pass. The ``clean``
    branch stays in place for future completeness even though T4–T8 currently
    make it unreachable.
    """
    grounding_items = grounding or []
    p0 = sum(1 for finding in findings if finding.severity == "P0")
    p1 = sum(1 for finding in findings if finding.severity == "P1")
    p2 = sum(1 for finding in findings if finding.severity == "P2")
    audited = any(item.status in {"audited", "partial"} for item in coverage)
    incomplete = any(item.status != "audited" for item in coverage)

    status: TruthVerdictStatus
    if p0:
        status = "blocked"
    elif not audited:
        status = "not_audited"
    elif incomplete or p1 or p2 or findings:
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
        abstained=sum(1 for item in coverage if item.status == "abstained"),
    )


def _report_id(
    document_sha256: str,
    policy: TruthPolicy,
    findings: list[TruthFinding],
    coverage: list[TruthCoverageItem],
    grounding: list[ClaimGrounding],
    *,
    mode: str = "deterministic",
    candidate_sha256: str = "",
) -> str:
    payload = {
        "document_sha256": document_sha256,
        "mode": mode,
        "candidate_sha256": candidate_sha256,
        "policy": policy.model_dump(mode="json"),
        "findings": [finding.model_dump(mode="json") for finding in findings],
        "coverage": [item.model_dump(mode="json") for item in coverage],
        "grounding": [item.model_dump(mode="json") for item in grounding],
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "TR-" + _sha(serialized)[:16]


def _downgrade_single_span_p1(findings: list[TruthFinding], policy: TruthPolicy) -> list[TruthFinding]:
    if not policy.require_two_spans_for_p1:
        return findings
    adjusted: list[TruthFinding] = []
    for finding in findings:
        if finding.severity == "P1" and len(finding.spans) < 2 and finding.scope != "document":
            adjusted.append(finding.model_copy(update={"severity": "P2"}))
        else:
            adjusted.append(finding)
    return adjusted


def build_truth_report(
    path: str | Path,
    *,
    candidate: str | Path | None = None,
    policy: TruthPolicy | None = None,
    fact_graph: FactGraph | None = None,
    claim_graph: ClaimGraph | None = None,
    text: str | None = None,
    blocks: list[dict] | None = None,
) -> TruthReport:
    """Build a deterministic truth/grounding report.

    The report is read-only. It never writes the source, calls an LLM, or uses the
    network. A clean report means every check was audited and no deterministic
    inconsistency was found; it does not mean the document is true.

    ``text`` and ``blocks`` may be supplied together to skip re-reading and
    re-parsing the source. Supplied graphs are validated against the supplied (or
    freshly extracted) current text; stale graphs and empty sha256 are rejected.
    """
    path = Path(path)
    policy = policy or TruthPolicy()
    supplied_source = text is not None or fact_graph is not None or claim_graph is not None
    if (text is None) != (blocks is None):
        raise ValueError("supplied text and blocks must be provided together")
    if text is None:
        text, blocks = extract(path)
    current_sha = _sha(text)
    for graph in (fact_graph, claim_graph):
        if graph is None:
            continue
        if Path(graph.document.path).resolve() != path.resolve():
            raise ValueError("supplied graph document path does not match the report path")
        if not graph.document.sha256:
            raise ValueError("supplied graph is missing a document sha256")
        if graph.document.sha256 != current_sha:
            raise ValueError("supplied graph does not match the current document sha256")
    if fact_graph is None:
        fact_graph = build_fact_graph(path, text=text, blocks=blocks)
    if claim_graph is None:
        claim_graph = build_claim_graph(path, text=text, blocks=blocks, fact_graph=fact_graph)
    facts = fact_graph
    claims = claim_graph

    findings: list[TruthFinding] = []
    findings.extend(numeric_inconsistencies(facts.facts, require_two_spans_for_p1=policy.require_two_spans_for_p1))
    findings.extend(range_sanity(facts.facts))
    findings.extend(percentage_sanity(facts.facts))
    findings.extend(date_sanity(facts.facts))
    known_invalid_dates = [
        fact.text for fact in facts.facts if fact.kind == "date" and fact.value.startswith("invalid:")
    ]
    findings.extend(invalid_dates(text, blocks, known=known_invalid_dates))

    coverage = [item.model_copy() for item in _COVERAGE]
    mode = "deterministic"
    candidate_sha256 = ""
    if candidate is not None:
        candidate_bytes = Path(candidate).read_bytes()
        candidate_sha256 = hashlib.sha256(candidate_bytes).hexdigest()
        result = rewrite_document(path, candidate)
        if supplied_source:
            source_text, source_blocks = extract(path)
            t8_facts = build_fact_graph(path, text=source_text, blocks=source_blocks)
            t8_claims = build_claim_graph(path, text=source_text, blocks=source_blocks, fact_graph=t8_facts)
        else:
            t8_facts, t8_claims = facts, claims
        findings.extend(rewrite_preservation(result, t8_facts, t8_claims.claims))
        coverage.append(
            TruthCoverageItem(
                check_id="T8",
                status="partial",
                scope="source-side protected fact/claim drift, blocked verification, new claims, and over-editing",
                reason=(
                    "candidate-only added facts and partial claim-evidence loss are not surfaced; "
                    "T8 re-extracts the source with the default extractor so drift anchors match "
                    "rewrite_document, while custom ingestion may yield different anchors; "
                    "negation P0 is not implemented"
                ),
            )
        )
        mode = "rewrite"
    else:
        coverage.append(
            TruthCoverageItem(
                check_id="T8",
                status="skipped",
                reason="no candidate supplied; pass --candidate to check rewrite preservation",
            )
        )

    findings = _downgrade_single_span_p1(findings, policy)
    findings.sort(key=lambda item: (item.spans[0].start, item.check_id, item.finding_id))
    coverage.sort(key=lambda item: item.check_id)

    grounding = [
        ClaimGrounding(
            claim_id=claim.claim_id,
            status="not_checked",
            reason="T4/T5 grounding checks are not implemented in this slice; local fact mentions are not evidence of truth.",
            fact_ids=list(claim.fact_ids),
            evidence_ids=list(claim.evidence_ids),
        )
        for claim in claims.claims
    ]
    report_id = _report_id(
        facts.document.sha256,
        policy,
        findings,
        coverage,
        grounding,
        mode=mode,
        candidate_sha256=candidate_sha256,
    )
    limitations = [
        "Truth is limited to deterministic grounding and internal consistency; external fact verification is not performed.",
        "T1 groups only facts with an extracted metric/entity/unit/dimension and equal scope; entity-only facts and coreference are skipped.",
        "T2 covers reversed ranges and share percentages; unit conflicts remain ledger rules and growth rates are excluded.",
        "T3 covers invalid canonical dates; chronological ordering and relative-time normalization are not checked.",
        "T4–T7 grounding, cross-claim contradiction, absolute claims, and roadmap-vs-status checks are not implemented in this slice.",
        "A clean report does not mean the document is true; absence of findings is not evidence of truth.",
        "No LLM, network, source retrieval, or source write is used.",
        (
            "table content is not extracted: table rows and cells are outside the fact and claim graphs, "
            "so a table-only document cannot be read as audited"
        ),
    ]
    if candidate is not None:
        limitations.append(
            "T8 surfaces source-side fact/claim drift, blocked verification, new claims, and over-editing; "
            "candidate-only added facts and partial claim-evidence loss are not surfaced until the candidate "
            "block map and claim matching are exposed. Negation-flip P0 with two spans is not implemented yet."
        )
        limitations.append(
            "T8 re-extracts the source with the default extractor so fact/claim drift anchors match "
            "rewrite_document; T1–T3 use caller-supplied text/graphs, so custom ingestion may produce "
            "different T8 anchors."
        )

    return TruthReport(
        report_id=report_id,
        created_at=datetime.now(UTC).isoformat(),
        document=facts.document,
        mode=cast(Any, mode),
        candidate_sha256=candidate_sha256,
        policy=policy,
        verdict=_verdict(coverage, findings, grounding),
        findings=findings,
        claim_grounding=grounding,
        coverage=coverage,
        limitations=limitations,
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
        f"- Mode: `{data['mode']}`",
        f"- Findings: P0={verdict['p0']} · P1={verdict['p1']} · P2={verdict['p2']}",
        "",
        "## Findings",
        "",
        "| Severity | Check | Rule | Where | Why |",
        "|---|---|---|---|---|",
    ]
    if not data["findings"]:
        lines.append("| — | — | — | — | No deterministic truth finding in the audited scope. |")
    else:
        for finding in data["findings"]:
            where = " / ".join(str(item.get("text") or f"{item['start']}-{item['end']}") for item in finding["spans"])
            lines.append(
                f"| {_cell(finding['severity'])} | {_cell(finding['check_id'])} | "
                f"`{_cell(finding['rule_id'])}` | {_cell(where)[:80]} | {_cell(finding['why'])} |"
            )
    lines += ["", "## Coverage", "", "| Check | Status | Scope / reason |", "|---|---|---|"]
    for item in data["coverage"]:
        detail = item.get("scope") or item.get("reason") or ""
        lines.append(f"| {_cell(item['check_id'])} | {_cell(item['status'])} | {_cell(detail)} |")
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
    source = Path(parsed.document.path).resolve()
    for output in (out_json, out_md):
        if output is not None and Path(output).resolve() == source:
            raise ValueError("truth output must not overwrite the source document")
    data = parsed.to_dict()
    if out_json:
        path = Path(out_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_md:
        path = Path(out_md)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_truth_markdown(parsed), encoding="utf-8")
