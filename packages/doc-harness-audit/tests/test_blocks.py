from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from doc_harness.audit import audit
from doc_harness.audit.engine import _hit_to_issue
from doc_harness.audit.ingest import build_block_map, extract, normalize_whitespace, quote_hash

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "blocks"


def _docx_with_table(path: Path, *, merge: bool = False) -> Path:
    import docx

    document = docx.Document()
    document.add_heading("表格文档", 1)
    document.add_paragraph("前言说明目标。")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "指标"
    table.cell(0, 1).text = "数值"
    table.cell(1, 0).text = "延迟"
    table.cell(1, 1).text = "100ms"
    if merge:
        table.cell(1, 0).merge(table.cell(1, 1))
    document.save(path)
    return path


def _docx_with_revision(path: Path) -> Path:
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    document = docx.Document()
    document.add_paragraph("修订说明。")
    paragraph = document.add_paragraph()
    paragraph.add_run("新增内容")
    paragraph.add_run("；删除内容")
    runs = paragraph.runs
    ins = OxmlElement("w:ins")
    ins.set(qn("w:id"), "1")
    paragraph._p.remove(runs[0]._r)
    ins.append(runs[0]._r)
    paragraph._p.append(ins)
    para = OxmlElement("w:del")
    para.set(qn("w:id"), "2")
    del_run = OxmlElement("w:r")
    del_text = OxmlElement("w:delText")
    del_text.text = "已删除内容"
    del_run.append(del_text)
    para.append(del_run)
    paragraph._p.append(para)
    document.save(path)
    return path


def _add_comment(path: Path) -> Path:
    comments = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:comment w:id="1" w:author="审阅者"><w:p><w:r><w:t>请补充数据来源。</w:t></w:r></w:p>'
        "</w:comment></w:comments>"
    )
    temp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            dst.writestr(item, src.read(item.filename))
        dst.writestr("word/comments.xml", comments)
    temp.replace(path)
    return path


@pytest.mark.parametrize(
    "path",
    [
        FIXTURES / "simple.md",
        FIXTURES / "cjk-emoji.txt",
        FIXTURES / "headings.md",
        FIXTURES / "duplicate.md",
        FIXTURES / "table.md",
    ],
    ids=lambda p: p.name,
)
def test_block_ids_and_offsets_are_stable(path: Path):
    first_text, first_raw = extract(path)
    second_text, second_raw = extract(path)
    first = build_block_map(first_text, first_raw)
    second = build_block_map(second_text, second_raw)
    assert [b.block_id for b in first.blocks] == [b.block_id for b in second.blocks]
    for block in first.blocks:
        assert 0 <= block.start <= block.end <= len(first_text)
        if block.anchored:
            assert first_text[block.start : block.end] == block.text


def test_section_path_follows_heading_hierarchy():
    text, raw = extract(FIXTURES / "headings.md")
    blocks = build_block_map(text, raw).blocks
    body = next(b for b in blocks if b.text == "正文乙。")
    assert body.section_path == ("一级", "二级甲", "三级")
    assert body.paragraph_index is not None


def test_cjk_emoji_offsets_are_code_points():
    text, raw = extract(FIXTURES / "cjk-emoji.txt")
    block_map = build_block_map(text, raw)
    hit_start = block_map.scan_text.index("100ms")
    anchor = block_map.locate(hit_start, hit_start + 5)
    assert anchor is not None
    assert text[anchor.start : anchor.end] == "100ms"
    assert "🚀" in text


def test_quote_hash_normalizes_whitespace():
    assert quote_hash("  赋能\n业务  ") == quote_hash("赋能 业务")
    assert quote_hash("赋能 业务") != quote_hash("赋能业务")


def test_markdown_table_row_is_anchored():
    text, raw = extract(FIXTURES / "table.md")
    block_map = build_block_map(text, raw)
    start = block_map.scan_text.index("100ms")
    anchor = block_map.locate(start, start + 5)
    assert anchor is not None
    assert text[anchor.start : anchor.end] == "100ms"


def test_docx_table_cell_locatable(tmp_path: Path):
    path = _docx_with_table(tmp_path / "table.docx")
    text, raw = extract(path)
    block_map = build_block_map(text, raw)
    start = block_map.scan_text.index("100ms")
    anchor = block_map.locate(start, start + 5)
    assert anchor is not None
    assert anchor.table_cell == "r1c1"
    assert any(b.type == "table" for b in block_map.blocks)
    assert any(b.type == "table_cell" and b.table_cell == "r1c1" for b in block_map.blocks)


def test_docx_merged_cell_locatable(tmp_path: Path):
    path = _docx_with_table(tmp_path / "merged.docx", merge=True)
    text, raw = extract(path)
    block_map = build_block_map(text, raw)
    start = block_map.scan_text.index("100ms")
    anchor = block_map.locate(start, start + 5)
    assert anchor is not None
    assert anchor.table_cell in {"r1c0", "r1c1"}
    assert "100ms" in text[anchor.start : anchor.end]


def test_docx_comments_and_revisions_become_blocks(tmp_path: Path):
    path = _add_comment(_docx_with_revision(tmp_path / "annotated.docx"))
    text, raw = extract(path)
    types = {block["type"] for block in raw}
    assert {"comment", "revision"} <= types
    assert "请补充数据来源。" in text
    assert "已删除内容" in text


def test_engine_fills_exact_block_span():
    report = audit(FIXTURES / "roadmap.md", genre="proposal")
    spans = [issue["span"] for issue in report["issues"] if issue.get("span")]
    assert spans
    exact = [span for span in spans if span["span_quality"] == "exact"]
    assert exact
    for span in exact:
        assert span["block_id"].startswith("blk-")
        assert span["quote_hash"]
        assert span["block_offset_start"] is not None
        assert span["block_offset_end"] >= span["block_offset_start"]


def test_engine_degrades_instead_of_faking_anchor():
    block_map = build_block_map("别的文本。", [{"type": "paragraph", "text": "真实文本。"}])
    issue = _hit_to_issue(
        {"name": "测试", "severity": "medium", "context": "真实文本", "start": 0, "end": 4},
        1,
        block_map,
    )
    assert issue.span is not None
    assert issue.span.span_quality == "degraded"
    assert issue.span.block_id == ""
    assert issue.span.quote_hash
    assert normalize_whitespace(issue.span.text) == "真实文本"
