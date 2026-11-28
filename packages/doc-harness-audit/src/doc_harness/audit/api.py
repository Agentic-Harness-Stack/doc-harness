"""Public API for Doc-Harness Audit."""

from .apply import (
    SIGNOFF_KEY_ENV,
    ApplyError,
    apply_rewrite,
    sign_signoff,
    verification_digest,
    verify_signoff,
)
from .claims import build_claim_graph
from .diff import DiffItem, DiffReport, diff_documents, render_diff_markdown, write_diff
from .engine import audit, write_report
from .facts import build_fact_graph, equivalent
from .lead_packet import build_lead_packet, render_lead_packet_markdown, write_lead_packet
from .ledger import build_ledger, render_ledger_markdown, write_ledger
from .rewrite import (
    build_rewrite_plan,
    execute_plan,
    render_rewrite_markdown,
    rewrite_document,
    verify_rewrite,
)
from .truth import build_truth_report, render_truth_markdown, write_truth

__all__ = [
    "SIGNOFF_KEY_ENV",
    "ApplyError",
    "DiffItem",
    "DiffReport",
    "apply_rewrite",
    "audit",
    "build_claim_graph",
    "build_fact_graph",
    "build_lead_packet",
    "build_ledger",
    "build_rewrite_plan",
    "build_truth_report",
    "diff_documents",
    "equivalent",
    "execute_plan",
    "render_diff_markdown",
    "render_lead_packet_markdown",
    "render_ledger_markdown",
    "render_rewrite_markdown",
    "render_truth_markdown",
    "rewrite_document",
    "sign_signoff",
    "verification_digest",
    "verify_rewrite",
    "verify_signoff",
    "write_diff",
    "write_lead_packet",
    "write_ledger",
    "write_report",
    "write_truth",
]
