"""Doc-Harness Audit."""

from .api import (
    DiffItem,
    DiffReport,
    NormalizedFact,
    audit,
    build_ledger,
    diff_documents,
    equivalent,
    normalize_fact,
    render_diff_markdown,
    render_ledger_markdown,
    write_diff,
    write_ledger,
    write_report,
)

__version__ = "0.1.0"

__all__ = [
    "DiffItem",
    "DiffReport",
    "NormalizedFact",
    "__version__",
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
