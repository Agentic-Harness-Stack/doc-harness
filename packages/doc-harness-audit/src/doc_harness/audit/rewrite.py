"""Read-only rewrite planning, in-memory execution, and fact-safety verification.

The deterministic core does not generate prose. An external agent or author
supplies a candidate rewrite; this module turns the source/candidate delta into
a plan, applies it in memory, and verifies protected facts and claim evidence.
"""

from __future__ import annotations

import difflib
import hashlib
import re
import tempfile
from pathlib import Path
from typing import Any, Literal, cast

from doc_harness.contracts import (
    ClaimDrift,
    FactDrift,
    RewriteDraft,
    RewriteLevel,
    RewritePlan,
    RewriteResult,
    RewriteUnit,
    RewriteVerification,
)

from .claims import build_claim_graph
from .engine import audit
from .facts import build_fact_graph, equivalent
from .ingest import extract
from .ingest.blocks import normalize_whitespace

_LEVEL_RE = re.compile(r"[，。；：、,.!?;:]")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _blocks_for_text(text: str) -> tuple[str, list[dict]]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "draft.md"
        path.write_text(text, encoding="utf-8")
        return extract(path)


def _level(original: str, replacement: str) -> RewriteLevel:
    left = _LEVEL_RE.sub("", normalize_whitespace(original))
    right = _LEVEL_RE.sub("", normalize_whitespace(replacement))
    if left == right:
        return "L1"
    if "\n" in replacement or replacement.lstrip().startswith("#"):
        return "L2"
    return "L3"


