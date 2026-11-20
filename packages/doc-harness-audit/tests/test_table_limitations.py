"""Regression tests for #174: a table-only document must not read as clean.

Table rows and cells never become facts or claims, so the graphs and the truth
report have to say so in ``limitations``. Without that line a report full of
zeros is indistinguishable from "the tables were audited and found consistent".
"""

from __future__ import annotations

from pathlib import Path

from doc_harness.audit.claims import build_claim_graph
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.ingest.blocks import Block, table_shape
from doc_harness.audit.truth import build_truth_report

TABLE_ONLY = "# 结果\n\n| 节点 | 可用性 |\n| --- | --- |\n| 核心 | 99.9% |\n| 边缘 | 99.9% |\n"
PROSE = "# 结果\n\n所有节点均达到 99.9% 可用性。\n"


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_table_only_fact_graph_declares_the_gap(tmp_path: Path) -> None:
    source = _write(tmp_path / "table.md", TABLE_ONLY)
    graph = build_fact_graph(source)
    assert graph.facts == []
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    # The count is what tells a reader the table was seen and skipped, not absent.
    assert "3 table row(s) with 6 cell(s) were skipped" in table_lines[0]


def test_prose_fact_graph_keeps_the_gap_line_without_a_count(tmp_path: Path) -> None:
    source = _write(tmp_path / "prose.md", PROSE)
    graph = build_fact_graph(source)
    assert graph.facts, "prose fixture is the positive control for extraction"
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert table_lines == [
        "table content is not extracted: table rows and cells never become facts, "
        "so a clean report does not mean tables were audited"
    ]


def test_table_only_claim_graph_declares_the_gap(tmp_path: Path) -> None:
    source = _write(tmp_path / "table.md", TABLE_ONLY)
    graph = build_claim_graph(source)
    assert graph.claims == []
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "3 table row(s) with 6 cell(s) were skipped" in table_lines[0]


def test_truth_report_declares_the_gap(tmp_path: Path) -> None:
    source = _write(tmp_path / "table.md", TABLE_ONLY)
    report = build_truth_report(source)
    table_lines = [line for line in report.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "cannot be read as audited" in table_lines[0]


def test_table_shape_reads_structured_cell_addresses() -> None:
    """DOCX-style block maps surface ``r<row>c<col>`` cells instead of rows."""
    blocks = [
        Block(type="table", block_id="B1", start=0, end=10, text="t"),
        Block(type="table_cell", block_id="C1", start=0, end=1, text="a", table_cell="r0c0"),
        Block(type="table_cell", block_id="C2", start=1, end=2, text="b", table_cell="r0c1"),
        Block(type="table_cell", block_id="C3", start=2, end=3, text="c", table_cell="r1c0"),
        Block(type="table_cell", block_id="C4", start=3, end=4, text="d", table_cell="r1c1"),
    ]
    assert table_shape(blocks) == (2, 4)


def test_table_shape_ignores_rule_rows_and_prose() -> None:
    prose = [Block(type="paragraph", block_id="P1", start=0, end=5, text="P95 延迟为 120 ms。")]
    assert table_shape(prose) == (0, 0)
    rule_only = [Block(type="table_row", block_id="R1", start=0, end=9, text="| --- | --- |")]
    assert table_shape(rule_only) == (0, 0)
