from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_fact_graph
from doc_harness.audit.facts import equivalent
from doc_harness.audit.ingest import extract


def _facts(text: str):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "doc.md"
        path.write_text(text, encoding="utf-8")
        extracted, _ = extract(path)
        return build_fact_graph(path, text=extracted), extracted


def test_fact_v2_slots_and_exact_spans() -> None:
    graph, text = _facts(
        "# 方案\n\n"
        "P95 延迟为 1000 ms，QPS 从 1000 提升到 2000。\n"
        "3万用户，1.5亿元预算，30‰ 增长。\n"
        "100 元，100 元素。\n"
        "3-5 MB/s 与 3-5 s。\n"
        "2026年3月上线，Q3 复核，11月回滚。\n"
        "不需要备份。不应该删除。不可删除。\n"
        "数据来源：https://example.com/a\n"
    )
    values = {fact.value for fact in graph.facts}
    assert "1000" in values and "2000" in values
    assert "30000" in values
    assert "150000000" in values
    assert "0.03" in values
    assert "2026-03" in values and "Q3" in values and "M11" in values
    assert "not_required" in {fact.modality for fact in graph.facts}
    assert "prohibited" in {fact.modality for fact in graph.facts}
    assert any(fact.source.startswith("url:") for fact in graph.facts)
    assert any(fact.metric == "P95" for fact in graph.facts)
    for fact in graph.facts:
        assert fact.span.span_quality == "exact"
        assert text[fact.span.start : fact.span.end] == fact.span.text


def test_fact_v2_units_dates_and_sources_do_not_collapse() -> None:
    graph1, _ = _facts("系统延迟 1000 ms。\n")
    graph2, _ = _facts("系统延迟 1 s。\n")
    assert equivalent(graph1.facts[0], graph2.facts[0])

    graph3, _ = _facts("预算 100 元。\n")
    graph4, _ = _facts("元素 100 元素。\n")
    assert not equivalent(graph3.facts[0], graph4.facts[0])

    graph5, _ = _facts("吞吐 3-5 MB/s。\n")
    graph6, _ = _facts("延迟 3-5 s。\n")
    assert not equivalent(graph5.facts[0], graph6.facts[0])

    graph7, _ = _facts("2026年3月上线。\n")
    graph8, _ = _facts("Q3 复核。\n")
    assert not equivalent(graph7.facts[0], graph8.facts[0])


def test_fact_v2_negation_context_is_preserved() -> None:
    graph1, _ = _facts("系统不应停机。\n")
    graph2, _ = _facts("用户不应删除。\n")
    neg1 = next(fact for fact in graph1.facts if fact.kind == "negation")
    neg2 = next(fact for fact in graph2.facts if fact.kind == "negation")
    assert not equivalent(neg1, neg2)


def test_fact_v2_subject_and_modality_do_not_collapse() -> None:
    graph1, _ = _facts("系统A 延迟 100 ms。\n")
    graph2, _ = _facts("系统B 延迟 100 ms。\n")
    assert not equivalent(graph1.facts[0], graph2.facts[0])

    graph3, _ = _facts("不得 延迟 100 ms。\n")
    graph4, _ = _facts("必须 延迟 100 ms。\n")
    number3 = next(f for f in graph3.facts if f.kind == "number")
    number4 = next(f for f in graph4.facts if f.kind == "number")
    assert number3.modality == "prohibited"
    assert number4.modality == "required"
    assert not equivalent(number3, number4)


def test_percent_and_range_units_convert_safely() -> None:
    percent1, _ = _facts("增长 3%。\n")
    percent2, _ = _facts("增长 30‰。\n")
    assert equivalent(percent1.facts[0], percent2.facts[0])

    range1, _ = _facts("延迟 3-5 分钟。\n")
    range2, _ = _facts("延迟 180-300 s。\n")
    assert equivalent(range1.facts[0], range2.facts[0])


def test_html_comments_and_negation_spans() -> None:
    graph, _ = _facts("<!-- 延迟 999 ms -->\n不支持 100 条。\n")
    assert not any(fact.value == "999" for fact in graph.facts)
    negation = next(fact for fact in graph.facts if fact.kind == "negation")
    assert negation.span.text
    assert "不支持" in negation.span.text


def test_cjk_adjacent_numbers_and_metric_identity() -> None:
    graph, _ = _facts("延迟1000ms，增长20%。\n")
    assert any(fact.value == "1000" and fact.unit == "ms" for fact in graph.facts)
    assert any(fact.value == "0.2" for fact in graph.facts)

    p95, _ = _facts("P95 延迟 100 ms。\n")
    p99, _ = _facts("P99 延迟 100 ms。\n")
    assert not equivalent(p95.facts[0], p99.facts[0])

    qps, _ = _facts("QPS 1000。\n")
    tps, _ = _facts("TPS 1000。\n")
    assert not equivalent(qps.facts[0], tps.facts[0])


def test_money_magnitudes_and_range_units() -> None:
    range_wan, _ = _facts("预算 3-5万元。\n")
    range_yuan, _ = _facts("预算 3-5元。\n")
    assert range_wan.facts[0].value == "30000..50000"
    assert not equivalent(range_wan.facts[0], range_yuan.facts[0])

    spaced_wan, _ = _facts("预算 3 万元。\n")
    spaced_yuan, _ = _facts("预算 3 元。\n")
    assert spaced_wan.facts[0].value == "30000"
    assert not equivalent(spaced_wan.facts[0], spaced_yuan.facts[0])

    mb, _ = _facts("吞吐 3-5 MB/s。\n")
    gb, _ = _facts("吞吐 3-5 GB/s。\n")
    assert not equivalent(mb.facts[0], gb.facts[0])

    kg, _ = _facts("重量 3-5 kg。\n")
    gram, _ = _facts("重量 3-5 g。\n")
    assert not equivalent(kg.facts[0], gram.facts[0])


def test_wan_users_and_plain_users_are_not_equivalent() -> None:
    wan, _ = _facts("3 万用户。\n")
    plain, _ = _facts("3 用户。\n")
    assert wan.facts[0].value == "30000"
    assert plain.facts[0].value == "3"
    assert not equivalent(wan.facts[0], plain.facts[0])


def test_range_in_ms_preserves_unit() -> None:
    graph, _ = _facts("范围 1000-2000 ms。\n")
    assert any(fact.value == "1000..2000" and fact.unit == "ms" for fact in graph.facts)


def test_block_offsets_are_block_local_for_second_sentence() -> None:
    text = "# 标题\n\n第一句。延迟 120 ms。\n"
    graph, _ = _facts(text)
    fact = next(item for item in graph.facts if item.kind == "number" and item.unit == "ms")
    block_start = text.index("第一句")
    start = text.index("120") - block_start
    assert block_start > 0
    assert fact.span.block_offset_start == start
    assert fact.span.block_offset_end == start + 3
