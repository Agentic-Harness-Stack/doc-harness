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
    table_id: str | None = None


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
                table_id=raw.get("table"),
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


_TABLE_RULE_CELL = re.compile(r"^:?-+:?$")


def _ends_with_separator(body: str) -> bool:
    """True when ``body`` ends with an unescaped ``|`` (the outer pipe)."""
    if not body.endswith("|"):
        return False
    backslashes = 0
    for char in reversed(body[:-1]):
        if char != "\\":
            break
        backslashes += 1
    return backslashes % 2 == 0


def _has_closing_run(body: str, start: int, run: int) -> bool:
    """True when a backtick run of ``run`` starts at or after ``start``."""
    index = start
    while index < len(body):
        if body[index] == "`":
            length = 1
            while index + length < len(body) and body[index + length] == "`":
                length += 1
            if length == run:
                return True
            index += length
            continue
        index += 1
    return False


def _split_table_row(text: str) -> list[str]:
    """Split one table row into its cells.

    Only unescaped ``|`` outside an inline-code span separates cells: ``\\|`` is
    a literal pipe and ``a|b`` inside backticks is one cell. A code span closes
    only on a backtick run of the same length that opened it, so ```` ``A|B`` ````
    stays one cell. Inside a code span a backslash is literal (GFM does not process
    escapes there), so a cell like `` `C:\\` `` closes at that backtick.
    Empty cells keep their position so the count matches the table's geometry; the
    caller decides whether an empty cell carries content.
    """
    body = text.strip()
    if body.startswith("|"):
        body = body[1:]
    if _ends_with_separator(body):
        body = body[:-1]
    cells: list[str] = []
    current: list[str] = []
    index = 0
    code_run = 0
    while index < len(body):
        char = body[index]
        if char == "\\" and index + 1 < len(body) and code_run == 0:
            # Outside a code span the backslash escapes the next character. Inside
            # one it is literal text, so it must not consume the backtick that
            # closes the span -- that left ``code_run`` stuck open for the row.
            current.append(body[index + 1])
            index += 2
            continue
        if char == "`":
            run = 1
            while index + run < len(body) and body[index + run] == "`":
                run += 1
            if code_run == 0:
                # An unmatched run is literal text in GFM; opening it would put
                # every later separator inside "code" and undercount the row.
                if _has_closing_run(body, index + run, run):
                    code_run = run
            elif run == code_run:
                code_run = 0
            current.append("`" * run)
            index += run
            continue
        if char == "|" and code_run == 0:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
        index += 1
    cells.append("".join(current).strip())
    return cells


_MARKDOWN_TABLE_PREFIX = "md-table-"


def _carries_delimiter_row(block: Block) -> bool:
    """True only for a row from a GFM table, the one dialect with delimiter rows.

    ``extract_html`` stamps ``html-table-<n>`` so each table keeps its own run, so
    the id alone cannot say whether a row may be a delimiter: the dialect prefix
    can. A row with no id at all (a hand-built block list) is read as markdown,
    which is the shape markdown and the run-counter fallback both produce.
    """
    if block.table_id is None:
        return True
    return block.table_id.startswith(_MARKDOWN_TABLE_PREFIX)


def table_shape(blocks: list[Block]) -> tuple[int, int]:
    """Return ``(rows, cells)`` of table content a block map produced.

    Structured inputs (DOCX) surface one ``table_cell`` block per cell, addressed
    ``r<row>c<col>``; markdown and HTML surface one ``table_row`` block per source
    row. Neither shape is extracted into facts or claims, so the counts exist to
    say how much content the report skipped rather than to describe it.

    The cell address restarts at ``r0c0`` for every table, so a structured cell
    is identified by its position (owning table, address) and by its ``block_id``
    rather than by the address alone -- otherwise two tables of the same geometry
    collapse into one.

    ``cells`` counts cells that hold text, for both shapes: an empty cell carries
    no content, and the two shapes must not disagree about the same table. Only a
    GFM row can be a delimiter row, and only at the header position or directly
    below it; HTML has no delimiter rows at all, so an HTML data row of dash
    placeholders is content. Rows that are entirely blank are outside this
    function's reach for structured inputs -- the extractors drop them before the
    block map exists -- so they are only counted for row-shaped inputs.
    """
    rows = 0
    cells = 0
    # Structured cells: one block per cell, one table after another in block order.
    table_index = -1
    in_structured_table = False
    seen_cell_ids: set[str] = set()
    seen_structured_rows: set[tuple[int, str]] = set()
    # Row-shaped inputs: position inside a table, which starts at the header row
    # and is where the delimiter row may legally sit. Both extractors stamp a
    # per-table id, because adjacency alone cannot separate two tables -- nothing
    # emits a block for the blank line between them, and a fence emits no row.
    # Rows without an id fall back to one run counter.
    row_position = 0
    positions: dict[str, int] = {}
    for block in blocks:
        if block.type == "table_cell" and block.table_cell:
            if not in_structured_table:
                table_index += 1
                in_structured_table = True
            if block.block_id not in seen_cell_ids:
                seen_cell_ids.add(block.block_id)
                if block.text.strip():
                    cells += 1
            seen_structured_rows.add((table_index, block.table_cell.split("c", 1)[0]))
            row_position = 0
        elif block.type == "table_row":
            in_structured_table = False
            if block.table_id:
                row_position = positions.get(block.table_id, 0)
            row_cells = _split_table_row(block.text)
            if (
                _carries_delimiter_row(block)
                and row_position <= 1
                and any(row_cells)
                and all(_TABLE_RULE_CELL.match(cell) for cell in row_cells if cell)
            ):
                row_position += 1
                if block.table_id:
                    positions[block.table_id] = row_position
                continue
            rows += 1
            cells += sum(1 for cell in row_cells if cell)
            row_position += 1
            if block.table_id:
                positions[block.table_id] = row_position
        else:
            in_structured_table = False
            row_position = 0
    return len(seen_structured_rows) + rows, cells
