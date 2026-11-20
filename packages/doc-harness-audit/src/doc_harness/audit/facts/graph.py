"""Build slot-complete protected facts from document blocks."""

from __future__ import annotations

import hashlib
import re
from decimal import Decimal
from pathlib import Path
from typing import cast

from doc_harness.contracts import (
    DocumentInfo,
    FactGraph,
    FactKind,
    Polarity,
    ProtectedFact,
    Span,
)

from ..ingest import extract
from ..ingest.blocks import build_block_map, quote_hash, table_shape
from .units import (
    MODAL_RANK,
    canonical_date,
    conditions,
    decimal_text,
    entity_from_context,
    metric_from_context,
    modality_cue,
    negation,
    negation_match,
    parse_number,
    source_from_context,
    space,
    unit_from_prefix,
)

_NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_NUMBER_RE = re.compile(rf"(?<![A-Za-z0-9_.])(?P<num>{_NUM})(?P<mag>万|亿)?")
_RANGE_RE = re.compile(
    rf"(?<![A-Za-z0-9_.])(?P<a>{_NUM})(?P<amag>万|亿)?\s*(?:-|–|—|~|～|至|到)\s*(?P<b>{_NUM})(?P<bmag>万|亿)?"
)
_DATE_PATTERNS = [
    re.compile(r"\d{4}\s*[-/年.]\s*(?:0?[1-9]|1[0-2])\s*[-/月.]\s*(?:0?[1-9]|[12]\d|3[01])\s*[日号]?"),
    re.compile(r"\d{4}\s*[-/]\s*(?:0?[1-9]|1[0-2])(?![0-9])(?![-/]\d)"),
    re.compile(r"\d{4}\s*年(?:\s*(?:0?[1-9]|1[0-2])\s*月)?"),
    re.compile(r"(?<!\d)(?:0?[1-9]|1[0-2])\s*月\s*(?:0?[1-9]|[12]\d|3[01])\s*[日号]"),
    re.compile(r"(?<!\d)\d{1,2}\s*月(?!\d)"),
    re.compile(r"(?:Q[1-4]|第?[一二三四1-4]\s*季度)", re.IGNORECASE),
]
_RELATIVE_DATE_RE = re.compile(
    r"今天|昨天|前天|明天|后天|本周|上周|下周|本月|上月|下月|今年|去年|明年|"
    r"本季度|上季度|下季度|近期|最近|目前|当前|未来|年底|年末|月底|月初|上半年|下半年|年内"
)
_SENTENCE_RE = re.compile(r"[^。！？!?；;\n]+[。！？!?；;]?")
_SKIP_SECTIONS = ("评论", "批注", "comments", "revision", "修订记录")
_SKIP_TYPES = {"heading", "code", "table", "table_row", "table_cell", "comment", "revision"}


def _sentence_spans(text: str) -> list[tuple[int, int, str]]:
    result: list[tuple[int, int, str]] = []
    for match in _SENTENCE_RE.finditer(text):
        raw = match.group(0)
        stripped = raw.strip()
        if not stripped:
            continue
        leading = len(raw) - len(raw.lstrip())
        start = match.start() + leading
        result.append((start, start + len(stripped), stripped))
    return result


def _fact_id(kind: str, normalized: str, block_id: str, start: int, end: int) -> str:
    raw = f"{kind}|{normalized}|{block_id}|{start}|{end}"
    return "PF-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _overlaps(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(start < e and end > s for s, e in spans)


def _span(
    block,
    sentence: str,
    local_start: int,
    local_end: int,
    start: int,
    end: int,
) -> Span:
    return Span(
        start=start,
        end=end,
        text=sentence[local_start:local_end],
        paragraph=block.paragraph_index,
        section=block.section_path[-1] if block.section_path else "",
        block_id=block.block_id,
        block_offset_start=start - block.start,
        block_offset_end=end - block.start,
        quote_hash=quote_hash(sentence[local_start:local_end]),
        section_path=list(block.section_path),
        table_cell=block.table_cell,
        span_quality="exact",
    )


