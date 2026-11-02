"""Runtime configuration for Doc-Harness Audit."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AuditConfig:
    genre: str = "auto"
    audience: list[str] | None = None
    purpose: str = "unknown"
    mode: str = "standard"
    max_issues: int = 60
