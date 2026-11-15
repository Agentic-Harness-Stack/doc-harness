"""Read-only rewrite planning, in-memory execution, and fact-safety verification.

The deterministic core does not generate prose. An external agent or author
supplies a candidate rewrite; this module turns the source/candidate delta into
a plan, applies it in memory, and verifies protected facts and claim evidence.
"""

from __future__ import annotations

import base64
import contextlib
import difflib
import hashlib
import os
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

from .apply import verification_digest
from .claims import build_claim_graph
from .engine import audit
from .facts import build_fact_graph
from .facts.units import decimal_text, parse_number, unit_from_prefix
from .ingest import extract
from .ingest.blocks import normalize_whitespace

_LEVEL_RE = re.compile(r"[，。；：、,.!?;:]")
OVER_EDIT_WARN = 0.05
OVER_EDIT_FAIL = 0.35
CLOSEST_FACT_MIN_SCORE = 1.0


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
    for unit in reversed(sorted(accepted, key=lambda item: (item.start, item.end))):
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


def _rewrite_fact_key(fact) -> tuple[Any, ...]:
    """Match protected values while ignoring wording, heading, and context."""
    if fact.kind in {"number", "percentage"}:
        value = parse_number(fact.value)
        if value is None:
            return (fact.kind, fact.value, fact.unit, fact.dimension)
        if fact.kind == "percentage":
            return (fact.kind, fact.dimension, decimal_text(value), fact.polarity, fact.modality)
        if fact.dimension in {"time", "data"}:
            _, _, factor = unit_from_prefix(fact.unit)
            return (fact.kind, fact.dimension, decimal_text(value * factor), fact.polarity, fact.modality)
        return (fact.kind, fact.dimension, decimal_text(value), fact.unit, fact.polarity, fact.modality)
    if fact.kind == "range":
        parts = fact.value.split("..", 1)
        if len(parts) != 2:
            return (fact.kind, fact.value, fact.unit, fact.dimension)
        _, _, factor = unit_from_prefix(fact.unit)
        left = parse_number(parts[0])
        right = parse_number(parts[1])
        if left is None or right is None:
            return (fact.kind, fact.value, fact.unit, fact.dimension)
        return (
            fact.kind,
            fact.dimension,
            decimal_text(left * factor),
            decimal_text(right * factor),
            fact.unit if fact.dimension not in {"time", "data"} else "",
        )
    if fact.kind == "date":
        if fact.value.startswith("relative:"):
            token = fact.value.split(":", 1)[1]
            group = (
                "current"
                if token in {"目前", "当前", "现在", "如今"}
                else "near"
                if token in {"近期", "最近"}
                else token
            )
            return (fact.kind, "relative", group)
        return (fact.kind, fact.value)
    if fact.kind == "negation":
        return (fact.kind, fact.polarity, fact.modality)
    if fact.kind == "modality":
        return (fact.kind, fact.modality)
    if fact.kind == "condition":
        normalized = tuple(re.sub(r"[，,。；;：:\s]+", "", condition) for condition in fact.conditions)
        return (fact.kind, normalized)
    if fact.kind == "source":
        return (fact.kind, fact.value)
    return (fact.kind, fact.value)


def _closest_draft_fact(source_fact, draft_facts):
    candidates = [fact for fact in draft_facts if fact.kind == source_fact.kind]
    if not candidates:
        return None

    def score(fact) -> float:
        value = 0.0
        metric_match = bool(source_fact.metric) and source_fact.metric == fact.metric
        entity_match = bool(source_fact.entity) and source_fact.entity == fact.entity
        for attribute in ("metric", "entity"):
            source_value = getattr(source_fact, attribute)
            draft_value = getattr(fact, attribute)
            if source_value and source_value == draft_value:
                value += 2.0
            elif source_value and draft_value:
                value -= 1.0
        metadata_free = not (source_fact.metric or source_fact.entity or fact.metric or fact.entity)
        if metric_match or entity_match or metadata_free:
            for attribute in ("dimension", "unit"):
                source_value = getattr(source_fact, attribute)
                draft_value = getattr(fact, attribute)
                if source_value and source_value == draft_value:
                    value += 2.0
                elif source_value and draft_value:
                    value -= 1.0
        value -= min(abs(fact.span.start - source_fact.span.start) / 200.0, 2.0)
        return value

    closest = max(candidates, key=score)
    return closest if score(closest) >= CLOSEST_FACT_MIN_SCORE else None


