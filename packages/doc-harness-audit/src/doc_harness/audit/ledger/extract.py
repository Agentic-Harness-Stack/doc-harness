"""Deterministic ledger-lite extraction.

Records explicit numbers, dates, units, percentages, ranges, negation,
modality, conditions, and sources. It never decides whether a statement is
true, calls an LLM, or uses the network.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from doc_harness.contracts import DocumentInfo, Fact, FactLedger, FactType, Source, SourceKind, Span

from ..ingest import extract

_NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_NUM_RE = re.compile(rf"(?<![A-Za-z0-9_.])({_NUM})(万|亿)?")
_RANGE_RE = re.compile(
    rf"(?P<a>{_NUM})\s*(?:-|–|—|~|～|至|到)\s*(?P<b>{_NUM})\s*(?P<unit>[A-Za-z%％/·]+|[\u4e00-\u9fff]{{1,6}})?"
)
_DATE_RES = [
    re.compile(r"\d{4}\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2}\s*[日号]?"),
    re.compile(r"\d{4}\s*[-/]\s*\d{1,2}(?![-/]\d)"),
    re.compile(r"\d{4}\s*年(?:\s*\d{1,2}\s*月)?"),
    re.compile(r"(?<!\d)\d{1,2}\s*月\s*\d{1,2}\s*[日号]"),
    re.compile(r"(?<!\d)\d{1,2}\s*月(?!\d)"),
    re.compile(r"(?:Q[1-4]|第?[一二三四1-4]\s*季度)", re.IGNORECASE),
]
_RELATIVE_DATE_RE = re.compile(
    r"今天|昨天|前天|明天|后天|本周|上周|下周|本月|上月|下月|今年|去年|明年|"
    r"本季度|上季度|下季度|近期|最近|目前|当前|未来|年底|年末|月底|月初|上半年|下半年|年内"
)
_UNIT_TOKENS = [
    "万人次",
    "平方毫米",
    "平方厘米",
    "立方厘米",
    "平方纳米",
    "人次",
    "次/分钟",
    "次/秒",
    "平方米",
    "立方米",
    "毫米",
    "厘米",
    "纳米",
    "毫秒",
    "个月",
    "倍",
    "晚",
    "请求/分钟",
    "请求/秒",
    "摄氏度",
    "百分点",
    "Mbps",
    "Gbps",
    "Kbps",
    "QPS",
    "TPS",
    "bpm",
    "万元",
    "亿元",
    "美元",
    "分钟",
    "小时",
    "公里",
    "千米",
    "KB",
    "MB",
    "GB",
    "TB",
    "ms",
    "min",
    "kg",
    "℃",
    "元",
    "个",
    "人",
    "台",
    "次",
    "项",
    "条",
    "家",
    "米",
    "B",
    "s",
    "h",
    "天",
    "周",
    "月",
    "年",
    "秒",
    "g",
    "%",
    "％",
    "‰",
]
_UNIT_RIGHT = r"(?![A-Za-z])"
_UNIT_RE = re.compile(
    r"(?:" + "|".join(re.escape(token) for token in sorted(_UNIT_TOKENS, key=len, reverse=True)) + r")" + _UNIT_RIGHT
)
_NEG_RE = re.compile(
    r"不禁止|不推荐|非必须|并非不重要|不是没有问题|不能不说|不得不|不能不|无不|未尝不|不可不|没有不|未必不|"
    r"并非|不是|尚未|未能|未|没有|不得|不能|不会|不应|不支持|不允许|禁止|无需|无须|不再|"
    r"不可|不需要|不应该|不用"
)
_NEG_DOUBLE_RE = re.compile(r"并非不|不是没有|不能不说|不得不|不能不|无不|未尝不|不可不|没有不|未必不")
_MODAL_RE = re.compile(
    r"不是必须|不太推荐|没有推荐|不推荐|非必须|不禁止|不得不|不建议|不需要|不应该|不可|不得|禁止|不允许|无需|无须|不必|不用|"
    r"(?<!不是)(?<!不太)(?<!没有)(?<![不非未无没])(?:必须|必需|应当|应该|需要|建议|推荐|可以|允许|可能|预计|有望|或将|计划)|"
    r"(?<![\u4e00-\u9fff])(?:宜|可|须|拟)(?!家|知|靠|见|行|能)"
)
_COND_RE = re.compile(
    r"(?:如果|若|除非|一旦)[^，。；\n]{1,60}|当[^，。；\n]{1,30}时|"
    r"在[^，。；\n]{1,30}情况下|前提是[^，。；\n]{1,40}"
)
_URL_RE = re.compile(r"https?://[^\s)）\]】，。；]+")
_CITATION_RE = re.compile(r"\[\d{1,3}\]|［\d{1,3}］")
_SOURCE_LABEL_RE = re.compile(r"(?:数据来源|资料来源|来源|参考|引自)\s*[:：]\s*([^\n。；]{1,80})")
_ATTRIBUTION_RE = re.compile(r"(?:据|根据|依据)\s*([^，。；\n]{1,40}?)(?:显示|报告|数据|统计|预测|披露|指出)")
_VAGUE_SOURCE_RE = re.compile(
    r"内部数据|相关报告|行业报告|权威机构|某机构|业内人士|公开资料|相关研究|有关方面|"
    r"据悉|据了解|数据显示|研究表明|报告显示"
)
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
_SENTENCE_BREAKS = "。；\n!?！？"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _fact_id(fact_type: str, normalized: str, start: int, end: int, text: str) -> str:
    raw = f"{fact_type}|{normalized}|{start}|{end}|{text}"
    return "F-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _make_span(text: str, start: int, end: int, section: str, section_path: list[str]) -> Span:
    paragraph = text.count("\n\n", 0, start) + 1
    quote = text[start:end]
    return Span(
        start=start,
        end=end,
        text=quote,
        paragraph=paragraph,
        section=section,
        quote_hash=hashlib.sha256(quote.encode("utf-8")).hexdigest()[:16],
        section_path=section_path,
        span_quality="degraded",
    )


def _sentence_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    left = max(text.rfind(ch, 0, start) for ch in _SENTENCE_BREAKS) + 1
    right_candidates = [text.find(ch, end) for ch in _SENTENCE_BREAKS]
    right_candidates = [pos for pos in right_candidates if pos >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return left, right


def _source_from_sentence(text: str, start: int, end: int) -> Source:
    left, right = _sentence_bounds(text, start, end)
    sentence = text[left:right]
    url = _URL_RE.search(sentence)
    if url:
        return Source(kind="url", locator=url.group(0))
    citation = _CITATION_RE.search(sentence)
    if citation:
        return Source(kind="citation", locator=citation.group(0))
    label = _SOURCE_LABEL_RE.search(sentence)
    if label:
        locator = label.group(1).strip()
        if locator and not _VAGUE_SOURCE_RE.fullmatch(locator):
            return Source(kind="document", locator=locator)
        return Source(kind="vague", locator=locator)
    attribution = _ATTRIBUTION_RE.search(sentence)
    if attribution:
        locator = attribution.group(1).strip("《》 ")
        return Source(kind="document" if locator else "attribution", locator=locator)
    vague = _VAGUE_SOURCE_RE.search(sentence)
    if vague:
        return Source(kind="vague", locator="", note="unlocatable attribution")
    return Source()


def _source_fact(
    text: str, start: int, end: int, locator: str, kind: SourceKind, section: str, path: list[str]
) -> Fact:
    normalized = f"{kind}:{locator}" if locator else f"vague:{text[start:end]}"
    return Fact(
        fact_id=_fact_id("source", normalized, start, end, text[start:end]),
        type="source",
        text=text[start:end],
        normalized=normalized,
        span=_make_span(text, start, end, section, path),
        source=Source(kind=kind, locator=locator),
        note="source mention; locator may need a human check" if kind == "vague" else "",
    )


def _canonical_date(raw: str) -> str:
    value = (
        raw.strip()
        .replace("年", "-")
        .replace("月", "-")
        .replace("日", "")
        .replace("号", "")
        .replace("/", "-")
        .replace(".", "-")
    )
    value = re.sub(r"\s+", "", value)
    stripped = value.strip("-")
    if re.fullmatch(r"\d{1,2}", stripped) and "月" in raw:
        return f"M{int(stripped):02d}"
    return stripped


def _extract_dates(text: str, section: str, path: list[str]) -> tuple[list[Fact], list[tuple[int, int]]]:
    facts: list[Fact] = []
    consumed: list[tuple[int, int]] = []
    for pattern in _DATE_RES:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < e and end > s for s, e in consumed):
                continue
            raw = match.group(0)
            ambiguous = "Q" in raw.upper() or "季度" in raw or ("月" in raw and "年" not in raw and "日" not in raw)
            normalized = _canonical_date(raw)
            note = "ambiguous date: missing year or precise day" if ambiguous else ""
            facts.append(
                Fact(
                    fact_id=_fact_id("date", normalized, start, end, raw),
                    type="date",
                    text=raw,
                    normalized=normalized,
                    span=_make_span(text, start, end, section, path),
                    source=_source_from_sentence(text, start, end),
                    note=note,
                )
            )
            consumed.append((start, end))
    for match in _RELATIVE_DATE_RE.finditer(text):
        start, end = match.span()
        if any(start < e and end > s for s, e in consumed):
            continue
        raw = match.group(0)
        facts.append(
            Fact(
                fact_id=_fact_id("date", f"relative:{raw}", start, end, raw),
                type="date",
                text=raw,
                normalized=f"relative:{raw}",
                span=_make_span(text, start, end, section, path),
                source=_source_from_sentence(text, start, end),
                note="ambiguous relative date",
            )
        )
        consumed.append((start, end))
    return facts, consumed


def _extract_numbers(text: str, section: str, path: list[str], consumed: list[tuple[int, int]]) -> list[Fact]:
    facts: list[Fact] = []
    for match in _RANGE_RE.finditer(text):
        start, end = match.span()
        if any(start < e and end > s for s, e in consumed):
            continue
        unit = (match.group("unit") or "").strip()
        normalized = f"{match.group('a')}-{match.group('b')}{(' ' + unit) if unit else ''}"
        facts.append(
            Fact(
                fact_id=_fact_id("range", normalized, start, end, match.group(0)),
                type="range",
                text=match.group(0),
                normalized=normalized,
                span=_make_span(text, start, end, section, path),
                source=_source_from_sentence(text, start, end),
                note="range endpoint semantics need a human check" if unit else "",
            )
        )
        consumed.append((start, end))
        if unit:
            facts.append(_unit_fact(text, match.end() - len(unit), match.end(), unit, section, path))
    for match in _NUM_RE.finditer(text):
        start, end = match.span()
        if any(start < e and end > s for s, e in consumed):
            continue
        raw = match.group(0)
        tail = text[end : min(len(text), end + 12)]
        unit_match = _UNIT_RE.match(tail.lstrip())
        unit = unit_match.group(0) if unit_match else ""
        unit_start = end + len(tail) - len(tail.lstrip())
        unit_end = unit_start + len(unit)
        if unit and (unit, text[unit_end : unit_end + 1]) in {("元", "素"), ("次", "品"), ("年", "级")}:
            unit = ""
            unit_end = unit_start
        if unit in {"%", "％", "‰"}:
            fact_type = cast(FactType, "percentage")
            normalized = f"{raw}{unit or '%'}"
        else:
            fact_type = cast(FactType, "number")
            normalized = f"{raw} {unit}".strip()
        span_end = unit_end if unit else end
        facts.append(
            Fact(
                fact_id=_fact_id(fact_type, normalized, start, span_end, text[start:span_end]),
                type=fact_type,
                text=text[start:span_end],
                normalized=normalized,
                span=_make_span(text, start, span_end, section, path),
                source=_source_from_sentence(text, start, span_end),
            )
        )
        consumed.append((start, span_end))
        if unit:
            facts.append(_unit_fact(text, unit_start, unit_end, unit, section, path))
    return facts


def _unit_fact(text: str, start: int, end: int, unit: str, section: str, path: list[str]) -> Fact:
    return Fact(
        fact_id=_fact_id("unit", unit, start, end, text[start:end]),
        type="unit",
        text=text[start:end],
        normalized=unit,
        span=_make_span(text, start, end, section, path),
        source=_source_from_sentence(text, start, end),
    )


def _extract_markers(text: str, section: str, path: list[str]) -> list[Fact]:
    facts: list[Fact] = []
    patterns: list[tuple[str, re.Pattern[str], str]] = [
        ("negation", _NEG_RE, "negation"),
        ("modality", _MODAL_RE, "modality"),
        ("condition", _COND_RE, "condition"),
    ]
    for fact_type, pattern, label in patterns:
        for match in pattern.finditer(text):
            start, end = match.span()
            raw = match.group(0)
            note = ""
            if fact_type == "negation" and _NEG_DOUBLE_RE.search(raw):
                note = "double negation: scope needs a human check"
            if fact_type == "condition":
                note = "condition attachment needs a human check"
            left, right = _sentence_bounds(text, start, end)
            context = re.sub(r"\s+", " ", text[left:right]).strip()
            facts.append(
                Fact(
                    fact_id=_fact_id(fact_type, f"{label}:{raw}", start, end, raw),
                    type=cast(FactType, fact_type),
                    text=raw,
                    normalized=f"{label}:{raw}",
                    span=_make_span(text, start, end, section, path),
                    source=_source_from_sentence(text, start, end),
                    note=note,
                    context=context,
                )
            )
    return facts


def _extract_sources(text: str, section: str, path: list[str]) -> list[Fact]:
    facts: list[Fact] = []
    seen: set[tuple[int, int]] = set()
    for match in _URL_RE.finditer(text):
        seen.add(match.span())
        facts.append(_source_fact(text, match.start(), match.end(), match.group(0), "url", section, path))
    for match in _CITATION_RE.finditer(text):
        seen.add(match.span())
        facts.append(_source_fact(text, match.start(), match.end(), match.group(0), "citation", section, path))
    for match in _SOURCE_LABEL_RE.finditer(text):
        start, end = match.span()
        locator = match.group(1).strip()
        kind: SourceKind = "vague" if not locator or _VAGUE_SOURCE_RE.search(locator) else "document"
        facts.append(_source_fact(text, start, end, locator, kind, section, path))
    for match in _ATTRIBUTION_RE.finditer(text):
        start, end = match.span()
        locator = match.group(1).strip("《》 ")
        kind = cast(SourceKind, "attribution" if locator else "vague")
        facts.append(_source_fact(text, start, end, locator, kind, section, path))
    for match in _VAGUE_SOURCE_RE.finditer(text):
        if any(start < e and end > s for s, e in seen):
            continue
        facts.append(_source_fact(text, match.start(), match.end(), "", "vague", section, path))
    return facts


def _sections(text: str) -> list[tuple[int, str]]:
    return [(match.start(), match.group(1).strip()) for match in _HEADING_RE.finditer(text)]


def _section_at(headings: list[tuple[int, str]], offset: int) -> tuple[str, list[str]]:
    path: list[str] = []
    for position, title in headings:
        if position > offset:
            break
        path.append(title)
    return (path[-1] if path else "", path)


def build_ledger(path: str | Path, *, text: str | None = None, blocks: list[dict] | None = None) -> FactLedger:
    path = Path(path)
    if text is None:
        text, blocks = extract(path)
    blocks = blocks or []
    headings = _sections(text)
    facts: list[Fact] = []

    date_facts, consumed = _extract_dates(text, "", [])
    for fact in date_facts:
        section, section_path = _section_at(headings, fact.span.start)
        fact.span.section = section
        fact.span.section_path = section_path
        facts.append(fact)
    for fact in _extract_numbers(text, "", [], consumed):
        section, section_path = _section_at(headings, fact.span.start)
        fact.span.section = section
        fact.span.section_path = section_path
        facts.append(fact)
    for fact in _extract_markers(text, "", []):
        section, section_path = _section_at(headings, fact.span.start)
        fact.span.section = section
        fact.span.section_path = section_path
        facts.append(fact)
    for fact in _extract_sources(text, "", []):
        section, section_path = _section_at(headings, fact.span.start)
        fact.span.section = section
        fact.span.section_path = section_path
        facts.append(fact)

    facts.sort(key=lambda fact: (fact.span.start, fact.span.end, fact.type))
    counts: dict[str, int] = dict(sorted(Counter(fact.type for fact in facts).items()))
    return FactLedger(
        ledger_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat(),
        document=DocumentInfo(
            path=str(path),
            title=_title(text, path.stem),
            genre="unknown",
            sha256=_sha(text),
            chars=len(text),
            language="zh-CN",
        ),
        facts=facts,
        counts=counts,
        limitations=[
            "ledger-lite records explicit mentions only; it does not verify truth, freshness, or source quality.",
            "Numbers, dates, units, percentages, ranges, negation, modality, conditions, and sources are extracted heuristically.",
            "Source attachment is sentence-local; cross-section references and implicit citations may be missed.",
        ],
    )


def _title(text: str, fallback: str) -> str:
    heading = _HEADING_RE.search(text)
    return heading.group(1).strip() if heading else fallback


def render_ledger_markdown(ledger: FactLedger | dict[str, Any]) -> str:
    data = ledger.to_dict() if isinstance(ledger, FactLedger) else ledger
    doc = data["document"]
    lines = [
        f"# 事实账本：{doc.get('title') or doc['path']}",
        "",
        f"- Ledger ID：`{data['ledger_id']}`",
        f"- 文档：`{doc['path']}`",
        f"- 字符数：{doc.get('chars', 0)}；SHA256：`{doc.get('sha256', '')[:16]}…`",
        f"- 事实数：{len(data.get('facts', []))}",
        f"- 类型计数：{', '.join(f'{k}={v}' for k, v in data.get('counts', {}).items())}",
        "",
        "| ID | 类型 | 原文 | 规范化 | 位置 | 来源 | 保护 | 备注 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for fact in data.get("facts", []):
        span = fact["span"]
        source = fact.get("source", {})
        source_text = f"{source.get('kind', 'none')}:{source.get('locator', '')}"
        lines.append(
            "| {id} | {type} | {text} | {norm} | {start}-{end} | {source} | {protected} | {note} |".format(
                id=fact["fact_id"],
                type=fact["type"],
                text=str(fact["text"]).replace("|", "\\|").replace("\n", " "),
                norm=str(fact["normalized"]).replace("|", "\\|"),
                start=span["start"],
                end=span["end"],
                source=source_text.replace("|", "\\|"),
                protected="是" if fact.get("protected", True) else "否",
                note=str(fact.get("note", "")).replace("|", "\\|"),
            )
        )
    lines += ["", "## 限制", ""]
    lines += [f"- {item}" for item in data.get("limitations", [])]
    lines += ["", "本账本只记录文档明确说了什么，不判断事实真伪。", ""]
    return "\n".join(lines)


def write_ledger(
    ledger: FactLedger | dict[str, Any], out_json: str | Path | None = None, out_md: str | Path | None = None
) -> None:
    import json

    data = ledger.to_dict() if isinstance(ledger, FactLedger) else ledger
    if out_json:
        Path(out_json).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if out_md:
        Path(out_md).write_text(render_ledger_markdown(data), encoding="utf-8")
