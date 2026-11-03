"""Protected-fact drift between a source document and its rewrite.

Compares explicit numbers, percentages, dates, units, ranges, negations,
modalities, conditions, and sources, plus roadmap owner/dependency/acceptance/
stop markers. It never verifies truth, calls an LLM, uses the network, or
writes either input file.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from doc_harness.contracts import Fact, FactLedger, Span
from doc_harness.contracts.common import Severity

from .ingest import extract
from .ledger import build_ledger

SCHEMA_VERSION = "1.0.0"
_PROTECTED = ("number", "percentage", "date", "range", "unit", "negation", "modality", "condition", "source")
_QUANTITATIVE = ("number", "percentage", "range")
_SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "info": 3}
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
_ROADMAP_HEADING_RE = re.compile(r"路线图|路线|计划|里程碑|阶段|排期|roadmap|plan", re.IGNORECASE)
_NUMBER_SIGNATURE_RE = re.compile(r"^[0-9][0-9.]*")
_RANGE_SIGNATURE_RE = re.compile(r"^([0-9][0-9.]*)\s*(?:-|–|—|~|～|至|到)\s*([0-9][0-9.]*)")
_UNIT_SYNONYMS = (("毫秒", "ms"), ("分钟", "min"), ("小时", "h"), ("周", "wk"), ("秒", "s"), ("天", "d"), ("年", "y"))
_MARKER_SYNONYMS = {
    "relative:目前": "relative:当前",
    "relative:最近": "relative:近期",
    "negation:尚未": "negation:未",
    "negation:未能": "negation:未",
    "negation:无须": "negation:无需",
    "modality:应当": "modality:应该",
}
_ROADMAP_MARKERS = (
    ("owner", "负责人", re.compile(r"负责人|责任人|主责|牵头|负责团队|负责部门|\bowner\b", re.IGNORECASE)),
    ("dependency", "前置依赖", re.compile(r"前置依赖|前置条件|先决条件|依赖项|依赖|blocked by|depends on", re.I)),
    (
        "acceptance",
        "验收标准",
        re.compile(r"验收标准|通过标准|完成标准|退出标准|准入门控|门控|验收|\bgate\b", re.I),
    ),
    ("stop", "停止/回退条件", re.compile(r"停止条件|中止条件|终止条件|回退条件|回滚条件|回滚|熔断|止损|不达标", re.I)),
)
_VAGUE_SOURCE_WORDS = [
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
]
_TYPE_LABELS = {
    "number": "数值",
    "percentage": "百分比",
    "date": "日期",
    "range": "区间",
    "unit": "单位",
    "negation": "否定",
    "modality": "情态",
    "condition": "条件",
    "source": "来源",
}


@dataclass(frozen=True)
class DiffItem:
    """One drift finding with anchors from both documents when available."""

    kind: str
    fact_type: str
    severity: Severity
    title: str
    why: str
    source_span: Span | None = None
    rewrite_span: Span | None = None
    source_text: str = ""
    rewrite_text: str = ""
    count: int = 1

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source_span"] = _span_dict(self.source_span)
        data["rewrite_span"] = _span_dict(self.rewrite_span)
        return data


@dataclass(frozen=True)
class DiffReport:
    """Deterministic diff result. Hard drift means P0/P1 items are present."""

    source: dict[str, Any]
    rewrite: dict[str, Any]
    hard_drift: list[DiffItem] = field(default_factory=list)
    warnings: list[DiffItem] = field(default_factory=list)
    counts: dict[str, Any] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION

    @property
    def has_hard_drift(self) -> bool:
        return bool(self.hard_drift)

    def to_dict(self) -> dict[str, Any]:
        p0 = sum(1 for item in self.hard_drift if item.severity == "P0")
        p1 = sum(1 for item in self.hard_drift if item.severity == "P1")
        return {
            "schema_version": self.schema_version,
            "mode": "deterministic",
            "source": self.source,
            "rewrite": self.rewrite,
            "verdict": {
                "status": "drift" if self.hard_drift else "clean",
                "hard_drift": bool(self.hard_drift),
                "p0": p0,
                "p1": p1,
                "warnings": len(self.warnings),
            },
            "hard_drift": [item.to_dict() for item in self.hard_drift],
            "warnings": [item.to_dict() for item in self.warnings],
            "counts": self.counts,
            "limitations": self.limitations,
        }


@dataclass(frozen=True)
class _Section:
    start: int
    heading_end: int
    body_start: int
    body_end: int
    path: list[str]


def _span_dict(span: Span | None) -> dict[str, Any] | None:
    return None if span is None else span.model_dump(mode="json", exclude_none=False)


def _make_span(text: str, start: int, end: int, path: list[str]) -> Span:
    quote = text[start:end]
    return Span(
        start=start,
        end=end,
        text=quote,
        paragraph=text.count("\n\n", 0, start) + 1,
        section=path[-1] if path else "",
        quote_hash=hashlib.sha256(quote.encode("utf-8")).hexdigest()[:16],
        section_path=list(path),
        span_quality="degraded",
    )


def _canonical_date(value: str) -> str:
    if value in _MARKER_SYNONYMS:
        return _MARKER_SYNONYMS[value]
    return "-".join(str(int(part)) if part.isdigit() else part for part in value.split("-"))


def _canonical_quantity(value: str) -> str:
    value = re.sub(r"\s+", " ", value.replace(",", "").replace("％", "%")).strip()
    for chinese, latin in _UNIT_SYNONYMS:
        if value.endswith(chinese):
            return value[: -len(chinese)] + latin
    return value


def _fact_key(fact: Fact) -> str:
    value = re.sub(r"\s+", " ", fact.normalized).strip()
    if fact.type == "date":
        return _canonical_date(value)
    if fact.type in {"number", "percentage", "range", "unit"}:
        return _canonical_quantity(value)
    return _MARKER_SYNONYMS.get(value, value)


def _signature(fact_type: str, key: str) -> str:
    if fact_type == "range":
        match = _RANGE_SIGNATURE_RE.match(key)
        if match:
            return f"{match.group(1)}-{match.group(2)}"
    match = _NUMBER_SIGNATURE_RE.match(key)
    return match.group(0) if match else ""


def _index(ledger: FactLedger) -> dict[str, dict[str, Fact]]:
    index: dict[str, dict[str, Fact]] = {name: {} for name in _PROTECTED}
    for fact in ledger.facts:
        if fact.type in index:
            index[fact.type].setdefault(_fact_key(fact), fact)
    return index


def _counter(ledger: FactLedger) -> Counter[tuple[str, str]]:
    return Counter((fact.type, _fact_key(fact)) for fact in ledger.facts if fact.type in _PROTECTED)


def _facts(
    counter: Counter[tuple[str, str]], index: dict[str, dict[str, Fact]], fact_type: str
) -> list[tuple[Fact, int]]:
    selected = Counter({key: value for key, value in counter.items() if key[0] == fact_type})
    return [(index[fact_type][key], count) for (_, key), count in sorted(selected.items()) if key in index[fact_type]]


def _is_vague_source(fact: Fact) -> bool:
    if fact.source.kind == "vague":
        return True
    if fact.source.kind in {"attribution", "document", "inline"}:
        locator = fact.source.locator.strip()
        return not locator or any(word in locator for word in _VAGUE_SOURCE_WORDS)
    return False


def _lost_or_added(direction: str, fact_type: str, fact: Fact, count: int, severity: Severity) -> DiffItem:
    label = _TYPE_LABELS[fact_type]
    if direction == "lost":
        title = f"改写丢失{label}"
        why = f"原文中的{label}“{fact.text}”在改写稿中没有对应项（×{count}）。"
    else:
        title = f"改写新增{label}"
        why = f"改写稿新增了原文没有的{label}“{fact.text}”（×{count}）；请确认不是臆造。"
    return DiffItem(
        kind=f"fact_{direction}",
        fact_type=fact_type,
        severity=severity,
        title=title,
        why=why,
        source_span=fact.span if direction == "lost" else None,
        rewrite_span=fact.span if direction == "added" else None,
        source_text=fact.text if direction == "lost" else "",
        rewrite_text=fact.text if direction == "added" else "",
        count=count,
    )


def _compare_quantitative(
    missing: Counter[tuple[str, str]],
    added: Counter[tuple[str, str]],
    source_index: dict[str, dict[str, Fact]],
    rewrite_index: dict[str, dict[str, Fact]],
    items: list[DiffItem],
) -> set[str]:
    texts: set[str] = set()
    for fact_type in _QUANTITATIVE:
        added_by_signature: dict[str, list[tuple[Fact, int]]] = defaultdict(list)
        for fact, count in _facts(added, rewrite_index, fact_type):
            added_by_signature[_signature(fact_type, _fact_key(fact))].append((fact, count))
        for fact, count in _facts(missing, source_index, fact_type):
            bucket = added_by_signature.get(_signature(fact_type, _fact_key(fact)))
            if not bucket:
                items.append(_lost_or_added("lost", fact_type, fact, count, "P0"))
                continue
            other, other_count = bucket.pop(0)
            same = min(count, other_count)
            items.append(
                DiffItem(
                    kind="unit_mismatch",
                    fact_type=fact_type,
                    severity="P0",
                    title=f"{_TYPE_LABELS[fact_type]}单位/写法不一致",
                    why=f"原文“{fact.text}”在改写稿中变为“{other.text}”；数值相同但单位或写法不同，可能漂移。",
                    source_span=fact.span,
                    rewrite_span=other.span,
                    source_text=fact.text,
                    rewrite_text=other.text,
                    count=same,
                )
            )
            texts.update((fact.text, other.text))
            if count > same:
                items.append(_lost_or_added("lost", fact_type, fact, count - same, "P0"))
            if other_count > same:
                items.append(_lost_or_added("added", fact_type, other, other_count - same, "P1"))
        for bucket in added_by_signature.values():
            for fact, count in bucket:
                items.append(_lost_or_added("added", fact_type, fact, count, "P1"))
    return texts


def _compare_facts(source: FactLedger, rewrite: FactLedger) -> list[DiffItem]:
    source_index, rewrite_index = _index(source), _index(rewrite)
    missing = _counter(source) - _counter(rewrite)
    added = _counter(rewrite) - _counter(source)
    items: list[DiffItem] = []
    quantitative_texts = _compare_quantitative(missing, added, source_index, rewrite_index, items)

    for direction, counter, index in (("lost", missing, source_index), ("added", added, rewrite_index)):
        for fact, count in _facts(counter, index, "unit"):
            if not any(fact.text in text for text in quantitative_texts):
                items.append(_lost_or_added(direction, "unit", fact, count, "P2"))
    severity_by_type: tuple[tuple[str, Severity, Severity], ...] = (
        ("date", "P0", "P1"),
        ("negation", "P0", "P0"),
        ("modality", "P1", "P1"),
        ("condition", "P1", "P1"),
    )
    for fact_type, lost_severity, added_severity in severity_by_type:
        for fact, count in _facts(missing, source_index, fact_type):
            items.append(_lost_or_added("lost", fact_type, fact, count, lost_severity))
        for fact, count in _facts(added, rewrite_index, fact_type):
            items.append(_lost_or_added("added", fact_type, fact, count, added_severity))
    for fact, count in _facts(missing, source_index, "source"):
        if _is_vague_source(fact):
            items.append(
                DiffItem(
                    kind="fact_lost",
                    fact_type="source",
                    severity="P2",
                    title="改写删除了模糊归因",
                    why=f"原文来源“{fact.text}”没有可定位出处；删除可能是有益清理，请人工确认。",
                    source_span=fact.span,
                    source_text=fact.text,
                    count=count,
                )
            )
        else:
            items.append(_lost_or_added("lost", "source", fact, count, "P1"))
    for fact, count in _facts(added, rewrite_index, "source"):
        items.append(_lost_or_added("added", "source", fact, count, "P2"))
    return items


def _sections(text: str) -> list[_Section]:
    matches = list(_HEADING_RE.finditer(text))
    sections: list[_Section] = []
    stack: list[tuple[int, str]] = []
    for position, match in enumerate(matches):
        level = len(match.group(1))
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, match.group(2).strip()))
        body_end = matches[position + 1].start() if position + 1 < len(matches) else len(text)
        sections.append(
            _Section(
                start=match.start(),
                heading_end=match.end(),
                body_start=match.end(),
                body_end=body_end,
                path=[item[1] for item in stack],
            )
        )
    return sections


def _roadmap_markers(text: str) -> tuple[list[_Section], list[tuple[str, str, Span]]]:
    sections = [
        section for section in _sections(text) if any(_ROADMAP_HEADING_RE.search(title) for title in section.path)
    ]
    markers: list[tuple[str, str, Span]] = []
    for key, label, pattern in _ROADMAP_MARKERS:
        for section in sections:
            match = pattern.search(text, section.body_start, section.body_end)
            if match:
                markers.append((key, label, _make_span(text, match.start(), match.end(), section.path)))
                break
    return sections, markers


def _roadmap_drift(source_text: str, rewrite_text: str) -> list[DiffItem]:
    source_sections, source_markers = _roadmap_markers(source_text)
    rewrite_sections, rewrite_markers = _roadmap_markers(rewrite_text)
    if not source_sections:
        return []
    source_heading = _make_span(
        source_text, source_sections[0].start, source_sections[0].heading_end, source_sections[0].path
    )
    if not rewrite_sections:
        return [
            DiffItem(
                kind="roadmap_missing",
                fact_type="roadmap",
                severity="P1",
                title="改写丢失路线图/计划结构",
                why="原文包含路线图/计划章节，改写稿没有对应章节；负责人、依赖、验收或停止条件可能一并丢失。",
                source_span=source_heading,
            )
        ]
    rewrite_heading = _make_span(
        rewrite_text, rewrite_sections[0].start, rewrite_sections[0].heading_end, rewrite_sections[0].path
    )
    present = {key for key, _, _ in rewrite_markers}
    return [
        DiffItem(
            kind="roadmap_marker_lost",
            fact_type="roadmap",
            severity="P1",
            title=f"路线图丢失{label}",
            why=f"原文路线图包含“{label}”，改写稿的路线图/计划章节中未检出。",
            source_span=span,
            rewrite_span=rewrite_heading,
            source_text=span.text,
        )
        for key, label, span in source_markers
        if key not in present
    ]


def _sort_key(item: DiffItem) -> tuple[int, int, str, str]:
    span = item.source_span or item.rewrite_span
    return (_SEVERITY_ORDER.get(item.severity, 9), span.start if span else 0, item.fact_type, item.kind)


def _document_info(ledger: FactLedger, path: Path) -> dict[str, Any]:
    document = ledger.document
    return {"path": str(path), "title": document.title, "sha256": document.sha256, "chars": document.chars}


def diff_documents(source: str | Path, rewrite: str | Path) -> DiffReport:
    """Compare protected facts between two documents without rewriting either."""
    source_path, rewrite_path = Path(source), Path(rewrite)
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    if not rewrite_path.exists():
        raise FileNotFoundError(rewrite_path)
    source_text, source_blocks = extract(source_path)
    rewrite_text, rewrite_blocks = extract(rewrite_path)
    source_ledger = build_ledger(source_path, text=source_text, blocks=source_blocks)
    rewrite_ledger = build_ledger(rewrite_path, text=rewrite_text, blocks=rewrite_blocks)
    items = _compare_facts(source_ledger, rewrite_ledger) + _roadmap_drift(source_text, rewrite_text)
    items.sort(key=_sort_key)
    return DiffReport(
        source=_document_info(source_ledger, source_path),
        rewrite=_document_info(rewrite_ledger, rewrite_path),
        hard_drift=[item for item in items if item.severity in {"P0", "P1"}],
        warnings=[item for item in items if item.severity in {"P2", "info"}],
        counts={
            "source_facts": len(source_ledger.facts),
            "rewrite_facts": len(rewrite_ledger.facts),
            "source_by_type": dict(sorted(Counter(f.type for f in source_ledger.facts).items())),
            "rewrite_by_type": dict(sorted(Counter(f.type for f in rewrite_ledger.facts).items())),
        },
        limitations=[
            "Deterministic ledger-lite comparison only; it does not verify truth or semantic equivalence.",
            "Values are compared as multisets after light date/unit normalization; reformatting may drift.",
            "Roadmap checks look at headings that mention roadmap/plan/phase only.",
            "No LLM, network access, or file mutation is used.",
        ],
    )


def _markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def render_diff_markdown(report: DiffReport) -> str:
    data = report.to_dict()
    verdict = data["verdict"]
    status = "DRIFT" if verdict["hard_drift"] else "CLEAN"
    lines = [
        f"# 事实漂移：{data['source'].get('title') or data['source']['path']} → "
        f"{data['rewrite'].get('title') or data['rewrite']['path']}",
        "",
        f"- 结论：**{status}**",
        f"- 硬漂移：{len(data['hard_drift'])}（P0 {verdict['p0']} · P1 {verdict['p1']}）；提示：{len(data['warnings'])}",
        f"- 事实数：原文 {data['counts']['source_facts']}；改写 {data['counts']['rewrite_facts']}",
        "",
    ]
    if not data["hard_drift"] and not data["warnings"]:
        lines += ["未检测到受保护事实漂移。", ""]
    for heading, key in (("硬漂移", "hard_drift"), ("提示", "warnings")):
        if not data[key]:
            continue
        lines += [f"## {heading}", "", "| 级别 | 类型 | 说明 | 原文 | 改写 |", "|---|---|---|---|---|"]
        for item in data[key]:
            lines.append(
                "| {severity} | {fact_type} | {title} | {source} | {rewrite} |".format(
                    severity=item["severity"],
                    fact_type=item["fact_type"],
                    title=_markdown_cell(item["why"]),
                    source=_markdown_cell(item["source_text"]) or "—",
                    rewrite=_markdown_cell(item["rewrite_text"]) or "—",
                )
            )
        lines.append("")
    lines += ["## 限制", ""] + [f"- {item}" for item in data.get("limitations", [])] + [""]
    return "\n".join(lines)


def write_diff(report: DiffReport, out_json: str | Path | None = None, out_md: str | Path | None = None) -> None:
    data = report.to_dict()
    if out_json:
        Path(out_json).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if out_md:
        Path(out_md).write_text(render_diff_markdown(report), encoding="utf-8")
