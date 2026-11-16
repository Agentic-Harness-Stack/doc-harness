"""Build the read-only LeadPacket handoff from existing reports."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from doc_harness.contracts import (
    AuditReport,
    DocumentInfo,
    LeadPacket,
    PacketEvidence,
    PacketItem,
    TruthReport,
)

_NEWLINE = re.compile(r"\r?\n")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _item(
    *,
    kind: str,
    source: str,
    severity: str,
    title: str,
    detail: str,
    refs: list[str],
    span: Any = None,
) -> PacketItem:
    raw = "|".join([kind, source, severity, title, detail, *refs])
    return PacketItem(
        item_id="PI-" + _sha(raw)[:16],
        kind=cast(Any, kind),
        source=cast(Any, source),
        severity=cast(Any, severity),
        title=title,
        detail=detail,
        refs=refs,
        span=span,
    )


def _report(value: AuditReport | dict[str, Any] | None) -> AuditReport | None:
    if value is None:
        return None
    return value if isinstance(value, AuditReport) else AuditReport.from_dict(value)


def _truth(value: TruthReport | dict[str, Any] | None) -> TruthReport | None:
    if value is None:
        return None
    return value if isinstance(value, TruthReport) else TruthReport.from_dict(value)


def _verdict(audit: AuditReport | None, truth: TruthReport | None) -> str:
    if audit is None and truth is None:
        return "not_audited"
    if truth is not None and truth.verdict.status == "blocked":
        return "blocked"
    if audit is not None and audit.verdict.status == "fail":
        return "blocked"
    if truth is None:
        return "review"
    if truth.verdict.status == "clean" and audit is not None and audit.verdict.status == "pass":
        return "leadership-ready"
    return "review"


def build_lead_packet(
    source: str | Path,
    *,
    audit_report: AuditReport | dict[str, Any] | None = None,
    truth_report: TruthReport | dict[str, Any] | None = None,
    trust_level: str = "self-asserted",
) -> LeadPacket:
    """Build a handoff packet. It never adds new truth or changes the source."""
    audit = _report(audit_report)
    truth = _truth(truth_report)
    path = Path(source)
    document = (
        truth.document if truth is not None else audit.document if audit is not None else DocumentInfo(path=str(path))
    )

    blockers: list[PacketItem] = []
    unverified: list[PacketItem] = []
    if audit is not None:
        for issue in audit.issues:
            if issue.severity in {"P0", "P1"}:
                blockers.append(
                    _item(
                        kind="blocker",
                        source="audit",
                        severity=issue.severity,
                        title=issue.title,
                        detail=issue.why,
                        refs=[issue.id, issue.rule_id],
                        span=issue.span,
                    )
                )
    if truth is not None:
        for finding in truth.findings:
            if finding.severity in {"P0", "P1"}:
                blockers.append(
                    _item(
                        kind="blocker",
                        source="truth",
                        severity=finding.severity,
                        title=finding.title,
                        detail=finding.why,
                        refs=[finding.finding_id, finding.rule_id],
                        span=finding.spans[0] if finding.spans else None,
                    )
                )
        for claim in truth.claim_grounding:
            if claim.status in {"unverified", "contradicted"}:
                unverified.append(
                    _item(
                        kind="unverified",
                        source="truth",
                        severity="P2",
                        title="claim 未接地或矛盾",
                        detail=claim.reason,
                        refs=[claim.claim_id, *claim.fact_ids],
                    )
                )
        for coverage_item in truth.coverage:
            if coverage_item.status == "not_audited":
                unverified.append(
                    _item(
                        kind="unverified",
                        source="truth",
                        severity="P2",
                        title=f"{coverage_item.check_id} 未审计",
                        detail=coverage_item.reason,
                        refs=[coverage_item.check_id],
                    )
                )

    open_decisions = [f"{item.id}: {item.question}" for item in audit.needs_human] if audit else []
    coverage_labels: list[str] = []
    if audit is not None:
        coverage_labels.extend(f"{item.dimension}:{item.status}" for item in audit.coverage.items)
    if truth is not None:
        coverage_labels.extend(f"{item.check_id}:{item.status}" for item in truth.coverage)
    limitations = list(audit.limitations) if audit else []
    if truth is not None:
        limitations.extend(truth.limitations)
    if truth is None:
        limitations.append("truth report was not supplied; the packet cannot claim leadership-ready.")
    limitations.append("A LeadPacket is a handoff artifact, not a truth verdict or an approval.")

    evidence = PacketEvidence(
        audit_report_id=audit.report_id if audit else "",
        truth_report_id=truth.report_id if truth else "",
        ruleset_version=audit.run.ruleset_version if audit else "",
        coverage=coverage_labels,
        limitations=limitations,
    )
    packet_id = (
        "LP-"
        + _sha(
            json.dumps(
                {
                    "source": document.sha256,
                    "audit": evidence.audit_report_id,
                    "truth": evidence.truth_report_id,
                    "trust": trust_level,
                    "verdict": _verdict(audit, truth),
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )[:16]
    )
    return LeadPacket(
        packet_id=packet_id,
        created_at=datetime.now(UTC).isoformat(),
        document=document,
        trust_level=cast(Any, trust_level),
        verdict=cast(Any, _verdict(audit, truth)),
        blockers=blockers,
        unverified=unverified,
        open_decisions=open_decisions,
        changes=[],
        evidence=evidence,
        limitations=limitations,
    )


def _cell(text: object) -> str:
    return _NEWLINE.sub(" ", str(text)).replace("|", "\\|")


def render_lead_packet_markdown(packet: LeadPacket) -> str:
    data = packet.to_dict()
    lines = [
        f"# Lead packet: {data['verdict'].upper()}",
        "",
        f"- Packet ID: `{data['packet_id']}`",
        f"- Source: `{data['document']['path']}`",
        f"- Trust level: `{data['trust_level']}`",
        f"- Audit report: `{data['evidence'].get('audit_report_id', '') or '—'}`",
        f"- Truth report: `{data['evidence'].get('truth_report_id', '') or '—'}`",
        "",
        "## Blockers",
        "",
        "| Severity | Source | Title | Detail |",
        "|---|---|---|---|",
    ]
    if not data["blockers"]:
        lines.append("| — | — | No P0/P1 blocker in the supplied reports. | — |")
    else:
        for item in data["blockers"]:
            lines.append(
                f"| {_cell(item['severity'])} | {_cell(item['source'])} | "
                f"{_cell(item['title'])} | {_cell(item['detail'])} |"
            )
    lines += ["", "## Unverified", ""]
    if not data["unverified"]:
        lines.append("- None reported by the supplied reports.")
    else:
        lines += [f"- {item['title']}: {item['detail']}" for item in data["unverified"]]
    lines += ["", "## Open decisions", ""]
    lines += [f"- {item}" for item in data["open_decisions"]] or ["- None recorded."]
    lines += ["", "## Evidence", "", f"- Coverage: {', '.join(data['evidence'].get('coverage', [])) or '—'}"]
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in data["limitations"]]
    lines += [
        "",
        "> This packet is a handoff, not proof of truth or an approval.",
        "",
    ]
    return "\n".join(lines)


def write_lead_packet(
    packet: LeadPacket | dict[str, Any],
    out_json: str | Path | None = None,
    out_md: str | Path | None = None,
) -> None:
    parsed = packet if isinstance(packet, LeadPacket) else LeadPacket.from_dict(packet)
    source = Path(parsed.document.path).resolve()
    for output in (out_json, out_md):
        if output is not None and Path(output).resolve() == source:
            raise ValueError("lead packet output must not overwrite the source document")
    if out_json:
        path = Path(out_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(parsed.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_md:
        path = Path(out_md)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_lead_packet_markdown(parsed), encoding="utf-8")
