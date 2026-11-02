"""Document ingestion adapters.

v0.1 uses the vendored deterministic extractor. v0.2 will add Docling,
MarkItDown and Unstructured behind the same interface.
"""

from __future__ import annotations

from pathlib import Path

from .._vendor.tech_deai.extract_text import extract as _extract


def extract(path: str | Path) -> tuple[str, list[dict]]:
    return _extract(Path(path))
