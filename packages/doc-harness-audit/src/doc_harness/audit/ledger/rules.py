"""Deterministic ledger rules for fact-level ambiguity (issue #7).

Findings are conservative candidates for human review, never truth values.
Each carries a stable rule_id, why/fix, and span/evidence. Ledger-only output is
limited to P1/P2: NUM (source/unit/baseline), DATE (relative/imprecise), UNIT
(inconsistent metric units), NEG (scope/double negation/conditions), SRC
(vague/missing attribution), and SPAN (missing quote anchor).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from doc_harness.contracts import Fact, FactLedger, Span
from doc_harness.contracts.common import Severity

from ..rules.registry import load_registry

_CLAUSE_BREAKS = "。；\n!?！？，,、:："
_SENTENCE_BREAKS = "。；\n!?！？"
_VAGUE_WORDS = (
    "相关",
    "有关",
    "某",
    "内部",
    "行业",
    "权威",
    "公开",
    "据悉",
    "据传",
    "报道",
    "业内人士",
    "消息人士",
    "据了解",
    "来源不明",
)
_BASELINE_RE = re.compile(
    r"较|相比|同比|环比|对比|相对|基线|基准|口径|分母|期初|年初|上期|去年|前年|上年|vs\.?",
    re.IGNORECASE,
)
_FULL_DATE_RE = re.compile(r"\d{4}\s*[-/年]\s*\d{1,2}\s*[-/月]\s*\d{1,2}\s*日?")
_QUARTER_RE = re.compile(r"(?:Q[1-4]|第?[一二三四1-4]\s*季度)", re.IGNORECASE)

_UNIT_SCALE: dict[str, tuple[str, float]] = {
    "毫秒": ("time", 1.0),
    "ms": ("time", 1.0),
    "秒": ("time", 1_000.0),
    "s": ("time", 1_000.0),
    "分钟": ("time", 60_000.0),
    "min": ("time", 60_000.0),
    "小时": ("time", 3_600_000.0),
    "h": ("time", 3_600_000.0),
    "元": ("money", 1.0),
    "万元": ("money", 10_000.0),
    "亿元": ("money", 100_000_000.0),
    "B": ("size", 1.0),
    "KB": ("size", 1_024.0),
    "MB": ("size", 1_048_576.0),
    "GB": ("size", 1_073_741_824.0),
    "TB": ("size", 1_099_511_627_776.0),
    "km/h": ("speed", 1.0),
    "请求/秒": ("rate", 1.0),
    "次/秒": ("rate", 1.0),
    "QPS": ("rate", 1.0),
    "TPS": ("rate", 1.0),
    "请求/分钟": ("rate", 1.0 / 60.0),
    "次/分钟": ("rate", 1.0 / 60.0),
    "%": ("percent", 1.0),
    "％": ("percent", 1.0),
    "个": ("count", 1.0),
    "人": ("count", 1.0),
    "台": ("count", 1.0),
    "次": ("count", 1.0),
    "项": ("count", 1.0),
    "条": ("count", 1.0),
    "家": ("count", 1.0),
}


def _finding(
    rule_id: str,
    severity: Severity,
    fact: Fact,
    why: str,
    fix: str,
    *,
    title: str,
    needs_human: bool = False,
    evidence: tuple[str, ...] = (),
    span: Span | None = None,
) -> dict[str, Any]:
    chosen_span = span if span is not None else fact.span
    # P1 must have a usable span; degrade instead of emitting an unanchored P1.
    if severity == "P1" and not (chosen_span.text.strip() and chosen_span.end > chosen_span.start):
        severity = "P2"
    resolution = load_registry().resolve(rule_id)
    return {
        "rule_id": resolution.rule_id,
        "rule_registered": resolution.registered,
        "severity": severity,
        "fact_id": fact.fact_id,
        "span": chosen_span,
        "title": title,
        "why": why,
        "fix": fix,
        "needs_human": needs_human,
        "evidence": list(evidence or (fact.fact_id,)),
    }


def _document_text(ledger: FactLedger, text: str | None) -> str:
    if text is not None:
        return text
    try:
        path = Path(ledger.document.path)
        if path.is_file():
            return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        pass
    return ""


def _clause_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    left = max((text.rfind(ch, 0, start) for ch in _CLAUSE_BREAKS), default=-1) + 1
    right_candidates = [text.find(ch, end) for ch in _CLAUSE_BREAKS]
    right_candidates = [pos for pos in right_candidates if pos >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return left, right


def _sentence_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    left = max((text.rfind(ch, 0, start) for ch in _SENTENCE_BREAKS), default=-1) + 1
    right_candidates = [text.find(ch, end) for ch in _SENTENCE_BREAKS]
    right_candidates = [pos for pos in right_candidates if pos >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return left, right


def _overlaps(a: Span, b: Span) -> bool:
    return a.start < b.end and a.end > b.start


def _inside_source_anchor(fact: Fact, sources: list[Fact]) -> bool:
    return any(
        source.source.kind in {"url", "citation"}
        and source.span.start <= fact.span.start
        and fact.span.end <= source.span.end
        for source in sources
    )


def _locator_is_vague(locator: str) -> bool:
    value = locator.strip("《》<>()（）[]【】 \t")
    if not value:
        return True
    if value.startswith(("http://", "https://")):
        return False
    if re.fullmatch(r"\[\d+\]", value):
        return False
    if len(value) < 4:
        return True
    return any(word in value for word in _VAGUE_WORDS)


def _usable_source(fact: Fact) -> bool:
    source = fact.source
    if source.kind in {"url", "citation"}:
        return bool(source.locator)
    if source.kind in {"document", "inline"}:
        return bool(source.locator) and not _locator_is_vague(source.locator)
    return False


def _vague_source_fact(fact: Fact) -> bool:
    if fact.type != "source":
        return False
    if fact.source.kind == "vague":
        return True
    if fact.source.kind in {"attribution", "document", "inline"}:
        return _locator_is_vague(fact.source.locator)
    return False


def _nearby_sources(ledger: FactLedger, fact: Fact, radius: int = 48) -> list[Fact]:
    sources = [item for item in ledger.facts if item.type == "source" and item is not fact]
    same_paragraph = [
        item
        for item in sources
        if item.span.paragraph is not None
        and fact.span.paragraph is not None
        and item.span.paragraph == fact.span.paragraph
        and abs(item.span.start - fact.span.start) <= radius
    ]
    return same_paragraph or [
        item
        for item in sources
        if (item.span.paragraph is None or fact.span.paragraph is None)
        and abs(item.span.start - fact.span.start) <= radius
    ]


def _source_state(ledger: FactLedger, fact: Fact) -> str:
    if _usable_source(fact):
        return "usable"
    for source in sorted(_nearby_sources(ledger, fact), key=lambda item: abs(item.span.start - fact.span.start)):
        if _usable_source(source):
            return "usable"
        if _vague_source_fact(source):
            return "vague"
    return "missing"


def _has_baseline(text: str, fact: Fact) -> bool:
    left, right = _sentence_bounds(text, fact.span.start, fact.span.end)
    return bool(_BASELINE_RE.search(text[left:right]))


def _parse_unit(fact: Fact) -> str:
    value = fact.text.strip()
    for alias in sorted(_UNIT_SCALE, key=len, reverse=True):
        if value.endswith(alias):
            return alias
    return ""


def _metric_key(text: str, fact: Fact) -> str:
    left, _ = _clause_bounds(text, fact.span.start, fact.span.end)
    prefix = text[left : fact.span.start]
    prefix = re.sub(r"[\d\s,，.。:：()（）\[\]【】/·%％]+", "", prefix)
    prefix = re.sub(
        r"(?:为|是|达到|达|约为|约|大约|近|超过|不足|仅|共|累计|平均|分别|当前|目前|已|将|可|能|有|的|在|从|到|至|和|与|及)+$",
        "",
        prefix,
    )
    prefix = prefix.strip("，。；、:：!?！？ ")
    return prefix[-12:]


def _rule_num(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    source_facts = [item for item in ledger.facts if item.type == "source"]
    for fact in ledger.facts:
        if fact.type not in {"number", "percentage", "range"}:
            continue
        if _inside_source_anchor(fact, source_facts):
            continue
        state = _source_state(ledger, fact)
        unit = _parse_unit(fact)
        if state == "usable":
            if fact.type in {"percentage", "range"} and not _has_baseline(text, fact):
                findings.append(
                    _finding(
                        "DH-FACT-NUM-001",
                        "P1",
                        fact,
                        "数值有来源，但没有给出基线、分母或比较口径；读者无法判断该百分比/区间的参照物。",
                        "补充比较基线（如较去年、较基线版本）或分母/样本量；若无可比基线，改为绝对值并说明范围。",
                        title="数值事实缺少基线或口径",
                        needs_human=False,
                    )
                )
            continue
        if fact.type == "number" and not unit and state == "missing":
            why = "数值既没有可识别单位，也没有可定位来源；无法判断量纲和真实性。"
            fix = "补充单位、采集口径和数据来源；若只是序号/示例，明确标注。"
        elif state == "vague":
            why = "数值只附有模糊归因（如“相关报告”“据悉”），没有可定位的来源。"
            fix = "给出可定位来源（报告名、章节、URL 或引用编号）；无法定位时标注为待核实。"
        else:
            why = "数值/百分比没有可定位来源，也没有说明基线或口径。"
            fix = "补充数据来源、采集时间、基线/分母和口径；若只是示例，明确标注为示例。"
        findings.append(
            _finding(
                "DH-FACT-NUM-001",
                "P1",
                fact,
                why,
                fix,
                title="数值事实缺少来源或口径",
            )
        )
    return findings


def _rule_date(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for fact in ledger.facts:
        if fact.type != "date":
            continue
        raw = fact.text.strip()
        precise = bool(_FULL_DATE_RE.fullmatch(raw)) or bool(re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", fact.normalized))
        if precise:
            continue
        if fact.normalized.startswith("relative:"):
            reason = "相对日期没有锚点，读者无法还原具体时间。"
        elif _QUARTER_RE.fullmatch(raw) or "季度" in raw:
            reason = "季度没有标明年份或具体日期。"
        elif re.fullmatch(r"\d{4}\s*[-/年]\s*\d{1,2}\s*月?", raw):
            reason = "日期只精确到月，缺少具体日。"
        elif re.search(r"\d{1,2}\s*月\s*\d{1,2}\s*日", raw):
            reason = "日期缺少年份。"
        else:
            reason = "日期缺少年份或精确日期。"
        findings.append(
            _finding(
                "DH-FACT-DATE-001",
                "P2",
                fact,
                reason,
                "补全年份、月份和日期；相对日期改为绝对日期，或写明相对基准与生成时间。",
                title="日期模糊或缺少年份/精确日期",
            )
        )
    return findings


def _rule_unit(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    groups: dict[str, list[tuple[Fact, str]]] = {}
    for fact in ledger.facts:
        if fact.type != "number":
            continue
        unit = _parse_unit(fact)
        if not unit or unit not in _UNIT_SCALE:
            continue
        key = _metric_key(text, fact)
        if len(key) < 2:
            continue
        groups.setdefault(key, []).append((fact, unit))
    for key, values in groups.items():
        if len(values) < 2:
            continue
        first_fact, first_unit = values[0]
        first_dimension, first_scale = _UNIT_SCALE[first_unit]
        for fact, unit in values[1:]:
            dimension, scale = _UNIT_SCALE[unit]
            if dimension == first_dimension and scale == first_scale:
                continue
            evidence = (first_fact.fact_id, fact.fact_id)
            if dimension == first_dimension:
                severity: Severity = "P1"
                why = f"指标“{key}”先后使用 {first_fact.text} 与 {fact.text}，单位量级不一致，换算后可能相差数量级。"
            else:
                severity = "P2"
                why = f"指标“{key}”先后使用 {first_fact.text} 与 {fact.text}，单位属于不同维度，指标定义可能不一致。"
            findings.append(
                _finding(
                    "DH-FACT-UNIT-001",
                    severity,
                    fact,
                    why,
                    f"统一指标“{key}”的单位和换算口径；保留换算前后的原值或明确标注换算关系。",
                    title="同一指标的单位不一致",
                    needs_human=True,
                    evidence=evidence,
                    span=fact.span,
                )
            )
    return findings


def _rule_neg(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    negations = [item for item in ledger.facts if item.type == "negation"]
    if not text:
        for fact in negations:
            if "double" in fact.note:
                findings.append(
                    _finding(
                        "DH-FACT-NEG-001",
                        "P1",
                        fact,
                        "检测到双重否定，命题方向需要人工确认。",
                        "改为单层否定并明确被否定的对象；必要时拆成两句。",
                        title="否定范围不清",
                        needs_human=True,
                    )
                )
        return findings

    grouped: dict[tuple[int, int], list[Fact]] = {}
    for fact in negations:
        grouped.setdefault(_sentence_bounds(text, fact.span.start, fact.span.end), []).append(fact)
    for group in grouped.values():
        doubles = [fact for fact in group if "double" in fact.note]
        if doubles:
            for fact in doubles:
                findings.append(
                    _finding(
                        "DH-FACT-NEG-001",
                        "P1",
                        fact,
                        "检测到双重否定，字面与意图可能相反，否定范围需要人工确认。",
                        "改为单层否定并明确被否定的对象；必要时拆成两句。",
                        title="否定范围不清（双重否定）",
                        needs_human=True,
                    )
                )
            continue
        unique: list[Fact] = []
        for fact in group:
            if all(fact.text not in seen.text for seen in unique):
                unique.append(fact)
        if len(unique) >= 2:
            findings.append(
                _finding(
                    "DH-FACT-NEG-001",
                    "P2",
                    unique[0],
                    f"同一句出现多个否定词（{'、'.join(item.text for item in unique)}），无法确定它们各自约束的范围。",
                    "把每个否定拆到独立短句，或改写为肯定句并明确例外条件。",
                    title="否定范围不清（多个否定）",
                    needs_human=True,
                )
            )

    condition_findings_spans = {(item["span"].start, item["span"].end) for item in findings}
    for fact in ledger.facts:
        if fact.type != "condition":
            continue
        left, right = _sentence_bounds(text, fact.span.start, fact.span.end)
        sentence = text[left:right]
        negated = any(word in sentence for word in ("未", "不", "没有", "不得", "禁止", "除非"))
        connector = any(word in fact.text for word in ("并且", "同时", "以及", "或", "否则"))
        if (negated and (left, right) not in condition_findings_spans) or (connector and len(fact.text) >= 20):
            findings.append(
                _finding(
                    "DH-FACT-NEG-001",
                    "P2",
                    fact,
                    "条件从句与否定/例外的附着关系不明确，读者可能把条件应用到错误的动作上。",
                    "把条件、动作和例外拆成独立短句，并明确条件只约束哪个结论。",
                    title="条件附着不清",
                    needs_human=True,
                )
            )
    return findings


def _rule_src(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    flagged: list[Span] = []
    for fact in ledger.facts:
        if not _vague_source_fact(fact):
            continue
        if any(_overlaps(fact.span, span) for span in flagged):
            continue
        flagged.append(fact.span)
        locator = fact.source.locator.strip()
        why = f"来源“{fact.text}”没有可定位的出处（locator={locator or '空'}），无法回溯到报告、章节或链接。"
        findings.append(
            _finding(
                "DH-FACT-SRC-001",
                "P1",
                fact,
                why,
                "补充可定位来源（报告名+章节/页码、URL 或引用编号）；无法定位时标注“待核实”。",
                title="来源缺失或归因模糊",
                needs_human=True,
            )
        )

    if text:
        flagged_ranges = [(item["span"].start, item["span"].end) for item in findings]
        for fact in ledger.facts:
            if fact.type not in {"number", "percentage", "range", "date"}:
                continue
            if _source_state(ledger, fact) != "vague":
                continue
            if any(abs(start - fact.span.start) <= 48 for start, _ in flagged_ranges):
                continue
            findings.append(
                _finding(
                    "DH-FACT-SRC-001",
                    "P1",
                    fact,
                    "该事实只附有模糊归因，没有可定位来源。",
                    "补充可定位来源；无法定位时标注“待核实”。",
                    title="来源缺失或归因模糊",
                    needs_human=True,
                )
            )
    return findings


def _rule_span(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for fact in ledger.facts:
        span = fact.span
        quote = span.text.strip()
        if not quote:
            reason = "事实没有引用原文（span.text 为空）。"
        elif span.end <= span.start:
            reason = "span 是零长度，无法定位到原文。"
        elif not span.quote_hash:
            reason = "span 没有 quote_hash，无法校验引用是否漂移。"
        elif span.text != fact.text:
            reason = "span.text 与事实原文不一致，定位锚点不可信。"
        else:
            continue
        findings.append(
            _finding(
                "DH-FACT-SPAN-001",
                "P2",
                fact,
                reason,
                "重新抽取事实时保留原文切片、起止偏移和 quote_hash；无法定位的事实应丢弃或标记为待核实。",
                title="事实缺少可用定位锚点",
                span=span,
            )
        )
    return findings


_RULES = (
    ("DH-FACT-NUM-001", _rule_num),
    ("DH-FACT-DATE-001", _rule_date),
    ("DH-FACT-UNIT-001", _rule_unit),
    ("DH-FACT-NEG-001", _rule_neg),
    ("DH-FACT-SRC-001", _rule_src),
    ("DH-FACT-SPAN-001", _rule_span),
)

RULE_IDS = tuple(rule_id for rule_id, _ in _RULES)


def evaluate_ledger_rules(ledger: FactLedger, text: str | None = None) -> list[dict[str, Any]]:
    """Run all deterministic ledger rule families.

    ``text`` is optional for backwards compatibility. When omitted, the
    document path on the ledger is read when available; rules that need local
    context (baselines, metric keys, sentence scope) degrade safely when no
    text is available. Ledger-only findings are P1/P2 by construction.
    """
    document = _document_text(ledger, text)
    findings: list[dict[str, Any]] = []
    for _, rule in _RULES:
        findings.extend(rule(ledger, document))
    findings.sort(key=lambda item: (item["span"].start, item["rule_id"], item["fact_id"]))
    return findings
