"""Regression tests for #192: HTML headings must reach ``section_path``.

``extract_html`` has an optional ``beautifulsoup4`` path and a tag-stripping
fallback, but ``beautifulsoup4`` was never declared, so the fallback always ran
and every HTML file became one flat paragraph: no headings, no section paths.
Downstream that is not cosmetic — T1's ``_same_scope`` compares
``section_path``, so two numbers from unrelated sections were reported at the
highest severity, and ``_local_context`` saw the whole document as the sentence.
"""

from __future__ import annotations

from pathlib import Path

from doc_harness.audit._vendor.tech_deai.extract_text import extract_html
from doc_harness.audit.facts import build_fact_graph

HTML = (
    "<h1>性能结果</h1><p>P95 延迟为 120 ms。</p>"
    "<h2>容量</h2><p>系统 QPS 为 1000。</p>"
    "<table><tr><th>节点</th><th>可用性</th></tr>"
    "<tr><td>核心</td><td>99.9%</td></tr></table>"
)


def test_extract_html_keeps_headings_as_blocks() -> None:
    headings = [
        (block["level"], block["text"]) for block in extract_html(HTML) if block["type"] == "heading"
    ]
    assert headings == [(1, "性能结果"), (2, "容量")]


def test_html_facts_carry_the_heading_section(tmp_path: Path) -> None:
    source = tmp_path / "doc.html"
    source.write_text(HTML, encoding="utf-8")
    graph = build_fact_graph(source)
    sections = {fact.text: tuple(fact.section_path) for fact in graph.facts}
    assert sections["120"] == ("性能结果",)
    assert sections["1000"] == ("性能结果", "容量")
    # A table cell is still skipped content, not a fact borrowed by its section.
    assert "99.9" not in sections
    table_lines = [line for line in graph.limitations if line.startswith("table content is not extracted")]
    assert len(table_lines) == 1
    assert "2 table row(s) with 4 cell(s) were skipped" in table_lines[0]
