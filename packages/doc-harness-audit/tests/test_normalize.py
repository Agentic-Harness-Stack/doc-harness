from __future__ import annotations

from doc_harness.audit.facts import equivalent, normalize_fact
from doc_harness.contracts import Fact, Span


def make_fact(fact_type: str, normalized: str, text: str | None = None) -> Fact:
    text = text or normalized
    return Fact(
        fact_id=f"F-{fact_type}-{normalized}",
        type=fact_type,  # type: ignore[arg-type]
        text=text,
        normalized=normalized,
        span=Span(start=0, end=len(text), text=text, quote_hash="q", span_quality="degraded"),
    )


def test_number_and_unit_equivalence() -> None:
    minutes = normalize_fact(make_fact("number", "30", "30 分钟"))
    mins = normalize_fact(make_fact("number", "30", "30 min"))
    assert minutes.dimension == "time"
    assert equivalent(minutes, mins)

    ms = normalize_fact(make_fact("number", "1000", "1000 ms"))
    seconds = normalize_fact(make_fact("number", "1", "1 s"))
    assert ms.dimension == seconds.dimension == "time"
    assert equivalent(ms, seconds)

    assert not equivalent(
        normalize_fact(make_fact("number", "1000", "1000 ms")),
        normalize_fact(make_fact("number", "2", "2 s")),
    )


def test_percentage_and_range_equivalence() -> None:
    left = normalize_fact(make_fact("percentage", "30%"))
    right = normalize_fact(make_fact("percentage", "30％"))
    assert left.value == "0.3"
    assert equivalent(left, right)
    assert not equivalent(left, normalize_fact(make_fact("percentage", "40%")))

    assert equivalent(
        normalize_fact(make_fact("range", "3-5")),
        normalize_fact(make_fact("range", "3至5")),
    )
    assert not equivalent(
        normalize_fact(make_fact("range", "3-5")),
        normalize_fact(make_fact("range", "3-6")),
    )


def test_date_equivalence() -> None:
    assert equivalent(
        normalize_fact(make_fact("date", "2026-01-01")),
        normalize_fact(make_fact("date", "2026年1月1日")),
    )
    assert not equivalent(
        normalize_fact(make_fact("date", "2026-01")),
        normalize_fact(make_fact("date", "2026-02")),
    )
    assert normalize_fact(make_fact("date", "Q3")).value == "Q3"


def test_negation_modality_condition_and_source() -> None:
    assert equivalent(
        normalize_fact(make_fact("negation", "未")),
        normalize_fact(make_fact("negation", "未")),
    )
    assert not equivalent(
        normalize_fact(make_fact("negation", "系统不可用")),
        normalize_fact(make_fact("negation", "用户不可删除")),
    )
    assert normalize_fact(make_fact("modality", "必须")).modality == "required"
    assert normalize_fact(make_fact("modality", "建议")).modality == "recommended"
    assert not equivalent(
        normalize_fact(make_fact("modality", "必须")),
        normalize_fact(make_fact("modality", "建议")),
    )
    assert equivalent(
        normalize_fact(make_fact("condition", "如果流量翻倍")),
        normalize_fact(make_fact("condition", "如果流量翻倍")),
    )
    assert equivalent(
        normalize_fact(make_fact("source", "url:https://example.com")),
        normalize_fact(make_fact("source", "url:https://example.com")),
    )


def test_fact_key_is_stable() -> None:
    fact = make_fact("number", "3000", "3000 QPS")
    assert normalize_fact(fact).key == normalize_fact(fact).key
    assert normalize_fact(fact).fact_id == fact.fact_id


def test_real_ledger_shapes_and_false_equivalence_guards() -> None:
    # The ledger emits "<value> <unit>" in Fact.normalized.
    assert equivalent(
        normalize_fact(make_fact("number", "1000 ms", "1000 ms")),
        normalize_fact(make_fact("number", "1 s", "1 s")),
    )
    assert equivalent(
        normalize_fact(make_fact("number", "30 分钟", "30 分钟")),
        normalize_fact(make_fact("number", "1800 秒", "1800 秒")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "1 B", "1 B")),
        normalize_fact(make_fact("number", "1 KB", "1 KB")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "1 美元", "1 美元")),
        normalize_fact(make_fact("number", "1000 元", "1000 元")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "1000 QPS", "1000 QPS")),
        normalize_fact(make_fact("number", "1000 TPS", "1000 TPS")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "1 天", "1 天")),
        normalize_fact(make_fact("number", "1 年", "1 年")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "1 Mbps", "1 Mbps")),
        normalize_fact(make_fact("number", "1 MB", "1 MB")),
    )
    assert equivalent(
        normalize_fact(make_fact("number", "3 hours", "3 hours")),
        normalize_fact(make_fact("number", "3 h", "3 h")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "3 requests", "3 requests")),
        normalize_fact(make_fact("number", "3 s", "3 s")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "100 元素", "100 元素")),
        normalize_fact(make_fact("number", "100 元", "100 元")),
    )
    assert not equivalent(
        normalize_fact(make_fact("number", "3-5 分钟", "3-5 分钟")),
        normalize_fact(make_fact("number", "3-5 小时", "3-5 小时")),
    )


def test_chinese_magnitudes_per_mille_and_date_validation() -> None:
    assert normalize_fact(make_fact("number", "3万", "3万")).value == "30000"
    assert normalize_fact(make_fact("number", "1.5亿", "1.5亿")).value == "150000000"
    assert normalize_fact(make_fact("percentage", "30‰")).value == "0.03"
    assert normalize_fact(make_fact("date", "2026-00")).value.startswith("invalid:")
    assert normalize_fact(make_fact("date", "2026-13-40")).value.startswith("invalid:")


def test_modality_negation_prefixes() -> None:
    assert normalize_fact(make_fact("modality", "不可删除")).modality == "prohibited"
    assert normalize_fact(make_fact("modality", "不需要备份")).modality == "not_required"
    assert normalize_fact(make_fact("modality", "不应该删除")).modality == "not_required"
    assert not equivalent(
        normalize_fact(make_fact("modality", "不可删除")),
        normalize_fact(make_fact("modality", "可以删除")),
    )


def test_source_locator_is_compared() -> None:
    left = make_fact("source", "url:https://a.example")
    right = make_fact("source", "url:https://b.example")
    assert not equivalent(normalize_fact(left), normalize_fact(right))
