"""Canonical number, unit, date, and marker parsing for protected facts."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

_SPACE_RE = re.compile(r"\s+")
_NUMBER_PREFIX_RE = re.compile(r"^\s*(?P<num>[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*(?P<magnitude>万|亿)?")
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

# canonical token -> (unit, dimension, factor to dimension base)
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
    "mb/s": ("MB/s", "data_rate", Decimal("1")),
    "gb/s": ("GB/s", "data_rate", Decimal("1")),
    "kb/s": ("KB/s", "data_rate", Decimal("1")),
    "tb/s": ("TB/s", "data_rate", Decimal("1")),
    "km/h": ("km/h", "speed", Decimal("1")),
    "qps": ("qps", "rate", Decimal("1")),
    "tps": ("tps", "rate", Decimal("1")),
    "rpm": ("rpm", "rate", Decimal("1")),
    "请求/秒": ("qps", "rate", Decimal("1")),
    "请求/分钟": ("rpm", "rate", Decimal("1")),
    "万元": ("CNY", "money", Decimal("10000")),
    "亿元": ("CNY", "money", Decimal("100000000")),
    "元": ("CNY", "money", Decimal("1")),
    "美元": ("USD", "money", Decimal("1")),
    "USD": ("USD", "money", Decimal("1")),
    "usd": ("USD", "money", Decimal("1")),
    "KB": ("KB", "data", Decimal("1024")),
    "MB": ("MB", "data", Decimal("1048576")),
    "GB": ("GB", "data", Decimal("1073741824")),
    "TB": ("TB", "data", Decimal("1099511627776")),
    "B": ("B", "data", Decimal("1")),
    "Mbps": ("Mbps", "data_rate", Decimal("1")),
    "Gbps": ("Gbps", "data_rate", Decimal("1")),
    "Kbps": ("Kbps", "data_rate", Decimal("1")),
    "MB/s": ("MB/s", "data_rate", Decimal("1")),
    "GB/s": ("GB/s", "data_rate", Decimal("1")),
    "QPS": ("qps", "rate", Decimal("1")),
    "TPS": ("tps", "rate", Decimal("1")),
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
    "%": ("%", "percent", Decimal("1")),
    "％": ("%", "percent", Decimal("1")),
    "‰": ("‰", "percent", Decimal("0.1")),
    "倍": ("x", "ratio", Decimal("1")),
}
_AMBIGUOUS_CJK = {"元", "年", "月", "日", "天", "个", "人", "台", "项", "条", "家", "米", "秒", "周"}
_ASCII_UNIT_RE = re.compile(r"^[A-Za-z/]+$")


def _unit_pattern(token: str) -> str:
    pattern = re.escape(token)
    if token in _AMBIGUOUS_CJK:
        return pattern + r"(?![一-龥])"
    if _ASCII_UNIT_RE.match(token):
        return pattern + r"(?![A-Za-z])"
    return pattern


_UNIT_PATTERNS = tuple(
    (
        token,
        info,
        re.compile(
            _unit_pattern(token),
            re.IGNORECASE if len(token) > 1 else 0,
        ),
    )
    for token, info in sorted(_UNIT_ALIASES.items(), key=lambda item: len(item[0]), reverse=True)
)


def space(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip()


def decimal_text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def parse_number(raw: str) -> Decimal | None:
    raw = raw.strip().replace("，", ",")
    if not raw:
        return None
    match = _NUMBER_PREFIX_RE.match(raw)
    if match:
        try:
            number = Decimal(match.group("num").replace(",", ""))
        except InvalidOperation:
            return None
        magnitude = match.group("magnitude")
        return number * _MAGNITUDE[magnitude] if magnitude else number
    return _cn_number(raw)


def _cn_number(raw: str) -> Decimal | None:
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


def unit_from_prefix(text: str) -> tuple[str, str, Decimal]:
    value = text.lstrip()
    if not value:
        return ("", "", Decimal("1"))
    for _, info, pattern in _UNIT_PATTERNS:
        if pattern.match(value):
            return info
    return ("", "", Decimal("1"))


def number_text(value: Decimal, unit: str = "") -> str:
    text = decimal_text(value)
    return f"{text} {unit}".strip() if unit else text


def canonical_date(raw: str) -> str:
    month_only = re.fullmatch(r"\s*(?P<month>\d{1,2})\s*月\s*", raw)
    if month_only:
        month = int(month_only.group("month"))
        return f"M{month:02d}" if 1 <= month <= 12 else f"invalid:{raw}"
    value = raw.strip().replace("年", "-").replace("月", "-").replace("日", "").replace("号", "")
    value = value.replace("/", "-").replace(".", "-")
    value = re.sub(r"\s+", "", value).strip("-")
    if re.fullmatch(r"M\d{2}", value):
        return value
    match = re.fullmatch(r"(?P<year>\d{4})(?:-(?P<month>\d{1,2}))?(?:-(?P<day>\d{1,2}))?", value)
    if match:
        year = int(match.group("year"))
        month_text = match.group("month")
        day_text = match.group("day")
        month = int(month_text) if month_text else 0
        day = int(day_text) if day_text else 0
        try:
            if month_text is not None:
                if not 1 <= month <= 12:
                    return f"invalid:{raw}"
                if day_text is not None:
                    if not 1 <= day <= 31:
                        return f"invalid:{raw}"
                    return date(year, month, day).isoformat()
                return f"{year:04d}-{month:02d}"
            return f"{year:04d}"
        except ValueError:
            return f"invalid:{raw}"
    quarter = re.fullmatch(r"(?:Q(?P<q>[1-4])|第?(?P<qc>[一二三四1-4])季度)", value, re.IGNORECASE)
    if quarter:
        mapping = {"一": 1, "二": 2, "三": 3, "四": 4}
        token = quarter.group("q") or quarter.group("qc")
        q = int(token) if token.isdigit() else mapping.get(token, 0)
        return f"Q{q}" if 1 <= q <= 4 else f"invalid:{raw}"
    month_day = re.fullmatch(r"(?P<month>\d{1,2})-(?P<day>\d{1,2})", value)
    if month_day:
        month = int(month_day.group("month"))
        day = int(month_day.group("day"))
        if 1 <= month <= 12 and 1 <= day <= 31:
            return f"{month:02d}-{day:02d}"
        return f"invalid:{raw}"
    return value


_MODAL_CUES = tuple(
    sorted(
        [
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
MODAL_RANK = {name: rank for _, name, rank in _MODAL_CUES}

_NEG_RE = re.compile(
    r"并非不重要|不是没有问题|不能不说|不得不|不能不|无不|未尝不|不可不|没有不|未必不|"
    r"并非|不是|尚未|未能|未(?![来雨知必])|没有|不得|不能|不会|不应|不支持|不允许|禁止|无需|无须|不再|"
    r"不可|不需要|不应该|不用"
)
_CONDITION_RE = re.compile(
    r"(?:如果|若|除非|一旦)[^，。；,;\n]{1,60}|当[^，。；,;\n]{1,30}时|"
    r"在[^，。；,;\n]{1,30}情况下|前提是[^，。；,;\n]{1,40}"
)
_URL_RE = re.compile(r"https?://[^\s)）\]】，。；]+")
_CITATION_RE = re.compile(r"\[\d{1,3}\]|［\d{1,3}］")
_SOURCE_LABEL_RE = re.compile(r"(?:数据来源|资料来源|来源|参考|引自)\s*[:：]\s*([^\n。；]{1,80})")
_ATTRIBUTION_RE = re.compile(r"(?:据|根据|依据)\s*([^，。；,;\n]{1,40}?)(?:显示|报告|数据|统计|预测|披露|指出)")
_VAGUE_SOURCE_RE = re.compile(
    r"内部数据|相关报告|行业报告|权威机构|某机构|业内人士|公开资料|相关研究|有关方面|据悉|据了解|数据显示|研究表明|报告显示"
)
_METRIC_RE = re.compile(r"(?:P\d{1,3}|QPS|TPS|延迟|吞吐|错误率|可用性|成功率|成本|预算|人力|耗时|容量)")


def modality(text: str) -> str:
    if re.search(r"不得不|不能不|不可不", text):
        return "required"
    for cue, name, _ in _MODAL_CUES:
        if cue in text:
            return name
    return ""


def modality_cue(text: str) -> tuple[str, str]:
    double = re.search(r"不得不|不能不|不可不", text)
    if double:
        return (double.group(0), "required")
    for cue, name, _ in _MODAL_CUES:
        if cue in text:
            return cue, name
    return ("", "")


def negation_match(text: str) -> re.Match[str] | None:
    return _NEG_RE.search(text)


def negation(text: str) -> tuple[bool, bool]:
    if _NEG_RE.search(text):
        double = bool(re.search(r"并非不|不是没有|不能不说|不得不|不能不|无不|未尝不|不可不|没有不|未必不", text))
        return True, double
    return False, False


def conditions(text: str) -> list[str]:
    return [space(match.group(0)) for match in _CONDITION_RE.finditer(text)]


def source_from_context(context: str) -> str:
    url = _URL_RE.search(context)
    if url:
        return f"url:{url.group(0)}"
    citation = _CITATION_RE.search(context)
    if citation:
        return f"citation:{citation.group(0)}"
    label = _SOURCE_LABEL_RE.search(context)
    if label:
        locator = label.group(1).strip()
        return f"document:{locator}" if locator else "vague"
    attribution = _ATTRIBUTION_RE.search(context)
    if attribution:
        return f"attribution:{attribution.group(1).strip('《》 ')}"
    vague = _VAGUE_SOURCE_RE.search(context)
    if vague:
        return f"vague:{vague.group(0)}"
    return ""


def metric_from_context(context: str, offset: int) -> tuple[str, str]:
    start = max(context.rfind(ch, 0, offset) for ch in "，,。；;") + 1
    window = context[start:offset]
    matches = list(_METRIC_RE.finditer(window))
    if not matches:
        return ("", "")
    specific = [match for match in matches if match.group(0).upper().startswith("P")]
    metric = (specific or matches)[-1].group(0)
    return (metric, "")


def entity_from_context(context: str, offset: int) -> str:
    metric, _ = metric_from_context(context, offset)
    start = max(context.rfind(ch, 0, offset) for ch in "，,。；;") + 1
    clause = context[start:offset]
    if metric:
        position = clause.rfind(metric)
        if position >= 0:
            clause = clause[:position]
    return clause.strip(" ，。；:：是")[-24:]
