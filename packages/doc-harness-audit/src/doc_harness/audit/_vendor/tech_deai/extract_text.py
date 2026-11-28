#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Doc-Harness contributors
# SPDX-License-Identifier: Apache-2.0
"""把 docx / md / txt / html 提取为保留段落边界的纯文本或结构化 JSON。

设计目标：
- docx 的每个段落之间插入空行，避免下游扫描器把整篇误判为一段。
- 保留标题、列表、表格、引用等块类型，供诊断使用。
- 不依赖第三方库也能处理 txt/md；docx 需要 python-docx（工作区已安装）。

用法：
    python3 extract_text.py <输入文件> [--out 输出文件] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Document-only scope (D13): no PPTX/XLSX parser and no silent fall-through.
WRITABLE_SUFFIXES = frozenset({".docx", ".md", ".markdown", ".txt", ".text", ".html", ".htm"})
READ_ONLY_SUFFIXES = frozenset({".pdf"})

_HTML_TR_RE = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
_HTML_CELL_RE = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.IGNORECASE | re.DOTALL)
_HTML_TABLE_RE = re.compile(r"<table\b", re.IGNORECASE)


def _clean(s: str) -> str:
    s = s.replace("\u00a0", " ").replace("\u3000", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def _heading_level(style_name: str) -> int:
    if not style_name:
        return 0
    lower = style_name.lower()
    m = re.search(r"(?:heading|标题)\s*(\d+)", lower)
    if m:
        return min(6, max(1, int(m.group(1))))
    if "title" in lower or "标题" in style_name:
        return 1
    return 0


def _guess_heading_level(text: str) -> int:
    """没有套用标题样式时，用编号形态猜标题层级。

    中文技术文档常见“2.4 核心价值”“2.4.1 打破壁垒”“第三章 …”“一、…”等
    手写编号，样式往往仍是正文。这里只做保守识别，避免把“3 个方面”之类
    的正文误判为标题。
    """
    t = text.strip()
    m = re.match(r"^(\d+(?:\.\d+){0,5})[.、\s]+[\u4e00-\u9fffA-Za-z]", t)
    if m and len(t) <= 80:
        return min(6, max(1, m.group(1).count(".") + 1))
    m = re.match(r"^第[一二三四五六七八九十百零〇]+[章节篇部分]\s*", t)
    if m and len(t) <= 80:
        return 1
    m = re.match(r"^[一二三四五六七八九十]+、\s*", t)
    if m and len(t) <= 60:
        return 2
    m = re.match(r"^[（(][一二三四五六七八九十]+[）)]\s*", t)
    if m and len(t) <= 60:
        return 3
    return 0


def _docx_annotations(path: Path) -> list[dict]:
    """Read comments and tracked insertions/deletions with lxml.

    python-docx does not expose either API. The blocks are appended after the
    body so they remain visible to downstream scanning; their anchors are
    approximate because Word does not give text offsets.
    """
    import zipfile

    from lxml import etree  # type: ignore

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    out: list[dict] = []
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if "word/comments.xml" in names:
                root = etree.fromstring(archive.read("word/comments.xml"))
                for comment in root.iter():
                    if local(comment.tag) != "comment":
                        continue
                    text = _clean("".join(t.text or "" for t in comment.iter() if local(t.tag) == "t"))
                    if text:
                        out.append(
                            {
                                "type": "comment",
                                "text": text,
                                "author": comment.get(
                                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}author", ""
                                ),
                            }
                        )
            if "word/document.xml" in names:
                root = etree.fromstring(archive.read("word/document.xml"))
                for node in root.iter():
                    kind = local(node.tag)
                    if kind not in {"ins", "del"}:
                        continue
                    text = _clean("".join(t.text or "" for t in node.iter() if local(t.tag) in {"t", "delText"}))
                    if text:
                        out.append({"type": "revision", "text": text, "revision": kind})
    except Exception:
        return out
    return out


def extract_docx(path: Path) -> list[dict]:
    try:
        import docx  # type: ignore
        from docx.table import Table  # type: ignore
        from docx.text.paragraph import Paragraph  # type: ignore
        from docx.oxml.ns import qn  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("需要 python-docx 才能读取 docx") from exc

    document = docx.Document(str(path))
    blocks: list[dict] = []

    def iter_block_items(parent):
        if hasattr(parent, "element") and hasattr(parent.element, "body"):
            parent_elm = parent.element.body
        elif hasattr(parent, "_tc"):
            parent_elm = parent._tc
        else:
            parent_elm = parent._element
        for child in parent_elm.iterchildren():
            if child.tag == qn("w:p"):
                yield Paragraph(child, parent)
            elif child.tag == qn("w:tbl"):
                yield Table(child, parent)

    for item in iter_block_items(document):
        if isinstance(item, Paragraph):
            text = _clean(item.text)
            if not text:
                continue
            level = _heading_level(getattr(item.style, "name", "") or "")
            if not level:
                level = _guess_heading_level(text)
            if level:
                blocks.append({"type": "heading", "level": level, "text": text})
            elif text.startswith(("- ", "* ", "+ ")):
                blocks.append({"type": "list_item", "text": text})
            else:
                blocks.append({"type": "paragraph", "text": text})
        elif isinstance(item, Table):
            rows = []
            for row in item.rows:
                cells = [_clean(c.text).replace("\n", " ") for c in row.cells]
                if any(cells):
                    rows.append(cells)
            if rows:
                blocks.append({"type": "table", "rows": rows})
    blocks.extend(_docx_annotations(path))
    return blocks


def extract_markdown(text: str) -> list[dict]:
    blocks: list[dict] = []
    lines = text.splitlines()
    in_code = False
    code_buf: list[str] = []
    para_buf: list[str] = []
    table_count = 0
    in_table = False

    def flush_para():
        nonlocal para_buf
        if para_buf:
            merged = _clean(" ".join(para_buf))
            if merged:
                blocks.append({"type": "paragraph", "text": merged})
            para_buf = []

    for line in lines:
        if line.strip().startswith("```"):
            if in_code:
                blocks.append({"type": "code", "text": "\n".join(code_buf)})
                code_buf = []
                in_code = False
                # A table cannot continue across a fence: the next pipe row starts
                # a new table, not the one before the block.
                in_table = False
            else:
                flush_para()
                in_code = True
                # Same on the way in: the fence ends the table it follows.
                in_table = False
            continue
        if in_code:
            code_buf.append(line)
            continue
        if not line.strip():
            flush_para()
            in_table = False
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush_para()
            in_table = False
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": _clean(m.group(2))})
            continue
        if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line):
            flush_para()
            in_table = False
            blocks.append({"type": "list_item", "text": _clean(re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line))})
            continue
        if line.lstrip().startswith(">"):
            flush_para()
            in_table = False
            blocks.append({"type": "quote", "text": _clean(line.lstrip()[1:])})
            continue
        if re.match(r"^\s*\|.*\|\s*$", line):
            flush_para()
            if not in_table:
                table_count += 1
                in_table = True
            blocks.append({"type": "table_row", "text": _clean(line), "table": f"md-table-{table_count}"})
            continue
        # Prose between pipe rows (a caption, a stray paragraph) ends the table, so
        # a table after it gets its own id instead of resuming this one's run.
        in_table = False
        para_buf.append(line)
    flush_para()
    if code_buf:
        blocks.append({"type": "code", "text": "\n".join(code_buf)})
    return blocks


def _table_cell_text(fragment: str) -> str:
    """Cell text with the characters a table row uses as syntax escaped.

    A cell that contains ``|`` or a backtick would otherwise be re-read as a cell
    separator or as code-span syntax downstream, so it is escaped here and stays
    one cell (and one cell's worth of code).
    """
    text = _clean(re.sub(r"<[^>]+>", " ", fragment))
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("`", "\\`")


def _html_paragraph_blocks(fragment: str) -> list[dict]:
    plain = re.sub(r"<[^>]+>", " ", fragment)
    lines = (_clean(part) for part in re.split(r"\n+", plain))
    return [{"type": "paragraph", "text": line} for line in lines if line]


def _html_blocks_without_parser(text: str) -> list[dict]:
    """Fallback when bs4 is unavailable: keep table rows, prose as paragraphs.

    Flattening ``<tr>`` into the same paragraph as its surroundings loses the cell
    boundaries the audit reports as skipped content, so rows are lifted out in
    document order and rebuilt with the same pipe shape markdown uses.
    """
    blocks: list[dict] = []
    cursor = 0
    table_count = 0
    for match in _HTML_TR_RE.finditer(text):
        gap = text[cursor : match.start()]
        blocks.extend(_html_paragraph_blocks(gap))
        # Count the tables opened since the previous row so each table's rows
        # share an id of their own instead of one document-wide run.
        table_count += len(_HTML_TABLE_RE.findall(gap))
        cell_texts = [_table_cell_text(cell) for cell in _HTML_CELL_RE.findall(match.group(1))]
        if any(cell_texts):
            blocks.append(
                {
                    "type": "table_row",
                    "text": "| " + " | ".join(cell_texts) + " |",
                    "table": f"html-table-{table_count or 1}",
                }
            )
        cursor = match.end()
    blocks.extend(_html_paragraph_blocks(text[cursor:]))
    return blocks


def extract_html(text: str) -> list[dict]:
    try:
        from bs4 import BeautifulSoup  # type: ignore
    except Exception:
        return _html_blocks_without_parser(text)
    soup = BeautifulSoup(text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    blocks: list[dict] = []
    table_count = 0
    table_index: dict[int, int] = {}
    for el in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "tr"]):
        txt = _clean(el.get_text(" ", strip=True))
        if not txt:
            continue
        if el.name.startswith("h"):
            blocks.append({"type": "heading", "level": int(el.name[1]), "text": txt})
        elif el.name == "li":
            blocks.append({"type": "list_item", "text": txt})
        elif el.name == "blockquote":
            blocks.append({"type": "quote", "text": txt})
        elif el.name == "tr":
            # Keep cell boundaries: a row whose cells were joined with spaces is
            # indistinguishable from prose, so table counts would report zero.
            cell_texts = [_table_cell_text(cell.get_text(" ", strip=True)) for cell in el.find_all(["td", "th"])]
            if cell_texts:
                txt = "| " + " | ".join(cell_texts) + " |"
            # Rows carry the id of their own table, so one table's geometry never
            # resumes another's. The ``html-table-`` prefix also tells the shape
            # count that HTML has no delimiter row to skip.
            owner = el.find_parent("table")
            if owner is not None and id(owner) not in table_index:
                table_count += 1
                table_index[id(owner)] = table_count
            block: dict = {"type": "table_row", "text": txt}
            if owner is not None:
                block["table"] = f"html-table-{table_index[id(owner)]}"
            blocks.append(block)
        else:
            blocks.append({"type": "paragraph", "text": txt})
    return blocks


def extract(path: Path) -> tuple[str, list[dict]]:
    suffix = path.suffix.lower()
    if suffix in READ_ONLY_SUFFIXES:
        raise RuntimeError(
            "[E_FORMAT_READ_ONLY] PDF audit/ingest is read-only and not implemented yet "
            "(planned v0.2); PDF is not a rewrite target. Convert to docx/md/txt/html."
        )
    if suffix not in WRITABLE_SUFFIXES:
        raise RuntimeError(
            f"[E_UNSUPPORTED_FORMAT] unsupported document format {suffix or '<none>'} for {path}; "
            "support is limited to docx/md/txt/html (PDF is read-only and not implemented; "
            "PPTX/XLSX are not supported)."
        )
    if suffix == ".docx":
        blocks = extract_docx(path)
    elif suffix in {".md", ".markdown"}:
        blocks = extract_markdown(path.read_text(encoding="utf-8-sig", errors="ignore"))
    elif suffix in {".html", ".htm"}:
        blocks = extract_html(path.read_text(encoding="utf-8-sig", errors="ignore"))
    elif suffix in {".txt", ".text"}:
        text = path.read_text(encoding="utf-8-sig", errors="ignore")
        blocks = [{"type": "paragraph", "text": _clean(p)} for p in re.split(r"\n\s*\n", text) if _clean(p)]
        if len(blocks) <= 1:
            blocks = [{"type": "paragraph", "text": _clean(p)} for p in text.splitlines() if _clean(p)]
    else:
        raise RuntimeError(f"[E_UNSUPPORTED_FORMAT] unsupported document format {suffix or '<none>'}")

    lines: list[str] = []
    for b in blocks:
        t = b.get("text", "")
        if b["type"] == "heading":
            lines.append("#" * int(b.get("level", 1)) + " " + t)
        elif b["type"] == "table":
            for row in b.get("rows", []):
                lines.append("| " + " | ".join(row) + " |")
        elif b["type"] == "table_row":
            lines.append(t)
        elif b["type"] == "code":
            lines.append("```\n" + t + "\n```")
        else:
            lines.append(t)
        lines.append("")
    return "\n".join(lines).strip() + "\n", blocks


def main() -> int:
    ap = argparse.ArgumentParser(description="文档文本提取")
    ap.add_argument("input", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--json", action="store_true", help="输出结构化块 JSON")
    args = ap.parse_args()

    if not args.input.exists():
        print(f"文件不存在：{args.input}", file=sys.stderr)
        return 1
    try:
        text, blocks = extract(args.input)
    except Exception as exc:
        print(f"提取失败：{exc}", file=sys.stderr)
        return 2

    if args.json:
        out = json.dumps({"source": str(args.input), "blocks": blocks}, ensure_ascii=False, indent=2)
    else:
        out = text

    if args.out:
        args.out.write_text(out, encoding="utf-8")
        print(f"已写入 {args.out}（{len(blocks)} 块）")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
