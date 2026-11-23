"""Regression tests for #174: a table-only document must not read as clean.

Table rows and cells never become facts or claims, so the graphs and the truth
report have to say so in ``limitations``. Without that line a report full of
zeros is indistinguishable from "the tables were audited and found consistent".
"""

from __future__ import annotations

from pathlib import Path

from doc_harness.audit._vendor.tech_deai.extract_text import extract_html, extract_markdown
from doc_harness.audit.claims import build_claim_graph
from doc_harness.audit.facts import build_fact_graph
from doc_harness.audit.ingest.blocks import Block, BlockMap, table_shape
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


def _cell(text: str, address: str, block_id: str) -> Block:
    return Block(type="table_cell", block_id=block_id, start=0, end=1, text=text, table_cell=address)


def _row(text: str, block_id: str = "R0") -> Block:
    return Block(type="table_row", block_id=block_id, start=0, end=len(text), text=text)


def test_table_shape_counts_every_structured_table_separately() -> None:
    """Cell addresses restart per table, so two 2x2 tables are 4 rows, 8 cells."""
    blocks = [
        Block(type="table", block_id="T1", start=0, end=10, text="t"),
        _cell("a", "r0c0", "C1"),
        _cell("b", "r0c1", "C2"),
        _cell("a", "r1c0", "C3"),
        _cell("b", "r1c1", "C4"),
        Block(type="paragraph", block_id="P1", start=10, end=12, text="prose"),
        Block(type="table", block_id="T2", start=12, end=22, text="t"),
        _cell("a", "r0c0", "C5"),
        _cell("b", "r0c1", "C6"),
        _cell("a", "r1c0", "C7"),
        _cell("b", "r1c1", "C8"),
    ]
    assert table_shape(blocks) == (4, 8)


def test_table_shape_counts_repeated_cell_block_ids_once() -> None:
    """One block per cell: a duplicated id is the same cell, not a second one."""
    blocks = [_cell("a", "r0c0", "C1"), _cell("a", "r0c0", "C1"), _cell("b", "r1c0", "C2")]
    assert table_shape(blocks) == (2, 2)


def test_table_shape_skips_the_one_dash_alignment_row() -> None:
    blocks = [_row("| a | b |", "R1"), _row("| - | :-: |", "R2"), _row("| c | d |", "R3")]
    assert table_shape(blocks) == (2, 4)


def test_table_shape_counts_a_blank_row_but_not_its_empty_cells() -> None:
    blocks = [_row("| a | b |", "R1"), _row("| | |", "R2")]
    assert table_shape(blocks) == (2, 2)


def test_table_shape_does_not_split_escaped_pipes_or_inline_code() -> None:
    blocks = [_row(r"| a \| b | c |", "R1"), _row("| `A|B` | c |", "R2")]
    assert table_shape(blocks) == (2, 4)


def test_html_tables_are_counted_not_silently_clean(tmp_path: Path) -> None:
    """`tr` loses cell boundaries unless they are kept, so an HTML table used to count as 0."""
    source = _write(
        tmp_path / "table.html",
        "<h1>结果</h1><table><tr><th>节点</th><th>可用性</th></tr><tr><td>核心</td><td>99.9%</td></tr></table>",
    )
    graph = build_fact_graph(source)
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "2 table row(s) with 4 cell(s) were skipped" in table_lines[0]


def test_table_shape_keeps_a_multi_backtick_span_together() -> None:
    blocks = [_row("| ``A|B`` | c |", "R1")]
    assert table_shape(blocks) == (1, 2)


def test_table_shape_counts_a_dash_only_data_row() -> None:
    """Only the header position and the row below it can be a delimiter."""
    blocks = [_row("| a | b |", "R1"), _row("| --- | --- |", "R2"), _row("| - | - |", "R3")]
    assert table_shape(blocks) == (2, 4)


def test_table_shape_does_not_count_empty_structured_cells() -> None:
    blocks = [_cell("a", "r0c0", "C1"), _cell("  ", "r0c1", "C2"), _cell("c", "r1c0", "C3")]
    assert table_shape(blocks) == (2, 2)