def verify_rewrite(
    source_path: str | Path,
    draft_text: str,
    plan: RewritePlan,
    *,
    rejected_units: list[str] | None = None,
) -> RewriteVerification:
    source_path = Path(source_path)
    source_text, source_blocks = extract(source_path)
    source_facts = build_fact_graph(source_path, text=source_text, blocks=source_blocks)
    source_claims = build_claim_graph(source_path, text=source_text, blocks=source_blocks, fact_graph=source_facts)

    draft_extracted, draft_blocks = _blocks_for_text(draft_text)
    draft_path = Path("draft.md")
    draft_facts = build_fact_graph(draft_path, text=draft_extracted, blocks=draft_blocks)
    draft_claims = build_claim_graph(draft_path, text=draft_extracted, blocks=draft_blocks, fact_graph=draft_facts)

    executed = execute_plan(source_text, plan)
    if rejected_units is None:
        rejected_units = executed.rejected_units
    reconstruction_mismatch = executed.text != draft_text

    source_keys = {_rewrite_fact_key(fact) for fact in source_facts.facts}
    draft_keys = {_rewrite_fact_key(fact) for fact in draft_facts.facts}
    draft_by_key = {_rewrite_fact_key(fact): fact for fact in draft_facts.facts}
    fact_drifts: list[FactDrift] = []
    for fact in source_facts.facts:
        key = _rewrite_fact_key(fact)
        if key in draft_keys:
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
    for key in draft_keys - source_keys:
        fact = draft_by_key[key]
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
        source_claim_keys = {_rewrite_fact_key(fact) for fact in source_facts.facts if fact.fact_id in claim.fact_ids}
        if not any(key in draft_keys for key in source_claim_keys):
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
    if rejected_units:
        reasons.append(f"rejected units: {len(rejected_units)}")
    if reconstruction_mismatch:
        reasons.append("draft does not match the executable plan")
    if over_editing > OVER_EDIT_WARN:
        reasons.append(f"over-editing: {over_editing:.2%}")
    if new_claims:
        reasons.append(f"new unsupported claims: {len(new_claims)}")
    verdict: Literal["pass", "warn", "fail"]
    if fact_drifts or claim_drifts or rejected_units or reconstruction_mismatch:
        verdict = "fail"
    elif over_editing > OVER_EDIT_FAIL or new_claims:
        verdict = "fail" if over_editing > OVER_EDIT_FAIL else "warn"
    elif over_editing > OVER_EDIT_WARN:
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
    candidate_bytes = Path(candidate_path).read_bytes()
    candidate_suffix = Path(candidate_path).suffix.lower()
    if candidate_suffix in {".docx", ".html"}:
        fd, candidate_copy = tempfile.mkstemp(suffix=candidate_suffix)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(candidate_bytes)
            candidate_text, _ = extract(candidate_copy)
        finally:
            with contextlib.suppress(OSError):
                os.unlink(candidate_copy)
    else:
        candidate_text = candidate_bytes.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    source_text, source_blocks = extract(source_path)
    plan = build_rewrite_plan(source_path, candidate_text, text=source_text, blocks=source_blocks)
    draft = execute_plan(source_text, plan)
    verification = verify_rewrite(source_path, draft.text, plan, rejected_units=draft.rejected_units)
    return RewriteResult(
        plan=plan,
        draft=draft,
        verification=verification,
        verification_sha256=verification_digest(verification),
        candidate_b64=base64.b64encode(candidate_bytes).decode("ascii"),
        candidate_sha256=hashlib.sha256(candidate_bytes).hexdigest(),
        candidate_suffix=candidate_suffix,
    )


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
