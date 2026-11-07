"""Doc-Harness Audit."""

from .api import (
    DiffItem,
    DiffReport,
    audit,
    build_claim_graph,
    build_fact_graph,
    build_ledger,
    build_rewrite_plan,
    diff_documents,
    equivalent,
    execute_plan,
    render_diff_markdown,
    render_ledger_markdown,
    render_rewrite_markdown,
    rewrite_document,
    verify_rewrite,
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
    "build_rewrite_plan",
    "diff_documents",
    "equivalent",
    "execute_plan",
    "render_diff_markdown",
    "render_ledger_markdown",
    "render_rewrite_markdown",
    "rewrite_document",
    "verify_rewrite",
    "write_diff",
    "write_ledger",
    "write_report",
]