def _unit_id(level: str, start: int, end: int, original: str, replacement: str) -> str:
    raw = f"{level}|{start}|{end}|{original}|{replacement}"
    return "RU-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def build_rewrite_plan(
    path: str | Path,
    candidate_text: str,
    *,
    text: str | None = None,
    blocks: list[dict] | None = None,
    fact_graph=None,
    claim_graph=None,
    audit_report: dict[str, Any] | None = None,
) -> RewritePlan:
    path = Path(path)
    if text is None or blocks is None:
        text, blocks = extract(path)
    fact_graph = fact_graph or build_fact_graph(path, text=text, blocks=blocks)
    claim_graph = claim_graph or build_claim_graph(path, text=text, blocks=blocks, fact_graph=fact_graph)
    audit_report = audit_report or audit(path)

    units: list[RewriteUnit] = []
    matcher = difflib.SequenceMatcher(None, text, candidate_text, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        original = text[i1:i2]
        replacement = candidate_text[j1:j2]
        level = _level(original, replacement)
        fact_ids = [fact.fact_id for fact in fact_graph.facts if fact.span.end > i1 and fact.span.start < i2]
        claim_ids = [claim.claim_id for claim in claim_graph.claims if claim.span.end > i1 and claim.span.start < i2]
        units.append(
            RewriteUnit(
                unit_id=_unit_id(level, i1, i2, original, replacement),
                level=level,
                start=i1,
                end=i2,
                original=original,
                replacement=replacement,
                reason=f"{tag} unit",
                fact_ids=fact_ids,
                claim_ids=claim_ids,
            )
        )

    plan_id = (
        "RP-"
        + hashlib.sha256(
            "|".join([_sha(text), _sha(candidate_text), *(unit.unit_id for unit in units)]).encode("utf-8")
        ).hexdigest()[:16]
    )
    issues = cast(list[dict[str, Any]], audit_report.get("issues", []))
    return RewritePlan(
        plan_id=plan_id,
        document=fact_graph.document,
        units=units,
        protected_fact_ids=[fact.fact_id for fact in fact_graph.facts],
        claim_ids=[claim.claim_id for claim in claim_graph.claims],
        issue_ids=sorted({str(issue.get("rule_id", "")) for issue in issues if issue.get("rule_id")}),
        limitations=[
            "the plan is derived from a supplied candidate rewrite, not generated prose",
            "L1/L2/L3 is a coarse safety label; human review still governs L2/L3",
            "units are applied in memory; this module never writes the source",
        ],
    )


def execute_plan(source_text: str, plan: RewritePlan) -> RewriteDraft:
    applied: list[str] = []
    rejected: list[str] = []
    accepted: list[RewriteUnit] = []
    last_end = -1
    for unit in sorted(plan.units, key=lambda item: (item.start, item.end)):
        if (
            unit.start < 0
            or unit.end > len(source_text)
            or unit.start > unit.end
            or source_text[unit.start : unit.end] != unit.original
        ):
            rejected.append(unit.unit_id)
            continue
        if unit.start < last_end:
            rejected.append(unit.unit_id)
            continue
        accepted.append(unit)
        last_end = unit.end

    draft = source_text
    for unit in sorted(accepted, key=lambda item: item.start, reverse=True):
        draft = draft[: unit.start] + unit.replacement + draft[unit.end :]
        applied.append(unit.unit_id)
    return RewriteDraft(
        draft_id="RD-" + hashlib.sha256(f"{plan.plan_id}|{draft}".encode()).hexdigest()[:16],
        plan_id=plan.plan_id,
        source_sha256=_sha(source_text),
        draft_sha256=_sha(draft),
        text=draft,
        applied_unit_ids=applied,
        rejected_units=rejected,
    )


def _fact_key(fact) -> tuple[Any, ...]:
    return (
        fact.kind,
        fact.entity,
        fact.metric,
        fact.unit,
        fact.dimension,
        fact.value,
        fact.time,
        fact.polarity,
        fact.modality,
        tuple(fact.conditions),
        fact.source,
    )


def _closest_draft_fact(source_fact, draft_facts):
    for fact in draft_facts:
        if fact.kind == source_fact.kind and fact.metric == source_fact.metric and fact.entity == source_fact.entity:
            return fact
    return None


def verify_rewrite(source_path: str | Path, draft_text: str, plan: RewritePlan) -> RewriteVerification:
    source_path = Path(source_path)
    source_text, source_blocks = extract(source_path)
    source_facts = build_fact_graph(source_path, text=source_text, blocks=source_blocks)
    source_claims = build_claim_graph(source_path, text=source_text, blocks=source_blocks, fact_graph=source_facts)

    draft_extracted, draft_blocks = _blocks_for_text(draft_text)
    draft_path = Path("draft.md")
    draft_facts = build_fact_graph(draft_path, text=draft_extracted, blocks=draft_blocks)
    draft_claims = build_claim_graph(draft_path, text=draft_extracted, blocks=draft_blocks, fact_graph=draft_facts)

    used_draft: set[int] = set()
    matched_source: set[str] = set()
    fact_drifts: list[FactDrift] = []
    for fact in source_facts.facts:
        match_index = next(
            (
                index
                for index, candidate in enumerate(draft_facts.facts)
                if index not in used_draft and equivalent(fact, candidate)
            ),
            None,
        )
        if match_index is not None:
            used_draft.add(match_index)
            matched_source.add(fact.fact_id)
            continue
        candidate = _closest_draft_fact(fact, draft_facts.facts)
        fact_drifts.append(
            FactDrift(
                kind=fact.kind,
                fact_id=fact.fact_id,
                before=fact.normalized,
                after=candidate.normalized if candidate else "",
                reason="changed" if candidate else "missing",
            )
        )
    for index, fact in enumerate(draft_facts.facts):
        if index not in used_draft:
            fact_drifts.append(
                FactDrift(
                    kind=fact.kind,
                    fact_id=fact.fact_id,
                    before="",
                    after=fact.normalized,
                    reason="added",
                )
            )

    claim_drifts: list[ClaimDrift] = []
    for claim in source_claims.claims:
        if not claim.fact_ids:
            continue
        if not any(fact_id in matched_source for fact_id in claim.fact_ids):
            claim_drifts.append(
                ClaimDrift(claim_id=claim.claim_id, reason="evidence lost", fact_ids=list(claim.fact_ids))
            )

    source_normalized = {claim.normalized for claim in source_claims.claims}
    new_claims = [
        claim for claim in draft_claims.claims if not claim.fact_ids and claim.normalized not in source_normalized
    ]
    matcher = difflib.SequenceMatcher(None, source_text, draft_text, autojunk=False)
    changed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            changed += max(i2 - i1, j2 - j1)
    over_editing = min(1.0, changed / max(len(source_text), 1))

    reasons: list[str] = []
    if fact_drifts:
        reasons.append(f"protected fact drift: {len(fact_drifts)}")
    if claim_drifts:
        reasons.append(f"claim evidence lost: {len(claim_drifts)}")
    if over_editing > 0.35:
        reasons.append(f"over-editing: {over_editing:.2%}")
    if new_claims:
        reasons.append(f"new unsupported claims: {len(new_claims)}")
    verdict: Literal["pass", "warn", "fail"]
    if fact_drifts or claim_drifts or (plan.units and reconstruct_mismatch(source_text, draft_text, plan)):
        verdict = "fail"
    elif over_editing > 0.35 or new_claims:
        verdict = "warn"
    else:
        verdict = "pass"
    return RewriteVerification(
        verdict=verdict,
        fact_drifts=fact_drifts,
        claim_drifts=claim_drifts,
        over_editing=over_editing,
        new_claim_count=len(new_claims),
        blocked=verdict == "fail",
        reasons=reasons,
    )


def reconstruct_mismatch(source_text: str, draft_text: str, plan: RewritePlan) -> bool:
    return execute_plan(source_text, plan).text != draft_text


def rewrite_document(source_path: str | Path, candidate_path: str | Path) -> RewriteResult:
    source_path = Path(source_path)
    candidate_text = Path(candidate_path).read_text(encoding="utf-8-sig")
    source_text, source_blocks = extract(source_path)
    plan = build_rewrite_plan(source_path, candidate_text, text=source_text, blocks=source_blocks)
    draft = execute_plan(source_text, plan)
    verification = verify_rewrite(source_path, draft.text, plan)
    return RewriteResult(plan=plan, draft=draft, verification=verification)


def render_rewrite_markdown(result: RewriteResult) -> str:
    verification = result.verification
    lines = [
        f"# Rewrite verification: {verification.verdict.upper()}",
        "",
        f"- plan: {result.plan.plan_id}",
        f"- units: {len(result.plan.units)}",
        f"- applied: {len(result.draft.applied_unit_ids)}",
        f"- rejected: {len(result.draft.rejected_units)}",
        f"- over-editing: {verification.over_editing:.2%}",
        "",
        "## Fact drift",
        "",
    ]
    if not verification.fact_drifts:
        lines.append("none")
    for drift in verification.fact_drifts:
        lines.append(f"- {drift.kind}: {drift.before!r} -> {drift.after!r} ({drift.reason})")
    lines.extend(["", "## Claim drift", ""])
    if not verification.claim_drifts:
        lines.append("none")
    for claim_drift in verification.claim_drifts:
        lines.append(f"- {claim_drift.claim_id}: {claim_drift.reason}")
    lines.extend(["", "## Reasons", ""])
    lines.extend(f"- {reason}" for reason in verification.reasons) if verification.reasons else lines.append("none")
    return "\n".join(lines) + "\n"
