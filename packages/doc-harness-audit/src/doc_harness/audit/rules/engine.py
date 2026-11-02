"""Deterministic rule engine adapter.

v0.1 delegates to the vendored tech-deai scanner. v0.2 will expose a rule
registry with stable rule IDs and per-rule metadata.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .._vendor.tech_deai import scan_ai_tells


def analyze(path: str | Path, genre: str = "auto") -> dict[str, Any]:
    return scan_ai_tells.analyze(Path(path), genre=genre)
