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
        normalize_fact(make_fact("negation", "尚未")),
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
