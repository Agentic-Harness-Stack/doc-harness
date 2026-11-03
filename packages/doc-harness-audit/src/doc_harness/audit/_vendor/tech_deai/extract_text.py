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
                                "author": comment.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}author", ""),
                            }
                        )
            if "word/document.xml" in names:
                root = etree.fromstring(archive.read("word/document.xml"))
                for node in root.iter():
                    kind = local(node.tag)
                    if kind not in {"ins", "del"}:
                        continue
                    text = _clean(
                        "".join(t.text or "" for t in node.iter() if local(t.tag) in {"t", "delText"})
                    )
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
            else:
                flush_para()
                in_code = True
            continue
        if in_code:
            code_buf.append(line)
            continue
        if not line.strip():
            flush_para()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush_para()
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": _clean(m.group(2))})
            continue
        if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line):
            flush_para()
            blocks.append({"type": "list_item", "text": _clean(re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line))})
            continue
        if line.lstrip().startswith(">"):
            flush_para()
            blocks.append({"type": "quote", "text": _clean(line.lstrip()[1:])})
            continue
        if re.match(r"^\s*\|.*\|\s*$", line):
            flush_para()
            blocks.append({"type": "table_row", "text": _clean(line)})
            continue
        para_buf.append(line)
    flush_para()
    if code_buf:
        blocks.append({"type": "code", "text": "\n".join(code_buf)})
    return blocks


def extract_html(text: str) -> list[dict]:
    try:
        from bs4 import BeautifulSoup  # type: ignore
    except Exception:
        plain = re.sub(r"<[^>]+>", " ", text)
        return [{"type": "paragraph", "text": _clean(p)} for p in re.split(r"\n+", plain) if _clean(p)]
    soup = BeautifulSoup(text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    blocks: list[dict] = []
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
            blocks.append({"type": "table_row", "text": txt})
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