def _number_fact(
    *,
    block,
    sentence: str,
    local_start: int,
    local_end: int,
    start: int,
    end: int,
    kind: FactKind,
    value: str,
    unit: str,
    dimension: str,
    context: str,
    source: str,
    metric: str,
    entity: str = "",
    modality_value: str = "",
    polarity_value: str = "positive",
    conditions_value: list[str] | None = None,
) -> ProtectedFact:
    normalized = f"{value} {unit}".strip() if unit else value
    return ProtectedFact(
        fact_id=_fact_id(kind, normalized, block.block_id, start, end),
        kind=kind,
        text=sentence[local_start:local_end],
        normalized=normalized,
        span=_span(block, sentence, local_start, local_end, start, end),
        section_path=list(block.section_path),
        context=context,
        entity=entity or (block.section_path[-1] if block.section_path else ""),
        metric=metric,
        value=value,
        unit=unit,
        dimension=dimension,
        polarity=cast(Polarity, polarity_value),
        modality=modality_value,
        conditions=conditions_value or [],
        source=source,
    )


def _extract_sentence(
    *,
    block,
    sentence: str,
    sentence_start: int,
    context: str,
    source: str,
) -> list[ProtectedFact]:
    facts: list[ProtectedFact] = []
    consumed: list[tuple[int, int]] = []
    if sentence.strip().startswith("<!--") and "-->" in sentence:
        return facts
    cue, cue_modality = modality_cue(sentence)
    negated, double = negation(sentence)
    polarity = "positive" if double else "negative" if negated else "positive"
    sentence_conditions = conditions(sentence)

    for pattern in _DATE_PATTERNS:
        for match in pattern.finditer(sentence):
            start, end = match.span()
            if _overlaps(start, end, consumed):
                continue
            value = canonical_date(match.group(0))
            metric, _ = metric_from_context(context, start)
            facts.append(
                ProtectedFact(
                    fact_id=_fact_id("date", value, block.block_id, sentence_start + start, sentence_start + end),
                    kind="date",
                    text=match.group(0),
                    normalized=value,
                    span=_span(block, sentence, start, end, sentence_start + start, sentence_start + end),
                    section_path=list(block.section_path),
                    context=context,
                    entity=entity_from_context(context, start),
                    metric=metric,
                    value=value,
                    time=value,
                    polarity=cast(Polarity, polarity),
                    modality=cue_modality,
                    conditions=sentence_conditions,
                    source=source,
                )
            )
            consumed.append((start, end))

    for match in _RELATIVE_DATE_RE.finditer(sentence):
        start, end = match.span()
        if _overlaps(start, end, consumed):
            continue
        raw = match.group(0)
        facts.append(
            ProtectedFact(
                fact_id=_fact_id(
                    "date", f"relative:{raw}", block.block_id, sentence_start + start, sentence_start + end
                ),
                kind="date",
                text=raw,
                normalized=f"relative:{raw}",
                span=_span(block, sentence, start, end, sentence_start + start, sentence_start + end),
                section_path=list(block.section_path),
                context=context,
                entity=block.section_path[-1] if block.section_path else "",
                value=f"relative:{raw}",
                time=f"relative:{raw}",
                source=source,
            )
        )
        consumed.append((start, end))

    for match in _RANGE_RE.finditer(sentence):
        start, end = match.span()
        if _overlaps(start, end, consumed):
            continue
        a_mag = match.group("amag") or match.group("bmag") or ""
        b_mag = match.group("bmag") or match.group("amag") or ""
        a = parse_number(match.group("a") + a_mag)
        b = parse_number(match.group("b") + b_mag)
        if a is None or b is None:
            continue
        unit, dimension, factor = unit_from_prefix(sentence[end:])
        magnitude = re.match(r"\s*(万|亿)", sentence[end:])
        if magnitude and dimension != "money":
            scale = Decimal("10000") if magnitude.group(1) == "万" else Decimal("100000000")
            a *= scale
            b *= scale
        if dimension == "money" and factor != 1:
            a *= factor
            b *= factor
        value = f"{decimal_text(a)}..{decimal_text(b)}"
        metric, _ = metric_from_context(context, start)
        facts.append(
            _number_fact(
                block=block,
                sentence=sentence,
                local_start=start,
                local_end=end,
                start=sentence_start + start,
                end=sentence_start + end,
                kind="range",
                value=value,
                unit=unit,
                dimension=dimension,
                context=context,
                source=source,
                metric=metric,
                entity=entity_from_context(context, start),
                modality_value=cue_modality,
                polarity_value=polarity,
                conditions_value=sentence_conditions,
            )
        )
        consumed.append((start, end))

    for match in _NUMBER_RE.finditer(sentence):
        start, end = match.span()
        if _overlaps(start, end, consumed):
            continue
        number = parse_number(match.group("num") + (match.group("mag") or ""))
        if number is None:
            continue
        raw_number = match.group("num") + (match.group("mag") or "")
        if raw_number.endswith(("万", "亿")) and sentence[end:].startswith("元"):
            unit, dimension = "CNY", "money"
            end += 1
        else:
            unit, dimension, factor = unit_from_prefix(sentence[end:])
            magnitude = re.match(r"\s*(万|亿)", sentence[end:])
            if magnitude and dimension != "money":
                scale = Decimal("10000") if magnitude.group(1) == "万" else Decimal("100000000")
                number *= scale
            if dimension == "money" and factor != 1 and not raw_number.endswith(("万", "亿")):
                number *= factor
        metric, _ = metric_from_context(context, start)
        if unit in {"%", "‰"}:
            value = decimal_text(number / (100 if unit == "%" else 1000))
            kind: FactKind = "percentage"
            dimension = "percent"
            unit = "%" if unit == "%" else "‰"
        else:
            value = decimal_text(number)
            kind = "number"
        facts.append(
            _number_fact(
                block=block,
                sentence=sentence,
                local_start=start,
                local_end=end,
                start=sentence_start + start,
                end=sentence_start + end,
                kind=kind,
                value=value,
                unit=unit,
                dimension=dimension,
                context=context,
                source=source,
                metric=metric,
                entity=entity_from_context(context, start),
                modality_value=cue_modality,
                polarity_value=polarity,
                conditions_value=sentence_conditions,
            )
        )
        consumed.append((start, end))

    if cue:
        cue_match = re.search(re.escape(cue), sentence)
        if cue_match:
            start, end = cue_match.span()
            facts.append(
                ProtectedFact(
                    fact_id=_fact_id(
                        "modality",
                        f"{cue_modality}:{context}",
                        block.block_id,
                        sentence_start + start,
                        sentence_start + end,
                    ),
                    kind="modality",
                    text=cue_match.group(0),
                    normalized=f"{cue_modality}:{context}",
                    span=_span(block, sentence, start, end, sentence_start + start, sentence_start + end),
                    section_path=list(block.section_path),
                    context=context,
                    entity=block.section_path[-1] if block.section_path else "",
                    value=cue_modality,
                    modality=cue_modality,
                    source=source,
                )
            )

    if negated:
        neg_match = negation_match(sentence)
        if neg_match is None:
            return facts
        start, end = neg_match.span()
        facts.append(
            ProtectedFact(
                fact_id=_fact_id("negation", sentence, block.block_id, sentence_start + start, sentence_start + end),
                kind="negation",
                text=sentence[start:end] if neg_match else "",
                normalized=f"negation:{sentence}",
                span=_span(block, sentence, start, end, sentence_start + start, sentence_start + end),
                section_path=list(block.section_path),
                context=context,
                entity=block.section_path[-1] if block.section_path else "",
                value=f"negation:{sentence}",
                polarity="positive" if double else "negative",
                source=source,
            )
        )

    for condition in conditions(sentence):
        start = sentence.find(condition)
        if start < 0:
            continue
        end = start + len(condition)
        facts.append(
            ProtectedFact(
                fact_id=_fact_id("condition", condition, block.block_id, sentence_start + start, sentence_start + end),
                kind="condition",
                text=condition,
                normalized=condition,
                span=_span(block, sentence, start, end, sentence_start + start, sentence_start + end),
                section_path=list(block.section_path),
                context=context,
                entity=block.section_path[-1] if block.section_path else "",
                value=condition,
                conditions=[condition],
                source=source,
            )
        )

    if source:
        start = 0
        end = len(sentence)
        facts.append(
            ProtectedFact(
                fact_id=_fact_id("source", source, block.block_id, sentence_start, sentence_start + len(sentence)),
                kind="source",
                text=sentence,
                normalized=source,
                span=_span(block, sentence, start, end, sentence_start, sentence_start + end),
                section_path=list(block.section_path),
                context=context,
                entity=block.section_path[-1] if block.section_path else "",
                value=source,
                source=source,
            )
        )
    return facts


