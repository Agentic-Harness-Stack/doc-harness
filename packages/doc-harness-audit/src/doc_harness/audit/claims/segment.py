"""Deterministic sentence segmentation and claim-type cues."""

from __future__ import annotations

import re
from collections.abc import Collection

_SENTENCE_RE = re.compile(r"[^。！？!?；;\n]+[。！？!?；;]?")
_ROADMAP_RE = re.compile(r"阶段|路线|里程碑|排期|计划|试点|推广|上线|迭代")
_RISK_RE = re.compile(r"风险|隐患|限制|依赖|回滚|容灾|故障|瓶颈")
_DECISION_RE = re.compile(r"决定|决策|批准|选择|同意|结论|建议采纳")
_RECOMMENDATION_RE = re.compile(r"建议|推荐|应当|应该|宜|可以考虑")
_REQUIREMENT_RE = re.compile(r"必须|需要|要求|不得|禁止|允许|须|应")
_COMPARISON_RE = re.compile(r"高于|低于|优于|劣于|相比|对比|提升|下降|增加|减少|超过")
_CAUSAL_RE = re.compile(r"因为|由于|导致|因此|所以|从而|原因是|带来")
_STATUS_RE = re.compile(r"已完成|已上线|进行中|运行中|当前|目前|已实现|未完成|延期")
_METRIC_RE = re.compile(r"\d|百分之|百分点|%|％|毫秒|秒|分钟|小时|天|周|月|年|QPS|TPS")
_NEG_RE = re.compile(r"并非|不是|尚未|未能|未|没有|不得|不能|不会|不应|禁止|无需|不再")
_DOUBLE_NEG_RE = re.compile(r"并非不|不是没有|不能不说|不得不|不能不|无不|未尝不|不可不|没有不")
_MODAL_RE = re.compile(r"必须|应当|应该|需要|可以|可能|建议|拟|计划|预计|有望|或将|禁止|允许")
_CONDITION_RE = re.compile(
    r"(?:如果|若|除非|一旦)[^，。；,;\n]{1,60}|当[^，。；,;\n]{1,30}时|"
    r"在[^，。；,;\n]{1,30}情况下|前提是[^，。；,;\n]{1,40}"
)


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Return (start, end, text) with offsets into ``text``."""
    sentences: list[tuple[int, int, str]] = []
    for match in _SENTENCE_RE.finditer(text):
        raw = match.group(0)
        stripped = raw.strip()
        if not stripped:
            continue
        leading = len(raw) - len(raw.lstrip())
        start = match.start() + leading
        sentences.append((start, start + len(stripped), stripped))
    return sentences


def classify_claim(text: str, fact_types: Collection[str]) -> str:
    if _ROADMAP_RE.search(text):
        return "roadmap"
    if _RISK_RE.search(text):
        return "risk"
    if _DECISION_RE.search(text):
        return "decision"
    if _RECOMMENDATION_RE.search(text):
        return "recommendation"
    if _REQUIREMENT_RE.search(text):
        return "requirement"
    if _COMPARISON_RE.search(text):
        return "comparison"
    if _CAUSAL_RE.search(text):
        return "causal"
    if _STATUS_RE.search(text):
        return "status"
    if fact_types or _METRIC_RE.search(text):
        return "metric"
    return "fact"


def claim_polarity(text: str) -> str:
    if _DOUBLE_NEG_RE.search(text):
        return "positive"
    if _NEG_RE.search(text):
        return "negative"
    return "positive"


def claim_modality(text: str) -> str:
    match = _MODAL_RE.search(text)
    return match.group(0) if match else ""


def claim_conditions(text: str) -> list[str]:
    return [match.group(0).strip() for match in _CONDITION_RE.finditer(text)]
