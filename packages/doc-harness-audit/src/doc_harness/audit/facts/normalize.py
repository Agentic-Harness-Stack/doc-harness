"""Canonical protected-fact keys.

The ledger records surface mentions. This module turns them into comparable
keys without changing the ledger contract: units, dates, percentages, ranges,
negation, modality, and conditions get an explicit canonical form.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from doc_harness.contracts import Fact

_SPACE_RE = re.compile(r"\s+")
_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_CN_DIGITS = {
    "零": 0,
    "〇": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10_000, "亿": 100_000_000}
_UNIT_ALIASES: dict[str, tuple[str, str, Decimal]] = {
    "毫秒": ("ms", "time", Decimal("1")),
    "ms": ("ms", "time", Decimal("1")),
    "秒": ("s", "time", Decimal("1000")),
    "s": ("s", "time", Decimal("1000")),
    "分钟": ("min", "time", Decimal("60000")),
    "min": ("min", "time", Decimal("60000")),
    "小时": ("h", "time", Decimal("3600000")),
    "h": ("h", "time", Decimal("3600000")),
    "天": ("day", "time", Decimal("86400000")),
    "日": ("day", "time", Decimal("86400000")),
    "周": ("week", "time", Decimal("604800000")),
    "星期": ("week", "time", Decimal("604800000")),
    "月": ("month", "time", Decimal("2592000000")),
    "年": ("year", "time", Decimal("31536000000")),
    "kb": ("KB", "data", Decimal("1")),
    "mb": ("MB", "data", Decimal("1024")),
    "gb": ("GB", "data", Decimal("1048576")),
    "tb": ("TB", "data", Decimal("1073741824")),
    "b": ("B", "data", Decimal("1")),
    "qps": ("qps", "rate", Decimal("1")),
    "tps": ("tps", "rate", Decimal("1")),
    "请求/秒": ("qps", "rate", Decimal("1")),
    "请求/分钟": ("rpm", "rate", Decimal("1")),
    "万元": ("CNY", "money", Decimal("10000")),
    "亿元": ("CNY", "money", Decimal("100000000")),
    "元": ("CNY", "money", Decimal("1")),
    "美元": ("USD", "money", Decimal("1")),
}
_MODAL_RANK = {
    "prohibited": 0,
    "not_required": 1,
    "optional": 2,
    "permitted": 3,
    "recommended": 4,
    "required": 5,
}
_MODAL_MAP = (
    ("禁止", "prohibited"),
    ("不得", "prohibited"),
    ("无需", "not_required"),
    ("无须", "not_required"),
    ("不必", "not_required"),
    ("可以", "permitted"),
    ("可", "permitted"),
    ("允许", "permitted"),
    ("建议", "recommended"),
    ("宜", "recommended"),
    ("应当", "required"),
    ("应该", "required"),
    ("必须", "required"),
    ("需要", "required"),
)
_CONDITION_RE = re.compile(
    r"(?:如果|若|除非|一旦)[^，。；\n]{1,60}|当[^，。；\n]{1,30}时|"
    r"在[^，。；\n]{1,30}情况下|前提是[^，。；\n]{1,40}"
)
_DATE_RE = re.compile(r"^(?P<year>\d{4})(?:-(?P<month>\d{1,2}))?(?:-(?P<day>\d{1,2}))?$")
_QUARTER_RE = re.compile(r"^(?:Q|第?)(?P<q>[1-4一二三四])(?:季度)?$", re.IGNORECASE)
_MONTH_DAY_RE = re.compile(r"^(?P<month>\d{1,2})-?(?P<day>\d{1,2})$")
_RANGE_RE = re.compile(r"^\s*(?P<a>[-+]?\d+(?:\.\d+)?)\s*(?:-|–|—|~|～|至|到)\s*(?P<b>[-+]?\d+(?:\.\d+)?)\s*$")


@dataclass(frozen=True)
class NormalizedFact:
    fact_id: str
    type: str
    key: str
    value: str
    unit: str = ""
    dimension: str = ""
    polarity: bool = False
    modality: str = ""
    condition: str = ""
    source: str = ""
    text: str = ""
    quote_hash: str = ""


def _space(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip()


def _decimal(raw: str) -> Decimal | None:
    try:
        return Decimal(raw.replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None


def _cn_number(raw: str) -> Decimal | None:
    if not raw:
        return None
    total = Decimal(0)
    section = Decimal(0)
    number = Decimal(0)
    for ch in raw:
        if ch in _CN_DIGITS:
            number = Decimal(_CN_DIGITS[ch])
        elif ch in _CN_UNITS:
            unit = _CN_UNITS[ch]
            if unit >= 10_000:
                section = (section + number) * unit
                total += section
                section = Decimal(0)
            else:
                section += (number or Decimal(1)) * unit
            number = Decimal(0)
        else:
            return None
    return total + section + number


def _parse_number(raw: str) -> Decimal | None:
    raw = raw.strip().replace("，", ",")
    if not raw:
        return None
    direct = _decimal(raw)
    if direct is not None:
        return direct
    return _cn_number(raw)


def _unit_info(text: str) -> tuple[str, str, Decimal]:
    lowered = text.lower()
    for alias, info in sorted(_UNIT_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if alias in lowered:
            return info
    if "%" in text or "％" in text:
        return ("%", "percent", Decimal("1"))
    if "‰" in text:
        return ("‰", "percent", Decimal("0.1"))
    if "倍" in text:
        return ("x", "ratio", Decimal("1"))
    return ("", "", Decimal("1"))


def _canonical_date(normalized: str) -> str:
    value = normalized.strip().replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-")
    value = re.sub(r"\s+", "", value).strip("-")
    match = _DATE_RE.match(value)
    if match:
        year = int(match.group("year"))
        month = int(match.group("month") or 0)
        day = int(match.group("day") or 0)
        if month and day:
            return f"{year:04d}-{month:02d}-{day:02d}"
        if month:
            return f"{year:04d}-{month:02d}"
        return f"{year:04d}"
    quarter = _QUARTER_RE.match(value)
    if quarter:
        mapping = {"一": 1, "二": 2, "三": 3, "四": 4}
        q = mapping.get(quarter.group("q"), int(quarter.group("q")) if quarter.group("q").isdigit() else 0)
        return f"Q{q}"
    month_day = _MONTH_DAY_RE.match(value)
    if month_day:
        return f"{int(month_day.group('month')):02d}-{int(month_day.group('day')):02d}"
    return value


def _modality(text: str) -> str:
    for cue, name in _MODAL_MAP:
        if cue in text:
            return name
    return ""


def _normalized_value(fact: Fact) -> tuple[str, str, str, bool, str, str, str]:
    """Return value, unit, dimension, polarity, modality, condition, source."""
    text = fact.text or fact.normalized
    unit, dimension, _ = _unit_info(text)
    modality = ""
    condition = ""
    source = ""
    polarity = False
    value = _space(fact.normalized)

    if fact.type == "number":
        number = _parse_number(fact.normalized)
        if number is not None:
            value = str(number.normalize())
    elif fact.type == "percentage":
        number = _parse_number(fact.normalized.replace("%", "").replace("％", ""))
        if number is not None:
            value = str((number / Decimal(100)).normalize())
            unit, dimension = "%", "percent"
    elif fact.type == "range":
        match = _RANGE_RE.match(fact.normalized)
        if match:
            a = _parse_number(match.group("a"))
            b = _parse_number(match.group("b"))
            if a is not None and b is not None:
                value = f"{a.normalize()}..{b.normalize()}"
    elif fact.type == "date":
        value = _canonical_date(fact.normalized)
    elif fact.type == "unit":
        unit, dimension, _ = _unit_info(fact.normalized or fact.text)
        value = unit
    elif fact.type == "negation":
        polarity = True
        value = "negated"
    elif fact.type == "modality":
        modality = _modality(fact.text or fact.normalized) or fact.normalized
        value = modality
    elif fact.type == "condition":
        match = _CONDITION_RE.search(fact.text or fact.normalized)
        condition = _space(match.group(0) if match else fact.normalized)
        value = condition
    elif fact.type == "source":
        value = _space(fact.normalized)

    if fact.source and fact.source.kind not in ("", "none"):
        source = f"{fact.source.kind}:{fact.source.locator}"
    return value, unit, dimension, polarity, modality, condition, source


def normalize_fact(fact: Fact) -> NormalizedFact:
    value, unit, dimension, polarity, modality, condition, source = _normalized_value(fact)
    key = "|".join(
        [
            fact.type,
            value,
            unit,
            dimension,
            "1" if polarity else "0",
            modality,
            condition,
            source,
        ]
    )
    return NormalizedFact(
        fact_id=fact.fact_id,
        type=fact.type,
        key=key,
        value=value,
        unit=unit,
        dimension=dimension,
        polarity=polarity,
        modality=modality,
        condition=condition,
        source=source,
        text=fact.text,
        quote_hash=fact.span.quote_hash,
    )


def _numeric_equivalent(a: NormalizedFact, b: NormalizedFact) -> bool:
    left = _decimal(a.value)
    right = _decimal(b.value)
    if left is None or right is None:
        return a.value == b.value
    if a.dimension or b.dimension:
        if a.dimension != b.dimension:
            return False
        _, _, left_factor = _unit_info(a.unit)
        _, _, right_factor = _unit_info(b.unit)
        left *= left_factor
        right *= right_factor
    if a.unit and b.unit and a.unit != b.unit and not a.dimension:
        return False
    scale = max(abs(left), abs(right), Decimal(1))
    return abs(left - right) <= scale * Decimal("1e-9")


def equivalent(left: NormalizedFact, right: NormalizedFact) -> bool:
    if left.type != right.type:
        return False
    if left.type in {"number", "percentage", "range", "unit"}:
        if left.type == "range":
            return left.value == right.value and left.dimension == right.dimension
        return _numeric_equivalent(left, right)
    if left.type == "date":
        return left.value == right.value
    if left.type == "negation":
        return left.polarity == right.polarity
    if left.type == "modality":
        return left.modality == right.modality
    if left.type == "condition":
        return left.condition == right.condition
    if left.type == "source":
        return left.value == right.value
    return left.key == right.key
