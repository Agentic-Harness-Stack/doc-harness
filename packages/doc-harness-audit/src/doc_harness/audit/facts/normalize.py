"""Canonical protected-fact keys.

The ledger records surface mentions. This module turns them into comparable
keys without changing the ledger contract: units, dates, percentages, ranges,
negation, modality, and conditions get an explicit canonical form.

The rules are deliberately conservative: when a unit/date/amount is ambiguous
we keep it distinct rather than risk a false "fact preserved" result.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from doc_harness.contracts import Fact

_SPACE_RE = re.compile(r"\s+")
_NUMBER_PREFIX_RE = re.compile(r"^\s*(?P<num>[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*(?P<magnitude>万|亿)?")
_RANGE_RE = re.compile(r"^\s*(?P<a>.+?)\s*(?:-|–|—|~|～|至|到)\s*(?P<b>.+?)\s*$")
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
_MAGNITUDE = {"万": Decimal(10_000), "亿": Decimal(100_000_000)}

# canonical name -> (canonical unit, dimension, factor to the dimension base)
_UNIT_ALIASES: dict[str, tuple[str, str, Decimal]] = {
    "毫秒": ("ms", "time", Decimal("1")),
    "ms": ("ms", "time", Decimal("1")),
    "秒": ("s", "time", Decimal("1000")),
    "s": ("s", "time", Decimal("1000")),
    "seconds": ("s", "time", Decimal("1000")),
    "分钟": ("min", "time", Decimal("60000")),
    "min": ("min", "time", Decimal("60000")),
    "minutes": ("min", "time", Decimal("60000")),
    "小时": ("h", "time", Decimal("3600000")),
    "h": ("h", "time", Decimal("3600000")),
    "hours": ("h", "time", Decimal("3600000")),
    "天": ("day", "time", Decimal("86400000")),
    "日": ("day", "time", Decimal("86400000")),
    "day": ("day", "time", Decimal("86400000")),
    "days": ("day", "time", Decimal("86400000")),
    "周": ("week", "time", Decimal("604800000")),
    "星期": ("week", "time", Decimal("604800000")),
    "week": ("week", "time", Decimal("604800000")),
    "weeks": ("week", "time", Decimal("604800000")),
    "月": ("month", "calendar", Decimal("1")),
    "month": ("month", "calendar", Decimal("1")),
    "年": ("year", "calendar", Decimal("1")),
    "year": ("year", "calendar", Decimal("1")),
    "kb": ("KB", "data", Decimal("1024")),
    "mb": ("MB", "data", Decimal("1048576")),
    "gb": ("GB", "data", Decimal("1073741824")),
    "tb": ("TB", "data", Decimal("1099511627776")),
    "b": ("B", "data", Decimal("1")),
    "mbps": ("Mbps", "data_rate", Decimal("1")),
    "gbps": ("Gbps", "data_rate", Decimal("1")),
    "kbps": ("Kbps", "data_rate", Decimal("1")),
    "qps": ("qps", "rate", Decimal("1")),
    "tps": ("tps", "rate", Decimal("1")),
    "请求/秒": ("qps", "rate", Decimal("1")),
    "请求/分钟": ("rpm", "rate", Decimal("1")),
    "万元": ("CNY", "money", Decimal("10000")),
    "亿元": ("CNY", "money", Decimal("100000000")),
    "元": ("CNY", "money", Decimal("1")),
    "美元": ("USD", "money", Decimal("1")),
    "usd": ("USD", "money", Decimal("1")),
    "mb/s": ("MB/s", "data_rate", Decimal("1")),
    "gb/s": ("GB/s", "data_rate", Decimal("1")),
    "公里": ("km", "length", Decimal("1")),
    "千米": ("km", "length", Decimal("1")),
    "米": ("m", "length", Decimal("1")),
    "kg": ("kg", "mass", Decimal("1")),
    "g": ("g", "mass", Decimal("1")),
    "℃": ("C", "temperature", Decimal("1")),
    "摄氏度": ("C", "temperature", Decimal("1")),
    "个": ("count", "count", Decimal("1")),
    "人": ("person", "count", Decimal("1")),
    "台": ("unit", "count", Decimal("1")),
    "次": ("time_count", "count", Decimal("1")),
    "项": ("item", "count", Decimal("1")),
    "条": ("entry", "count", Decimal("1")),
    "家": ("org", "count", Decimal("1")),
    "bpm": ("bpm", "rate", Decimal("1")),
    "百分点": ("pp", "percent_point", Decimal("1")),
    "人次": ("person_time", "count", Decimal("1")),
    "万人次": ("person_time", "count", Decimal("10000")),
    "平方毫米": ("mm2", "area", Decimal("0.000001")),
    "平方厘米": ("cm2", "area", Decimal("0.0001")),
    "立方厘米": ("cm3", "volume", Decimal("0.000001")),
    "平方纳米": ("nm2", "area", Decimal("0.000000000000000001")),
    "次/秒": ("次/秒", "rate", Decimal("1")),
    "次/分钟": ("次/分钟", "rate", Decimal("1")),
    "毫米": ("mm", "length", Decimal("0.001")),
    "厘米": ("cm", "length", Decimal("0.01")),
    "纳米": ("nm", "length", Decimal("0.000000001")),
    "平方米": ("m2", "area", Decimal("1")),
    "立方米": ("m3", "volume", Decimal("1")),
    "个月": ("month", "calendar", Decimal("1")),
    "晚": ("晚", "time", Decimal("1")),
    "倍": ("x", "ratio", Decimal("1")),
}
_ASCII_UNIT_RE = re.compile(r"^[A-Za-z/]+$")

_MODAL_CUES: tuple[tuple[str, str, int], ...] = tuple(
    sorted(
        [
            ("不是必须", "not_required", 1),
            ("不太推荐", "not_required", 1),
            ("没有推荐", "not_required", 1),
            ("不推荐", "not_required", 1),
            ("非必须", "not_required", 1),
            ("不禁止", "permitted", 3),
            ("不得不", "required", 5),
            ("计划", "uncertain", 6),
            ("拟", "uncertain", 6),
            ("禁止", "prohibited", 0),
            ("不得", "prohibited", 0),
            ("不可", "prohibited", 0),
            ("不能", "prohibited", 0),
            ("不允许", "prohibited", 0),
            ("无需", "not_required", 1),
            ("无须", "not_required", 1),
            ("不必", "not_required", 1),
            ("不需要", "not_required", 1),
            ("不用", "not_required", 1),
            ("不应", "not_required", 1),
            ("不应该", "not_required", 1),
            ("不宜", "not_required", 1),
            ("不建议", "not_required", 1),
            ("必须", "required", 5),
            ("必需", "required", 5),
            ("应当", "required", 5),
            ("应该", "required", 5),
            ("需要", "required", 5),
            ("须", "required", 5),
            ("建议", "recommended", 4),
            ("推荐", "recommended", 4),
            ("宜", "recommended", 4),
            ("可以", "permitted", 3),
            ("允许", "permitted", 3),
            ("可", "permitted", 3),
            ("可能", "uncertain", 6),
            ("预计", "uncertain", 6),
            ("有望", "uncertain", 6),
            ("或将", "uncertain", 6),
        ],
        key=lambda item: len(item[0]),
        reverse=True,
    )
)
_MODAL_RANK = {name: rank for _, name, rank in _MODAL_CUES}
_CONDITION_RE = re.compile(
    r"(?:如果|若|除非|一旦)[^，。；\n]{1,60}|当[^，。；\n]{1,30}时|"
    r"在[^，。；\n]{1,30}情况下|前提是[^，。；\n]{1,40}"
)
_DATE_RE = re.compile(r"^(?P<year>\d{4})(?:-(?P<month>\d{1,2}))?(?:-(?P<day>\d{1,2}))?$")
_QUARTER_RE = re.compile(
    r"^(?:Q(?P<q>[1-4])|第?(?P<qc>[一二三四1-4])季度)$",
    re.IGNORECASE,
)
_MONTH_DAY_RE = re.compile(r"^(?P<month>\d{1,2})-(?P<day>\d{1,2})$")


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
    context: str = ""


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
    match = _NUMBER_PREFIX_RE.match(raw)
    if match:
        number = _decimal(match.group("num"))
        if number is None:
            return None
        magnitude = match.group("magnitude")
        return number * _MAGNITUDE[magnitude] if magnitude else number
    return _cn_number(raw)


def _decimal_text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _unit_from_text(text: str) -> tuple[str, str, Decimal]:
    value = text.strip()
    if not value:
        return ("", "", Decimal("1"))
    for alias, info in sorted(_UNIT_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if _ASCII_UNIT_RE.match(alias):
            pattern = re.compile(rf"(?<![A-Za-z]){re.escape(alias)}(?![A-Za-z])\s*$", re.IGNORECASE)
        elif re.match(r"[\u4e00-\u9fff]", alias):
            pattern = re.compile(rf"(?<![\u4e00-\u9fff]){re.escape(alias)}\s*$")
        else:
            pattern = re.compile(rf"{re.escape(alias)}\s*$")
        if pattern.search(value):
            return info
    if value.endswith(("%", "％")):
        return ("%", "percent", Decimal("1"))
    if value.endswith("‰"):
        return ("‰", "percent", Decimal("0.1"))
    if value.endswith("倍"):
        return ("x", "ratio", Decimal("1"))
    trailing = re.search(r"([A-Za-z%‰/·]+|[\u4e00-\u9fff]{1,6})\s*$", value)
    if trailing:
        return (trailing.group(1), "unknown", Decimal("1"))
    return ("", "", Decimal("1"))


def _canonical_date(normalized: str) -> str:
    value = normalized.strip().replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-")
    value = re.sub(r"\s+", "", value).strip("-")
    match = _DATE_RE.match(value)
    if match:
        year = int(match.group("year"))
        month_value = match.group("month")
        day_value = match.group("day")
        month = int(month_value) if month_value else 0
        day = int(day_value) if day_value else 0
        try:
            if month_value is not None:
                if not 1 <= month <= 12:
                    return f"invalid:{normalized}"
                if day_value is not None:
                    if not 1 <= day <= 31:
                        return f"invalid:{normalized}"
                    return date(year, month, day).isoformat()
                return f"{year:04d}-{month:02d}"
            return f"{year:04d}"
        except ValueError:
            return f"invalid:{normalized}"
    if re.fullmatch(r"M\d{2}", value):
        return value
    quarter = _QUARTER_RE.match(value)
    if quarter:
        mapping = {"一": 1, "二": 2, "三": 3, "四": 4}
        token = quarter.group("q") or quarter.group("qc")
        q = int(token) if token.isdigit() else mapping.get(token, 0)
        return f"Q{q}" if 1 <= q <= 4 else f"invalid:{normalized}"
    month_day = _MONTH_DAY_RE.match(value)
    if month_day:
        month = int(month_day.group("month"))
        day = int(month_day.group("day"))
        if 1 <= month <= 12 and 1 <= day <= 31:
            return f"{month:02d}-{day:02d}"
        return f"invalid:{normalized}"
    return value


def _modality(text: str) -> str:
    for cue, name, _ in _MODAL_CUES:
        if len(cue) == 1 and re.match(r"[\u4e00-\u9fff]", cue):
            if re.search(rf"(?<![\u4e00-\u9fff]){re.escape(cue)}(?!家|知|靠|见|行|能)", text):
                return name
        elif cue in text:
            return name
    return ""


def _normalized_value(fact: Fact) -> tuple[str, str, str, bool, str, str, str]:
    """Return value, unit, dimension, polarity, modality, condition, source."""
    text = fact.text or fact.normalized
    unit = ""
    dimension = ""
    if fact.type in {"number", "percentage", "range", "unit"}:
        unit, dimension, _ = _unit_from_text(text)
        if not unit:
            unit, dimension, _ = _unit_from_text(fact.normalized)
    modality = ""
    condition = ""
    source = ""
    polarity = False
    value = _space(fact.normalized)

    if fact.type == "number":
        number = _parse_number(fact.normalized)
        if number is None:
            number = _parse_number(text)
        if number is not None:
            value = _decimal_text(number)
    elif fact.type == "percentage":
        raw = fact.normalized.replace(" ", "")
        if "‰" in raw:
            number = _parse_number(raw.replace("‰", ""))
            if number is not None:
                value = _decimal_text(number / Decimal(1000))
                unit, dimension = "‰", "percent"
        else:
            number = _parse_number(raw.replace("%", "").replace("％", ""))
            if number is not None:
                value = _decimal_text(number / Decimal(100))
                unit, dimension = "%", "percent"
    elif fact.type == "range":
        match = _RANGE_RE.match(fact.normalized)
        if match:
            a = _parse_number(match.group("a"))
            b = _parse_number(match.group("b"))
            if a is not None and b is not None:
                value = f"{_decimal_text(a)}..{_decimal_text(b)}"
                unit, dimension, _ = _unit_from_text(fact.normalized)
    elif fact.type == "date":
        value = _canonical_date(fact.normalized)
    elif fact.type == "unit":
        canonical, dimension, _ = _unit_from_text(fact.normalized or fact.text)
        if canonical:
            unit, value = canonical, canonical
        else:
            value = _space(fact.normalized or fact.text)
            dimension = "unknown"
    elif fact.type == "negation":
        polarity = True
        value = _space(fact.normalized or fact.text)
        if fact.context:
            value = f"{value}|{_space(fact.context)}"
    elif fact.type == "modality":
        modality = _modality(fact.text or fact.normalized) or _space(fact.normalized)
        value = modality
        if fact.context:
            value = f"{value}|{_space(fact.context)}"
    elif fact.type == "condition":
        match = _CONDITION_RE.search(fact.text or fact.normalized)
        condition = _space(match.group(0) if match else fact.normalized)
        value = condition
    elif fact.type == "source":
        if fact.source and fact.source.kind not in ("", "none"):
            locator = fact.source.locator.strip()
            source = f"{fact.source.kind}:{locator or _space(fact.text or fact.normalized)}"
            value = source
        else:
            value = _space(fact.normalized)

    if fact.source and fact.source.kind not in ("", "none") and not source:
        source = f"{fact.source.kind}:{fact.source.locator}"
    return value, unit, dimension, polarity, modality, condition, source


def normalize_fact(fact: Fact) -> NormalizedFact:
    value, unit, dimension, polarity, modality, condition, source = _normalized_value(fact)
    context = _space(fact.context)
    key = "\x1f".join(
        [
            fact.type,
            value,
            unit,
            dimension,
            "1" if polarity else "0",
            modality,
            condition,
            source,
            context,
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
        context=context,
    )


def _numeric_equivalent(a: NormalizedFact, b: NormalizedFact) -> bool:
    left = _decimal(a.value)
    right = _decimal(b.value)
    if left is None or right is None:
        return a.value == b.value
    if a.dimension or b.dimension:
        if a.dimension != b.dimension:
            return False
        if a.unit != b.unit and a.dimension not in {"time", "data"}:
            return False
        _, _, left_factor = _unit_from_text(a.unit)
        _, _, right_factor = _unit_from_text(b.unit)
        left *= left_factor
        right *= right_factor
    if a.unit and b.unit and a.unit != b.unit and not a.dimension:
        return False
    scale = max(abs(left), abs(right), Decimal(1))
    return abs(left - right) <= scale * Decimal("1e-9")


def equivalent(left: NormalizedFact, right: NormalizedFact) -> bool:
    if left.type != right.type:
        return False
    if left.source != right.source and left.type in {"negation", "modality", "condition", "source"}:
        return False
    if left.type in {"number", "percentage", "unit"}:
        return _numeric_equivalent(left, right)
    if left.type == "range":
        if left.dimension != right.dimension or left.unit != right.unit:
            return False
        return left.value == right.value
    if left.type == "date":
        return left.value == right.value
    if left.type == "negation":
        return left.polarity == right.polarity and left.value == right.value
    if left.type == "modality":
        if left.context != right.context:
            return False
        if left.modality in _MODAL_RANK and right.modality in _MODAL_RANK:
            return _MODAL_RANK[left.modality] == _MODAL_RANK[right.modality]
        return left.modality == right.modality
    if left.type == "condition":
        return left.condition == right.condition
    if left.type == "source":
        return left.value == right.value
    return left.key == right.key
