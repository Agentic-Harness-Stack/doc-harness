from __future__ import annotations

import json
from pathlib import Path

from doc_harness.audit import (
    build_rewrite_plan,
    execute_plan,
    rewrite_document,
    verify_rewrite,
)
from doc_harness.audit.cli import main
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.ingest import extract
from doc_harness.contracts import RewritePlan, RewriteResult, RewriteUnit


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _run(tmp_path: Path, source: str, candidate: str):
    source_path = _write(tmp_path, "source.md", source)
    candidate_path = _write(tmp_path, "candidate.md", candidate)
    return rewrite_document(source_path, candidate_path), source_path, candidate_path


def test_formatting_only_rewrite_passes(tmp_path: Path) -> None:
    result, source_path, _ = _run(
        tmp_path,
        "QPS 从 1000 提升到 2000。\n",
        "QPS 从 1000 提升到 2000。\n",
    )
    assert result.verification.verdict == "pass"
    assert not result.verification.blocked
    assert source_path.read_text(encoding="utf-8") == "QPS 从 1000 提升到 2000。\n"


def test_equivalent_unit_rewrite_passes(tmp_path: Path) -> None:
    result, _, _ = _run(tmp_path, "延迟 1000 ms。\n", "延迟 1 s。\n")
    assert result.verification.verdict in {"pass", "warn"}
    assert not result.verification.blocked


def test_number_date_unit_negation_and_range_mutations_fail(tmp_path: Path) -> None:
    cases = [
        ("QPS 为 1000。\n", "QPS 为 3000。\n"),
        ("上线日期 2026-03-01。\n", "上线日期 2026-04-01。\n"),
        ("延迟 1000 ms。\n", "延迟 1000 s。\n"),
        ("不允许删除。\n", "允许删除。\n"),
        ("延迟 3-5 分钟。\n", "延迟 30-50 分钟。\n"),
    ]
    for source, candidate in cases:
        result, _, _ = _run(tmp_path, source, candidate)
        assert result.verification.blocked, (source, result.verification.reasons)


def test_plan_is_deterministic_and_result_serializable(tmp_path: Path) -> None:
    source = _write(tmp_path, "source.md", "QPS 为 1000。\n")
    candidate = _write(tmp_path, "candidate.md", "QPS 为 1000。\n")
    first = rewrite_document(source, candidate)
    second = rewrite_document(source, candidate)
    assert first.plan.plan_id == second.plan.plan_id
    assert first.draft.draft_id == second.draft.draft_id
    assert RewriteResult.from_dict(first.to_dict()).verification.verdict == first.verification.verdict


def test_executor_rejects_overlap_and_quote_mismatch(tmp_path: Path) -> None:
    source_path = _write(tmp_path, "source.md", "abcdef\n")
    source_text = "abcdef\n"
    fact_graph = build_fact_graph(source_path)
    plan = RewritePlan(
        plan_id="RP-test",
        document=fact_graph.document,
        units=[
            RewriteUnit(unit_id="U1", level="L1", start=0, end=2, original="ab", replacement="XX"),
            RewriteUnit(unit_id="U2", level="L1", start=1, end=3, original="bc", replacement="YY"),
            RewriteUnit(unit_id="U3", level="L1", start=4, end=6, original="bad", replacement="ZZ"),
        ],
    )
    draft = execute_plan(source_text, plan)
    assert "U1" in draft.applied_unit_ids
    assert "U2" in draft.rejected_units
    assert "U3" in draft.rejected_units


def test_cli_rewrite_and_review_are_read_only(tmp_path: Path) -> None:
    source = _write(tmp_path, "source.md", "QPS 为 1000。\n")
    candidate = _write(tmp_path, "candidate.md", "QPS 为 3000。\n")
    original = source.read_bytes()
    output = tmp_path / "result.json"
    assert main(["rewrite", str(source), "--candidate", str(candidate), "--json", str(output)]) == 1
    assert source.read_bytes() == original
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["verification"]["blocked"] is True

    review = tmp_path / "review.json"
    assert main(["review", str(source), "--json", str(review)]) == 0
    assert review.exists()


