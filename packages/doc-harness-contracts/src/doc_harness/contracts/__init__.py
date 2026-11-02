"""Doc-Harness contracts."""

from .common import (
    Artifact,
    Dimension,
    DocumentInfo,
    EngineInfo,
    Evidence,
    NeedsHuman,
    Span,
    Verdict,
)
from .errors import DocHarnessError
from .issue import Issue
from .l3 import L3Proposal
from .report import AuditReport, validate_report
from .version import CONTRACTS_VERSION, SCHEMA_VERSION

__all__ = [
    "CONTRACTS_VERSION",
    "SCHEMA_VERSION",
    "Artifact",
    "AuditReport",
    "Dimension",
    "DocHarnessError",
    "DocumentInfo",
    "EngineInfo",
    "Evidence",
    "Issue",
    "L3Proposal",
    "NeedsHuman",
    "Span",
    "Verdict",
    "validate_report",
]
