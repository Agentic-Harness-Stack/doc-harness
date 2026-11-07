"""Public API for Doc-Harness Audit."""

from .diff import DiffItem, DiffReport, diff_documents, render_diff_markdown, write_diff
from .engine import audit, write_report
from .facts import NormalizedFact, equivalent, normalize_fact
from .ledger import build_ledger, render_ledger_markdown, write_ledger

__all__ = [
    "DiffItem",
    "DiffReport",
    "NormalizedFact",
    "audit",
    "build_ledger",
    "diff_documents",
    "equivalent",
    "normalize_fact",
    "render_diff_markdown",
    "render_ledger_markdown",
    "write_diff",
    "write_ledger",
    "write_report",
]
