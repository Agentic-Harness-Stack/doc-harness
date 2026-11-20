"""Block-aware source anchors.

The extractor emits ordered blocks plus a rendered document text. Scanner hits
use offsets into the scanner's joined text, which is not the document text:
headings lose ``#`` markers, table cells lose outer pipes. This module rebuilds
that mapping explicitly so a span can carry a stable ``block_id``, intra-block
offsets, a section path, and a table cell address.

When a block cannot be found in the rendered text we keep the block but mark it
unanchored; callers must then degrade the span instead of inventing an offset.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

_WS_RE = re.compile(r"\s+")


def normalize_whitespace(text: str) -> str:
    return _WS_RE.sub(" ", text).strip()


def quote_hash(text: str) -> str:
    return hashlib.sha256(normalize_whitespace(text).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Block:
    type: str
    block_id: str
    start: int
    end: int
    text: str
    section_path: tuple[str, ...] = ()
    table_cell: str | None = None
    paragraph_index: int | None = None
    anchored: bool = True


@dataclass
class _Cell:
    row: int
    col: int
    text: str
    scan_start: int
    scan_end: int
    doc_start: int | None
    block_id: str


@dataclass
class _Unit:
    block: Block
    scan_start: int
    scan_end: int
    doc_start: int | None
    cells: list[_Cell] = field(default_factory=list)


@dataclass(frozen=True)
class SpanAnchor:
    block_id: str
    block_offset_start: int
    block_offset_end: int
    section_path: tuple[str, ...]
    table_cell: str | None
    start: int
    end: int


def _block_text(block: dict) -> str:
    if block["type"] == "table":
        return "\n".join(" | ".join(row) for row in block.get("rows", []))
    return str(block.get("text", ""))


def _make_id(kind: str, path: tuple[str, ...], text: str, ordinal: int) -> str:
    payload = "\x1f".join([kind, *path, normalize_whitespace(text), str(ordinal)])
    return "blk-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _find(text: str, needle: str, cursor: int) -> int | None:
    if not needle:
        return None
    pos = text.find(needle, cursor)
    if pos < 0:
        pos = text.find(needle)
    return pos if pos >= 0 else None


class BlockMap:
    """Ordered blocks plus the scanner text used for hit offsets."""

    def __init__(self, text: str, raw_blocks: list[dict]) -> None:
        self.text = text
        self.blocks: list[Block] = []
        self.units: list[_Unit] = []
        self.scan_text = ""
        self._build(raw_blocks)

    def _build(self, raw_blocks: list[dict]) -> None:
        parts: list[str] = []
        scan_pos = 0
        doc_cursor = 0
        heading_stack: list[tuple[int, str]] = []
        ordinals: dict[tuple[str, tuple[str, ...], str], int] = {}
        paragraph_index = 0

        def next_id(kind: str, path: tuple[str, ...], text: str) -> str:
            key = (kind, path, normalize_whitespace(text))
            ordinal = ordinals.get(key, 0)
            ordinals[key] = ordinal + 1
            return _make_id(kind, path, text, ordinal)

        for raw in raw_blocks:
            kind = str(raw.get("type", "paragraph"))
            if kind == "heading":
                level = max(1, int(raw.get("level", 1)))
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, str(raw.get("text", "")).strip()))
                path = tuple(item[1] for item in heading_stack)
            else:
                path = tuple(item[1] for item in heading_stack)

            visible = _block_text(raw).strip()
            if kind == "code" or not visible:
                continue

            if parts:
                parts.append("\n")
                scan_pos += 1
            unit_start = scan_pos
            parts.append(visible)
            scan_pos += len(visible)

            if kind == "table":
                doc_start = _find(self.text, visible.splitlines()[0], doc_cursor) if visible else None
                table_block = Block(
                    type="table",
                    block_id=next_id("table", path, visible),
                    start=doc_start if doc_start is not None else 0,
                    end=(doc_start + len(visible)) if doc_start is not None else 0,
                    text=visible,
                    section_path=path,
                    paragraph_index=None,
                    anchored=doc_start is not None,
                )
                self.blocks.append(table_block)
                cells: list[_Cell] = []
                row_scan = unit_start
                row_cursor = doc_cursor
                for row_idx, row in enumerate(raw.get("rows", [])):
                    row_text = " | ".join(row)
                    col_scan = row_scan
                    for col_idx, cell_text in enumerate(row):
                        cell_scan = col_scan
                        col_scan += len(cell_text) + 3
                        doc_start_cell = _find(self.text, cell_text, row_cursor) if cell_text else None
                        if doc_start_cell is not None:
                            row_cursor = doc_start_cell + len(cell_text)
                        cell_id = next_id("table_cell", path, cell_text)
                        cells.append(
                            _Cell(
                                row=row_idx,
                                col=col_idx,
                                text=cell_text,
                                scan_start=cell_scan,
                                scan_end=cell_scan + len(cell_text),
                                doc_start=doc_start_cell,
                                block_id=cell_id,
                            )
                        )
                        cell = Block(
                            type="table_cell",
                            block_id=cell_id,
                            start=doc_start_cell if doc_start_cell is not None else 0,
                            end=(doc_start_cell + len(cell_text)) if doc_start_cell is not None else 0,
                            text=cell_text,
                            section_path=path,
                            table_cell=f"r{row_idx}c{col_idx}",
                            paragraph_index=None,
                            anchored=doc_start_cell is not None,
                        )
                        self.blocks.append(cell)
                    row_scan += len(row_text) + 1
                if doc_cursor is not None:
                    doc_cursor = max(doc_cursor, row_cursor)
                self.units.append(
                    _Unit(block=table_block, scan_start=unit_start, scan_end=scan_pos, doc_start=doc_start, cells=cells)
                )
                continue

            visible_text = str(raw.get("text", "")).strip()
            doc_start = _find(self.text, visible_text, doc_cursor)
            if doc_start is not None:
                doc_cursor = doc_start + len(visible_text)
            block = Block(
                type=kind,
                block_id=next_id(kind, path, visible_text),
                start=doc_start if doc_start is not None else 0,
                end=(doc_start + len(visible_text)) if doc_start is not None else 0,
                text=visible_text,
                section_path=path,
                paragraph_index=paragraph_index,
                anchored=doc_start is not None,
            )
            paragraph_index += 1
            self.blocks.append(block)
            self.units.append(
                _Unit(block=block, scan_start=unit_start, scan_end=scan_pos, doc_start=doc_start, cells=[])
            )

        self.scan_text = "".join(parts)

    def locate(self, start: int, end: int) -> SpanAnchor | None:
        """Map a scanner offset range to a block anchor, or None if unlocatable."""
        if not self.units or start < 0:
            return None
        unit = next((u for u in self.units if u.scan_start <= start < u.scan_end), None)
        if unit is None:
            return None
        local_start = start - unit.scan_start
        local_end = min(max(end - unit.scan_start, local_start), len(_block_text_visible(unit)))
        if not unit.cells:
            if unit.doc_start is None:
                return None
            return SpanAnchor(
                block_id=unit.block.block_id,
                block_offset_start=local_start,
                block_offset_end=local_end,
                section_path=unit.block.section_path,
                table_cell=None,
                start=unit.doc_start + local_start,
                end=unit.doc_start + local_end,
            )
        cell = next((c for c in unit.cells if c.scan_start <= unit.scan_start + local_start < c.scan_end), None)
        if cell is None or cell.doc_start is None:
            return None
        cell_start = max(0, unit.scan_start + local_start - cell.scan_start)
        cell_end = min(len(cell.text), max(end - cell.scan_start, cell_start))
        return SpanAnchor(
            block_id=cell.block_id,
            block_offset_start=cell_start,
            block_offset_end=cell_end,
            section_path=unit.block.section_path,
            table_cell=f"r{cell.row}c{cell.col}",
            start=cell.doc_start + cell_start,
            end=cell.doc_start + cell_end,
        )


def _block_text_visible(unit: _Unit) -> str:
    return _block_text_from_block(unit.block)


def _block_text_from_block(block: Block) -> str:
    return block.text


def build_block_map(text: str, blocks: list[dict]) -> BlockMap:
    return BlockMap(text, blocks)


_TABLE_RULE_CELL = re.compile(r"^:?-{3,}:?$")


def table_shape(blocks: list[Block]) -> tuple[int, int]:
    """Return ``(rows, cells)`` of table content a block map produced.

    Structured inputs (DOCX) surface one ``table_cell`` block per cell, addressed
    ``r<row>c<col>``; markdown surfaces one ``table_row`` block per source row.
    Neither shape is extracted into facts or claims, so the counts exist to say
    how much content the report skipped rather than to describe it.

    Rule rows (``| --- | --- |``) are alignment syntax, not content, and are not
    counted; they would otherwise inflate ``cells`` by one row per table.
    """
    markdown_rows: list[list[str]] = []
    cell_addresses: set[str] = set()
    for block in blocks:
        if block.type == "table_cell" and block.table_cell:
            cell_addresses.add(block.table_cell)
        elif block.type == "table_row":
            stripped = block.text.strip()
            if not stripped.startswith("|"):
                continue
            row_cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if row_cells and all(_TABLE_RULE_CELL.match(cell) for cell in row_cells if cell):
                continue
            markdown_rows.append(row_cells)
    rows = len({address.split("c", 1)[0] for address in cell_addresses}) + len(markdown_rows)
    cells = len(cell_addresses) + sum(len([cell for cell in row if cell]) for row in markdown_rows)
    return rows, cells
