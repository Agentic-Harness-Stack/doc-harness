"""Deterministic, precision-first truth checks. A finding is a review prompt, not a truth verdict."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from doc_harness.contracts import (
    Claim,
    Evidence,
    FactGraph,
    ProtectedFact,
    RewriteResult,
    Span,
    TruthFinding,
)

from ..facts.units import decimal_text, parse_number, unit_from_prefix
from ..ingest.blocks import build_block_map
from ..rewrite import OVER_EDIT_FAIL, OVER_EDIT_WARN

_TARGET_CUES = ("目标", "计划", "预期", "预计", "预算", "承诺", "规划")
_ACTUAL_CUES = ("实际", "当前", "目前", "实测", "已完成", "现状")
_SPLIT_CUES = ("分别", "其中", "拆分", "各类", "各项")
_SHARE_CUES = ("覆盖率", "占比", "比例", "完成率", "可用性", "成功率")
_GROWTH_CUES = ("增长", "同比", "环比", "提升", "下降", "降低", "增速", "百分点")
_GROWTH_ABSOLUTE_CUES = ("提升至", "增长至", "达到", "升至", "提高到")
_YEAR_CANDIDATE_RE = re.compile(r"(?<![\d.,])((?:19|20)\d{2})(?!\d)")
_YEAR_BARE_FOLLOW_RE = re.compile(r"\s*(?:[\u3002\uff0c\uff09),.;]|$)")
_YEAR_BARE_PRECEDE_RE = re.compile(r"(?:[\u3001\u3002\uff0c,;\uff1b:\uff1a]|\s)$")
_NON_TIME_UNIT_RE = re.compile(
    r"(?:\u4e07|\u4ebf|\u5343|\u767e|\u5341|\u4e2a|\u4eba|\u53f0|\u6761|\u6b21|\u540d|\u6237|\u9879|\u4ef6|\u5957|\u5143|\u7f8e\u5143)"
)
_YEAR_FOLLOW_RE = re.compile(r"\s*(?:年|[-/]\s*\d{1,2}|[Qq]\s*[1-4]|第?\s*[1-4一二三四]\s*季度)")
_MONTH_RE = re.compile(r"(?:(?<![\d.,])(?:19|20)\d{2}\s*[-/年]\s*(\d{1,2})(?!\d)|(?<!\d)(\d{1,2})\s*月)")
_QUARTER_RE = re.compile(
    r"(?<![A-Za-z])Q\s*([1-4])(?![0-9])|第\s*([1-4一二三四])\s*季度|(?<![\d第])([1-4一二三四])季度",
    re.IGNORECASE,
)
_CN_QUARTERS = {"一": 1, "二": 2, "三": 3, "四": 4}
_FULL_DATE_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})[-/年](\d{1,2})[-/月](\d{1,2})日?")
_PROSE_BLOCK_TYPES = frozenset({"paragraph", "list_item"})
_SKIP_SECTIONS = ("评论", "批注", "comments", "revision", "修订记录")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def _finding_id(
    check_id: str,
    rule_id: str,
    fact_ids: list[str],
    claim_ids: list[str],
    spans: list[Span],
    salt: str = "",
) -> str:
    anchors = [span.quote_hash or f"{span.start}:{span.end}" for span in spans]
    raw = "|".join([check_id, rule_id, *fact_ids, *claim_ids, *anchors, salt])
    return "TF-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _finding(
    *,
    check_id: str,
    rule_id: str,
    severity: str,
    relation: str,
    title: str,
    why: str,
    fix: str,
    spans: list[Span],
    scope: str = "span",
    fact_ids: list[str] | None = None,
    claim_ids: list[str] | None = None,
    evidence: list[Evidence] | None = None,
    confidence: float = 0.8,
    needs_human: bool = True,
    false_positive_note: str = "",
    salt: str = "",
) -> TruthFinding:
    fact_ids = fact_ids or []
    claim_ids = claim_ids or []
    return TruthFinding(
        finding_id=_finding_id(check_id, rule_id, fact_ids, claim_ids, spans, salt),
        rule_id=rule_id,
        check_id=check_id,  # type: ignore[arg-type]
        severity=severity,  # type: ignore[arg-type]
        relation=relation,  # type: ignore[arg-type]
        scope=scope,  # type: ignore[arg-type]
        title=title,
        why=why,
        fix=fix,
        spans=spans,
        fact_ids=fact_ids,
        claim_ids=claim_ids,
        evidence=evidence or [],
        confidence=confidence,
        needs_human=needs_human,
        false_positive_note=false_positive_note,
    )


def _context_has(text: str, cues: tuple[str, ...]) -> bool:
    return any(cue in text for cue in cues)


def _local_context(fact: ProtectedFact, window: int = 18) -> str:
    """Return a bounded window around the fact inside its sentence/context."""
    context = fact.context or fact.text
    index = context.find(fact.text)
    if index < 0:
        return context
    start = max(0, index - window)
    end = min(len(context), index + len(fact.text) + window)
    return context[start:end]


def _role_shift(left: ProtectedFact, right: ProtectedFact) -> bool:
    left_local = _local_context(left)
    right_local = _local_context(right)
    left_target = _context_has(left_local, _TARGET_CUES)
    left_actual = _context_has(left_local, _ACTUAL_CUES)
    right_target = _context_has(right_local, _TARGET_CUES)
    right_actual = _context_has(right_local, _ACTUAL_CUES)
    if (left_target and right_actual) or (left_actual and right_target):
        return True
    return bool(_context_has(left_local, _SPLIT_CUES) or _context_has(right_local, _SPLIT_CUES))


def _explicit_year(text: str) -> int | None:
    for match in _YEAR_CANDIDATE_RE.finditer(text):
        following = text[match.end() :]
        parenthesized = match.start() > 0 and text[match.start() - 1] in "（(" and following.startswith(("）", ")"))
        bare = _YEAR_BARE_FOLLOW_RE.match(following) and _YEAR_BARE_PRECEDE_RE.search(text[: match.start()])
        if parenthesized or _YEAR_FOLLOW_RE.match(following) or bare:
            return int(match.group(1))
    return None


def _ambiguous_year(text: str) -> bool:
    explicit = _explicit_year(text)
    for match in _YEAR_CANDIDATE_RE.finditer(text):
        value = int(match.group(1))
        suffix = text[match.end() :].lstrip()
        if value == explicit or _NON_TIME_UNIT_RE.match(suffix) or unit_from_prefix(suffix)[0]:
            continue
        return True
    return False


def _time_parts(fact: ProtectedFact) -> tuple[int | None, int | None, int | None, int | None]:
    text = f"{fact.context or fact.text} {' '.join(fact.section_path)}"
    month, day = _MONTH_RE.search(text), _FULL_DATE_RE.search(text)
    quarter = _QUARTER_RE.search(text)
    raw = next((group for group in quarter.groups() if group), None) if quarter else None
    return (
        _explicit_year(text),
        int(month.group(1) or month.group(2)) if month else None,
        int(day.group(3)) if day else None,
        (_CN_QUARTERS.get(raw) or int(raw)) if raw else None,
    )


def _same_scope(left: ProtectedFact, right: ProtectedFact) -> bool:
    if left.time != right.time:
        return False
    left_text = f"{left.context or left.text} {' '.join(left.section_path)}"
    right_text = f"{right.context or right.text} {' '.join(right.section_path)}"
    if _ambiguous_year(left_text) or _ambiguous_year(right_text):
        return False
    left_parts = _time_parts(left)
    right_parts = _time_parts(right)
    if any(part is not None for part in left_parts) != any(part is not None for part in right_parts):
        return False
    if left_parts != right_parts:
        return False
    if left.source and right.source and left.source != right.source:
        return False
    if left.polarity != right.polarity or left.modality != right.modality:
        return False
    return left.conditions == right.conditions


def _number_value(fact: ProtectedFact) -> Decimal | None:
    return parse_number(fact.value)


def _display(fact: ProtectedFact) -> str:
    if fact.kind == "percentage":
        value = parse_number(fact.value)
        if value is not None:
            return f"{decimal_text(value * 100)}%"
    return fact.normalized


def _display_normalized(text: str, kind: str) -> str:
    if kind == "percentage":
        value = parse_number(text)
        if value is not None:
            return f"{decimal_text(value * 100)}%"
    return text


def numeric_inconsistencies(facts: list[ProtectedFact], *, require_two_spans_for_p1: bool = True) -> list[TruthFinding]:
    """T1: same extracted metric/entity/unit/dimension has different values.

    ``require_two_spans_for_p1`` is kept for call-site compatibility; the report
    applies that policy globally, so a two-span T1 stays P1 when it is disabled.
    """
    groups: dict[tuple[str, str, str, str], list[ProtectedFact]] = {}
    for fact in facts:
        if fact.kind not in {"number", "percentage"}:
            continue
        metric = fact.metric.strip().upper()
        if not metric:
            continue
        key = (metric, fact.entity.strip(), fact.dimension, fact.unit)
        groups.setdefault(key, []).append(fact)

    findings: list[TruthFinding] = []
    for group in groups.values():
        for index, left in enumerate(group):
            for right in group[index + 1 :]:
                if not _same_scope(left, right) or _role_shift(left, right):
                    continue
                left_value = _number_value(left)
                right_value = _number_value(right)
                if left_value is None or right_value is None or left_value == right_value:
                    continue
                exact = (
                    left.span.span_quality == "exact"
                    and right.span.span_quality == "exact"
                    and left.section_path == right.section_path
                )
                severity = "P1" if exact else "P2"
                findings.append(
                    _finding(
                        check_id="T1",
                        rule_id="DH-FACT-NUM-002",
                        severity=severity,
                        relation="contradicts",
                        title="同一指标出现不同数值",
                        why=(f"指标 {left.metric} 在相同口径下出现 {_display(left)} 与 {_display(right)} 两个不同值。"),
                        fix="核对时间窗口、口径、单位和来源；保留一个值，或明确区分条件并标注假设。",
                        spans=[left.span, right.span],
                        fact_ids=[left.fact_id, right.fact_id],
                        evidence=[
                            Evidence(type="fact", ref=left.fact_id, text=_display(left)),
                            Evidence(type="fact", ref=right.fact_id, text=_display(right)),
                        ],
                        false_positive_note=(
                            "目标/实际、不同时间、不同条件、同名指标的不同拆分项可能合法不同；"
                            "P1 需要同节且两个精确 span。"
                        ),
                    )
                )
    return findings


def range_sanity(facts: list[ProtectedFact]) -> list[TruthFinding]:
    """T2a: a range whose lower bound is greater than its upper bound."""
    findings: list[TruthFinding] = []
    for fact in facts:
        if fact.kind != "range":
            continue
        parts = fact.value.split("..", 1)
        if len(parts) != 2:
            continue
        left = parse_number(parts[0])
        right = parse_number(parts[1])
        if left is None or right is None or left <= right:
            continue
        severity = "P1" if fact.span.span_quality == "exact" else "P2"
        findings.append(
            _finding(
                check_id="T2",
                rule_id="DH-FACT-RANGE-001",
                severity=severity,
                relation="contradicts",
                title="区间上下界颠倒",
                why=f"区间 {fact.text} 的下界 {left} 大于上界 {right}。",
                fix="交换上下界，或确认原文是否写反；不要自动改写。",
                spans=[fact.span],
                fact_ids=[fact.fact_id],
                evidence=[Evidence(type="fact", ref=fact.fact_id, text=fact.normalized)],
                false_positive_note="负向区间或坐标轴顺序可能使用反向书写；需人工确认语义。",
            )
        )
    return findings


def percentage_sanity(facts: list[ProtectedFact]) -> list[TruthFinding]:
    """T2b: a share/coverage percentage outside [0, 1]."""
    findings: list[TruthFinding] = []
    for fact in facts:
        if fact.kind != "percentage":
            continue
        local = _local_context(fact)
        if not _context_has(local, _SHARE_CUES):
            continue
        if _context_has(local, _GROWTH_CUES) and not _context_has(local, _GROWTH_ABSOLUTE_CUES):
            continue
        value = _number_value(fact)
        if value is None or Decimal(0) <= value <= Decimal(1):
            continue
        severity = "P1" if fact.span.span_quality == "exact" else "P2"
        findings.append(
            _finding(
                check_id="T2",
                rule_id="DH-FACT-PCT-001",
                severity=severity,
                relation="contradicts",
                title="占比/覆盖率超出 0–100%",
                why=f"占比类数值 {_display(fact)} 超出 0–100% 的合理范围。",
                fix="核对分子/分母、百分比与小数点的口径；保留原值并标为待核实。",
                spans=[fact.span],
                fact_ids=[fact.fact_id],
                evidence=[Evidence(type="fact", ref=fact.fact_id, text=_display(fact))],
                false_positive_note="增长率、倍数或非占比类百分比可能超过 100%；仅在占比/覆盖率语境触发。",
            )
        )
    return findings


def date_sanity(facts: list[ProtectedFact]) -> list[TruthFinding]:
    """T3: a date canonicalizer marked invalid."""
    findings: list[TruthFinding] = []
    for fact in facts:
        if fact.kind != "date" or not fact.value.startswith("invalid:"):
            continue
        severity = "P1" if fact.span.span_quality == "exact" else "P2"
        findings.append(
            _finding(
                check_id="T3",
                rule_id="DH-FACT-DATE-002",
                severity=severity,
                relation="contradicts",
                title="日期非法",
                why=f"日期 {fact.text} 无法解析为合法日历日期。",
                fix="核对年月日、闰年和月份天数；不要猜测正确日期。",
                spans=[fact.span],
                fact_ids=[fact.fact_id],
                evidence=[Evidence(type="fact", ref=fact.fact_id, text=fact.normalized)],
                false_positive_note="季度、相对时间和自定义日期格式可能不在当前解析范围；需人工确认。",
            )
        )
    return findings


def _date_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text)
    match = _FULL_DATE_RE.search(compact)
    if match:
        year, month, day = (int(part) for part in match.groups())
        return f"{year}-{month}-{day}"
    return compact.rstrip("日号")


def _blank_comments(text: str) -> str:
    return _HTML_COMMENT_RE.sub(lambda match: " " * len(match.group(0)), text)


def invalid_dates(
    text: str,
    blocks: list[dict] | None = None,
    *,
    known: Iterable[str] = (),
) -> list[TruthFinding]:
    """T3 text-level fallback for full-year dates the fact extractor normalizes.

    Only anchored paragraph/list_item blocks are scanned; headings, code, tables,
    comments, revisions, and suppressed sections are excluded. Dates already
    reported by ``date_sanity`` are suppressed through ``known``.
    """
    known_keys = {_date_key(item) for item in known}
    fallback_blocks = blocks if blocks is not None else [{"type": "paragraph", "text": text}]
    findings: list[TruthFinding] = []
    for block in build_block_map(text, fallback_blocks).blocks:
        if not block.anchored or block.type not in _PROSE_BLOCK_TYPES:
            continue
        if any(cue in " ".join(block.section_path).lower() for cue in _SKIP_SECTIONS):
            continue
        scan_text = _blank_comments(block.text)
        for match in _FULL_DATE_RE.finditer(scan_text):
            raw = match.group(0)
            if _date_key(raw) in known_keys:
                continue
            year, month, day = (int(part) for part in match.groups())
            try:
                date(year, month, day)
            except ValueError:
                span = Span(
                    start=block.start + match.start(),
                    end=block.start + match.end(),
                    text=raw,
                    block_id=block.block_id,
                    block_offset_start=match.start(),
                    block_offset_end=match.end(),
                    quote_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                    span_quality="degraded",
                )
                findings.append(
                    _finding(
                        check_id="T3",
                        rule_id="DH-FACT-DATE-002",
                        severity="P1" if span.span_quality == "exact" else "P2",
                        relation="contradicts",
                        title="日期非法",
                        why=f"日期 {raw} 无法解析为合法日历日期。",
                        fix="核对年月日、闰年和月份天数；不要猜测正确日期。",
                        spans=[span],
                        evidence=[Evidence(type="rule", ref="DH-FACT-DATE-002", text=raw)],
                        false_positive_note="只在完整年月日无法通过日历时触发；季度、相对时间和自定义格式不在此范围。",
                    )
                )
    return findings


def rewrite_preservation(
    result: RewriteResult,
    source_facts: FactGraph,
    source_claims: list[Claim],
) -> list[TruthFinding]:
    """T8: surface source-side fact/claim drift and blocked verification."""
    facts_by_id = {fact.fact_id: fact for fact in source_facts.facts}
    claims_by_id = {claim.claim_id: claim for claim in source_claims}
    findings: list[TruthFinding] = []
    verification = result.verification

    for drift in verification.fact_drifts:
        source_fact = facts_by_id.get(drift.fact_id)
        if source_fact is None:
            continue
        severity = "P1" if drift.reason in {"changed", "missing"} and source_fact.span.span_quality == "exact" else "P2"
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-REWRITE-001",
                severity=severity,
                relation="missing" if drift.reason == "missing" else "contradicts",
                title="候选改写改变或丢失受保护事实",
                why=(
                    f"事实 {_display(source_fact)} 在候选稿中变为 "
                    f"{_display_normalized(drift.after, source_fact.kind) or '缺失'}（{drift.reason}）。"
                ),
                fix="恢复原事实，或在签核记录中明确说明变更理由；不要静默接受。",
                spans=[source_fact.span],
                fact_ids=[source_fact.fact_id],
                evidence=[Evidence(type="fact", ref=source_fact.fact_id, text=_display(source_fact))],
                false_positive_note="候选稿可能有意修正错误事实；需要来源和签核，而不是自动阻断。",
                salt=f"{result.candidate_sha256}:{drift.after}",
            )
        )

    for claim_drift in verification.claim_drifts:
        source_claim = claims_by_id.get(claim_drift.claim_id)
        if source_claim is None:
            continue
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-CLAIM-001",
                severity="P1" if source_claim.span.span_quality == "exact" else "P2",
                relation="missing",
                title="候选改写丢失 claim 证据",
                why=f"claim {source_claim.text[:80]} 在候选稿中失去了原有事实证据。",
                fix="恢复证据，或补充新的可定位证据；不要只保留结论。",
                spans=[source_claim.span],
                claim_ids=[source_claim.claim_id],
                fact_ids=list(claim_drift.fact_ids),
                evidence=[Evidence(type="claim", ref=source_claim.claim_id, text=source_claim.text)],
                false_positive_note="claim 可能被有意删除或重写；需要人工确认结论是否仍成立。",
                salt=f"{result.candidate_sha256}:{claim_drift.reason}",
            )
        )

    document_span = Span(start=0, end=0, text="", quote_hash="", span_quality="degraded")
    if verification.new_claim_count > 0:
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-REWRITE-001",
                severity="P2",
                relation="missing",
                title="候选新增 claim 未验证",
                why=f"候选稿新增 {verification.new_claim_count} 个 claim，truth 当前不验证新增 claim 的证据。",
                fix="为新增 claim 补充可定位证据，或明确标为假设；不要自动接受。",
                spans=[document_span],
                scope="document",
                evidence=[Evidence(type="metric", ref="new_claim_count", text=str(verification.new_claim_count))],
                false_positive_note="新增 claim 可能是合法的补充说明；需要人工确认。",
                salt=f"{result.candidate_sha256}:new-claims",
            )
        )
    if verification.over_editing > OVER_EDIT_WARN:
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-REWRITE-001",
                severity="P1" if verification.over_editing > OVER_EDIT_FAIL else "P2",
                relation="contradicts",
                title="候选改写过度改写",
                why=f"候选稿过度改写比例 {verification.over_editing:.0%}，可能引入未审计变化。",
                fix="缩小改动范围，按最小编辑重新提交候选稿。",
                spans=[document_span],
                scope="document",
                evidence=[Evidence(type="metric", ref="over_editing", text=f"{verification.over_editing:.2f}")],
                false_positive_note="大幅改写在重构场景可能合理；需要人工确认范围。",
                salt=f"{result.candidate_sha256}:over-edit",
            )
        )
    if verification.blocked:
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-REWRITE-001",
                severity="P1",
                relation="contradicts",
                title="候选改写未通过验证",
                why="；".join(verification.reasons) or "rewrite verification blocked the candidate.",
                fix="先修复阻断原因，再重新验证；不要绕过 rewrite/apply 门禁。",
                spans=[document_span],
                scope="document",
                evidence=[
                    Evidence(
                        type="rule",
                        ref="rewrite.blocked",
                        text="; ".join(verification.reasons) or "rewrite verification blocked the candidate.",
                    )
                ],
                false_positive_note="阻断可能来自范围/格式/结构问题；需要人工确认具体原因。",
                salt=f"{result.candidate_sha256}:blocked",
            )
        )
    elif verification.reasons and not findings:
        findings.append(
            _finding(
                check_id="T8",
                rule_id="DH-FACT-REWRITE-001",
                severity="P2",
                relation="contradicts",
                title="候选改写有警告",
                why="；".join(verification.reasons),
                fix="核对验证警告；必要时缩小改动范围后重新验证。",
                spans=[document_span],
                scope="document",
                evidence=[Evidence(type="rule", ref="rewrite.warn", text="; ".join(verification.reasons))],
                false_positive_note="警告不一定意味着事实错误；需要人工确认改动是否合理。",
                salt=f"{result.candidate_sha256}:warn",
            )
        )
    return findings
