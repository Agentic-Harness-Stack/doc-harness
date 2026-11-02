"""Stable error types for Doc-Harness."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DocHarnessError(Exception):
    """Base error with a stable code and machine-readable details."""

    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    cause: Exception | None = None

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"