def test_html_cell_containing_a_pipe_stays_one_cell(tmp_path: Path) -> None:
    source = _write(
        tmp_path / "pipe.html",
        "<table><tr><th>A</th><th>B</th></tr><tr><td>a|b</td><td>1</td></tr></table>",
    )
    graph = build_fact_graph(source)
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "2 table row(s) with 4 cell(s) were skipped" in table_lines[0]


def test_table_shape_separates_adjacent_markdown_tables(tmp_path: Path) -> None:
    """A blank line emits no block, so both tables' rows arrive in one run."""
    source = _write(
        tmp_path / "two-tables.md",
        "| a | b |\n| --- | --- |\n| 1 | 2 |\n\n| c | d |\n| --- | --- |\n| 3 | 4 |\n",
    )
    graph = build_fact_graph(source)
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "4 table row(s) with 8 cell(s) were skipped" in table_lines[0]


def test_table_shape_treats_an_unmatched_backtick_as_text() -> None:
    blocks = [_row("| a ` b | c |", "R1")]
    assert table_shape(blocks) == (1, 2)


def test_html_cell_with_a_backslash_or_backtick_stays_one_cell(tmp_path: Path) -> None:
    """These two cells only stay one cell because the extractor escapes each char.

    ``a\\|b`` pins the backslash doubling (without it the added escape pairs with
    the source backslash and frees the pipe) and ``a` ``/`` b` `` pins the backtick
    escape (unescaped they pair into one span that swallows the separator). A cell
    like ``a\\b`` pins neither: it counts the same however the escapes are written.
    """
    source = _write(
        tmp_path / "chars.html",
        "<table><tr><th>A</th><th>B</th></tr><tr><td>a\\|b</td><td>1</td></tr><tr><td>a`</td><td>b`</td></tr></table>",
    )
    graph = build_fact_graph(source)
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "3 table row(s) with 6 cell(s) were skipped" in table_lines[0]


def test_table_shape_counts_two_tables_split_by_a_caption_line() -> None:
    """A caption line is a paragraph, not a blank line: it still ends the table."""
    text = "| a | b |\n| --- | --- |\n| 1 | 2 |\nTable 1: caption\n| c | d |\n| --- | --- |\n| 3 | 4 |\n"
    blocks = BlockMap(text, extract_markdown(text)).blocks
    ids = [block.table_id for block in blocks if block.type == "table_row"]
    assert ids[:3] != ids[3:], "the second table must not resume the first one's run"
    assert table_shape(blocks) == (4, 8)


def test_table_shape_counts_two_tables_split_by_a_fence() -> None:
    text = "| a | b |\n| --- | --- |\n| 1 | 2 |\n```\ncode\n```\n| c | d |\n| --- | --- |\n| 3 | 4 |\n"
    blocks = BlockMap(text, extract_markdown(text)).blocks
    assert table_shape(blocks) == (4, 8)


def test_table_shape_closes_a_code_span_on_an_escaped_backtick() -> None:
    """A backslash is literal inside a code span, so the next backtick closes it."""
    blocks = [_row(r"| `C:\` | 5 |", "R1")]
    assert table_shape(blocks) == (1, 2)


def test_table_shape_counts_an_html_dash_row_at_the_header_position() -> None:
    """HTML has no delimiter rows, so a ``<td>-</td>`` row is content, however early."""
    blocks = [_row("| - | - |", "R1"), _row("| a | b |", "R2"), _row("| 1 | 2 |", "R3")]
    blocks = [
        Block(type="table_row", block_id=block.block_id, start=0, end=1, text=block.text, table_id="html-table-1")
        for block in blocks
    ]
    assert table_shape(blocks) == (3, 6)


def test_html_tables_do_not_share_one_row_run(tmp_path: Path) -> None:
    """Adjacent tables share no block between them, so only an id can split the run."""
    source = _write(
        tmp_path / "two-html-tables.html",
        "<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>"
        "<table><tr><th>C</th><th>D</th></tr><tr><td>3</td><td>4</td></tr></table>",
    )
    ids = [block["table"] for block in extract_html(source.read_text(encoding="utf-8")) if block["type"] == "table_row"]
    assert ids == ["html-table-1", "html-table-1", "html-table-2", "html-table-2"]
    graph = build_fact_graph(source)
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "4 table row(s) with 8 cell(s) were skipped" in table_lines[0]
