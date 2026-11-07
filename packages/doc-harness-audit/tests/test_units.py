from __future__ import annotations

from doc_harness.audit.facts.units import (
    canonical_date,
    conditions,
    metric_from_context,
    modality,
    modality_cue,
    negation,
    parse_number,
    source_from_context,
    unit_from_prefix,
)
from doc_harness.audit.ledger.extract import build_ledger
from doc_harness.audit.ledger.rules import _parse_unit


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
    assert unit_from_prefix("km/h")[:2] == ("km/h", "speed")


def test_kmh_survives_ledger_path() -> None:
    ledger = build_ledger("inline.md", text="速度为 60 km/h。")
    units = [fact for fact in ledger.facts if fact.type == "unit"]
    assert any(fact.normalized == "km/h" for fact in units)
    number = next(fact for fact in ledger.facts if fact.type == "number")
    assert number.normalized == "60 km/h"
    assert _parse_unit(number) == "km/h"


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


def test_empty_numbers_and_case_sensitive_single_letter_units() -> None:
    assert parse_number("") is None
    assert parse_number("   ") is None
    assert unit_from_prefix("G")[:2] == ("", "")
    assert unit_from_prefix("S")[:2] == ("", "")
    assert unit_from_prefix("MB")[:2] == ("MB", "data")
    assert unit_from_prefix("mb")[:2] == ("MB", "data")


def test_invalid_month_only_and_double_negation() -> None:
    assert canonical_date("13月").startswith("invalid:")
    assert canonical_date("0月").startswith("invalid:")
    assert modality("不得不备份") == "required"
    assert modality("不能不备份") == "required"
    assert negation("未来三年增长")[0] is False
    assert negation("未雨绸缪")[0] is False
    assert negation("未完成")[0] is True


def test_source_metric_and_conditions_helpers() -> None:
    assert source_from_context("数据来源：https://example.com/a").startswith("url:")
    assert source_from_context("据某报告显示，增长 20%").startswith("attribution:")
    assert metric_from_context("P95 延迟为 200 ms", 10)[0] == "P95"
    assert conditions("如果流量翻倍，则需要扩容") == ["如果流量翻倍"]


def test_per_mille_and_mass_units() -> None:
    assert unit_from_prefix("‰")[:2] == ("‰", "percent")
    assert unit_from_prefix("kg")[:2] == ("kg", "mass")
    assert unit_from_prefix("g")[:2] == ("g", "mass")
    assert unit_from_prefix("MB/s")[:2] == ("MB/s", "data_rate")


def test_uppercase_units_and_double_negation_cue() -> None:
    assert unit_from_prefix("RPM")[:2] == ("rpm", "rate")
    assert unit_from_prefix("MS")[:2] == ("ms", "time")
    assert unit_from_prefix("MIN")[:2] == ("min", "time")
    assert unit_from_prefix("BPM")[:2] == ("bpm", "rate")
    assert unit_from_prefix("MBps")[:2] == ("Mbps", "data_rate")
    assert unit_from_prefix("MB/S")[:2] == ("MB/s", "data_rate")
    assert unit_from_prefix("KB/s")[:2] == ("KB/s", "data_rate")
    assert modality_cue("不能不备份")[1] == "required"
    assert modality_cue("不可不备份")[1] == "required"