def build_fact_graph(
    path: str | Path,
    *,
    text: str | None = None,
    blocks: list[dict] | None = None,
) -> FactGraph:
    path = Path(path)
    if text is None:
        text, extracted_blocks = extract(path)
        blocks = blocks or extracted_blocks
    elif blocks is None:
        _, blocks = extract(path)
    block_map = build_block_map(text, blocks)
    facts: list[ProtectedFact] = []
    for block in block_map.blocks:
        if not block.anchored or block.type in _SKIP_TYPES:
            continue
        section_text = " ".join(block.section_path).lower()
        if any(cue in section_text for cue in _SKIP_SECTIONS):
            continue
        block_text = re.sub(
            r"<!--.*?-->",
            lambda match: " " * len(match.group(0)),
            block.text,
            flags=re.S,
        )
        for local_start, _local_end, sentence in _sentence_spans(block_text):
            context = space(sentence)
            source = source_from_context(context)
            facts.extend(
                _extract_sentence(
                    block=block,
                    sentence=sentence,
                    sentence_start=block.start + local_start,
                    context=context,
                    source=source,
                )
            )
    facts.sort(key=lambda fact: (fact.span.start, fact.span.end, fact.kind, fact.fact_id))
    graph_id = (
        "FG-"
        + hashlib.sha256(
            "|".join([hashlib.sha256(text.encode("utf-8")).hexdigest(), *(fact.fact_id for fact in facts)]).encode(
                "utf-8"
            )
        ).hexdigest()[:16]
    )
    table_rows, table_cells = table_shape(block_map.blocks)
    if table_rows:
        table_limitation = (
            "table content is not extracted: "
            f"{table_rows} table row(s) with {table_cells} cell(s) were skipped, "
            "so a clean report does not mean tables were audited"
        )
    else:
        table_limitation = (
            "table content is not extracted: table rows and cells never become facts, "
            "so a clean report does not mean tables were audited"
        )
    return FactGraph(
        graph_id=graph_id,
        document=DocumentInfo(
            path=str(path),
            sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            chars=len(text),
        ),
        facts=facts,
        limitations=[
            "protected facts are extracted from surface clauses; coreference and implicit facts are not resolved",
            "entity is the section title and metric is a nearby metric cue; full entity/metric alignment is not inferred",
            "numeric facts without a recognized unit are compared by value only",
            "source locators are sentence-local; cross-section references may be missed",
            table_limitation,
        ],
    )


