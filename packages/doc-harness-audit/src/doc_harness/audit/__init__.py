"""Doc-Harness Audit."""

from .api import (
    DiffItem,
    DiffReport,
    audit,
    build_claim_graph,
    build_fact_graph,
    build_ledger,
    diff_documents,
    equivalent,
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
    "__version__",
    "audit",
    "build_claim_graph",
    "build_fact_graph",
    "build_ledger",
    "diff_documents",
    "equivalent",
    "render_diff_markdown",
    "render_ledger_markdown",
    "write_diff",
    "write_ledger",
    "write_report",
]