def test_plan_and_verification_helpers(tmp_path: Path) -> None:
    source = _write(tmp_path, "source.md", "QPS 为 1000。\n")
    source_text, _ = extract(source)
    plan = build_rewrite_plan(source, "QPS 为 3000。\n", text=source_text)
    draft = execute_plan(source_text, plan)
    verification = verify_rewrite(source, draft.text, plan)
    assert verification.blocked
    assert plan.units


def test_same_start_delete_insert_and_insertion_order(tmp_path: Path) -> None:
    source_path = _write(tmp_path, "source.md", "abcdef\n")
    fact_graph = build_fact_graph(source_path)
    plan = RewritePlan(
        plan_id="RP-order",
        document=fact_graph.document,
        units=[
            RewriteUnit(unit_id="del", level="L1", start=2, end=4, original="cd", replacement=""),
            RewriteUnit(unit_id="ins", level="L1", start=2, end=2, original="", replacement="Z"),
            RewriteUnit(unit_id="one", level="L1", start=5, end=5, original="", replacement="1"),
            RewriteUnit(unit_id="two", level="L1", start=5, end=5, original="", replacement="2"),
        ],
    )
    assert execute_plan("abcdef\n", plan).text == "abZe12f\n"


def test_rejected_units_block_verification(tmp_path: Path) -> None:
    source_path = _write(tmp_path, "source.md", "abcdef\n")
    fact_graph = build_fact_graph(source_path)
    plan = RewritePlan(
        plan_id="RP-rejected",
        document=fact_graph.document,
        units=[
            RewriteUnit(unit_id="quote", level="L3", start=0, end=2, original="XX", replacement="YY"),
            RewriteUnit(unit_id="oor", level="L3", start=99, end=100, original="z", replacement="w"),
        ],
    )
    draft = execute_plan("abcdef\n", plan)
    verification = verify_rewrite(source_path, draft.text, plan, rejected_units=draft.rejected_units)
    assert verification.blocked
    assert "rejected units" in " ".join(verification.reasons)


def test_relative_date_percent_and_condition_edges(tmp_path: Path) -> None:
    relative, _, _ = _run(tmp_path, "今天上线。\n", "昨天上线。\n")
    assert relative.verification.blocked

    percent, _, _ = _run(tmp_path, "增长 35%。\n", "增长 350‰。\n")
    assert not percent.verification.blocked

    condition, _, _ = _run(tmp_path, "如果失败，回滚。\n", "如果失败, 回滚。\n")
    assert not condition.verification.blocked


def test_verify_rewrite_derives_rejected_units_by_default(tmp_path: Path) -> None:
    source_path = _write(tmp_path, "source.md", "abcdef\n")
    fact_graph = build_fact_graph(source_path)
    plan = RewritePlan(
        plan_id="RP-default-rejected",
        document=fact_graph.document,
        units=[RewriteUnit(unit_id="bad", level="L3", start=0, end=2, original="XX", replacement="YY")],
    )
    draft = execute_plan("abcdef\n", plan)
    verification = verify_rewrite(source_path, draft.text, plan)
    assert verification.blocked
    assert "rejected units" in " ".join(verification.reasons)


def test_changed_fact_pairs_by_metric_not_position(tmp_path: Path) -> None:
    result, _, _ = _run(
        tmp_path,
        "# 性能\n\nP95 120 ms / P99 180 ms\n",
        "# 性能\n\nP95 120 ms / P99 200 ms\n",
    )
    drift = next(item for item in result.verification.fact_drifts if item.before == "180 ms")
    assert drift.after == "200 ms"
    assert drift.reason == "changed"
    assert all(item.after != "120 ms" for item in result.verification.fact_drifts if item.before == "180 ms")


def test_dropped_fact_is_missing_not_paired_with_unrelated_fact(tmp_path: Path) -> None:
    result, _, _ = _run(
        tmp_path,
        "# 性能\n\nP95 120 ms / P99 180 ms\n",
        "# 性能\n\nP95 120 ms\n",
    )
    drift = next(item for item in result.verification.fact_drifts if item.before == "180 ms")
    assert drift.after == ""
    assert drift.reason == "missing"