def equivalent(left: ProtectedFact, right: ProtectedFact) -> bool:
    if left.kind != right.kind or left.source != right.source:
        return False
    if left.entity != right.entity:
        return False
    if left.metric != right.metric:
        return False
    if left.modality != right.modality:
        return False
    if left.polarity != right.polarity or left.conditions != right.conditions:
        return False
    if left.kind in {"number", "percentage"}:
        if left.dimension != right.dimension:
            return False
        a = parse_number(left.value)
        b = parse_number(right.value)
        if a is None or b is None:
            return left.value == right.value
        if left.dimension != "percent":
            if left.unit != right.unit and left.dimension not in {"time", "data"}:
                return False
            if left.dimension in {"time", "data"}:
                _, _, factor_a = unit_from_prefix(left.unit)
                _, _, factor_b = unit_from_prefix(right.unit)
                a *= factor_a
                b *= factor_b
        return abs(a - b) <= max(abs(a), abs(b), Decimal(1)) * Decimal("1e-9")
    if left.kind == "range":
        if left.dimension != right.dimension:
            return False
        if left.unit != right.unit and left.dimension not in {"time", "data"}:
            return False
        left_parts = left.value.split("..", 1)
        right_parts = right.value.split("..", 1)
        if len(left_parts) != 2 or len(right_parts) != 2:
            return False
        _, _, factor_left = unit_from_prefix(left.unit)
        _, _, factor_right = unit_from_prefix(right.unit)
        try:
            left_values = [parse_number(part) for part in left_parts]
            right_values = [parse_number(part) for part in right_parts]
        except ValueError:
            return False
        if any(value is None for value in left_values + right_values):
            return False
        left_scaled = [value * factor_left for value in left_values if value is not None]
        right_scaled = [value * factor_right for value in right_values if value is not None]
        return left_scaled == right_scaled
    if left.kind == "date":
        return left.value == right.value
    if left.kind == "negation":
        return left.value == right.value and left.context == right.context
    if left.kind == "modality":
        if left.context != right.context:
            return False
        return MODAL_RANK.get(left.modality) == MODAL_RANK.get(right.modality)
    if left.kind == "condition":
        return left.value == right.value and left.context == right.context
    return left.value == right.value
