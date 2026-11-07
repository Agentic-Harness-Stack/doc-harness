from __future__ import annotations

from doc_harness.audit.facts.units import (
    canonical_date,
    modality,
    negation,
    parse_number,
    unit_from_prefix,
)


def test_number_magnitudes_and_chinese_numerals() -> None:
    assert parse_number("3万") == 30000
    assert parse_number("1.5亿") == 150000000
    assert parse_number("三万") == 30000
    assert parse_number("1,000") == 1000


def test_units_are_anchored_and_ambiguity_is_conservative() -> None:
    assert unit_from_prefix("ms")[:2] == ("ms", "time")
    assert unit_from_prefix("分钟")[:2] == ("min", "time")
    assert unit_from_prefix("MB/s")[:2] == ("MB/s", "data_rate")
    assert unit_from_prefix("公里和")[:2] == ("km", "length")
    assert unit_from_prefix("元素")[:2] == ("", "")
    assert unit_from_prefix("元")[:2] == ("CNY", "money")
    assert unit_from_prefix("MB")[:2] == ("MB", "data")
    assert unit_from_prefix("Mbps")[:2] == ("Mbps", "data_rate")
    assert unit_from_prefix("requests")[:2] == ("", "")


def test_dates_month_only_and_quarters_do_not_collide() -> None:
    assert canonical_date("2026年3月") == "2026-03"
    assert canonical_date("2026-03-01") == "2026-03-01"
    assert canonical_date("3月") == "M03"
    assert canonical_date("11月") == "M11"
    assert canonical_date("Q3") == "Q3"
    assert canonical_date("第三季度") == "Q3"
    assert canonical_date("2026-00").startswith("invalid:")
    assert canonical_date("2026-13-40").startswith("invalid:")


def test_modality_and_negation_cues() -> None:
    assert modality("不可删除") == "prohibited"
    assert modality("不需要备份") == "not_required"
    assert modality("不应该删除") == "not_required"
    assert modality("必须上线") == "required"
    assert modality("可能失败") == "uncertain"
    assert negation("系统不应停机")[0] is True
    assert negation("系统可以停机")[0] is False
