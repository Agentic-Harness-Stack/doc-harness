"""Document format whitelist for the document-only product scope (D13).

DOCX, Markdown, TXT, and HTML are writable inputs. PDF is a read-only audit
target (planned v0.2, not implemented). PPTX/XLSX and every other extension are
rejected with an actionable error instead of being silently skipped.
"""

from __future__ import annotations

from pathlib import Path

from doc_harness.contracts import DocHarnessError

from .._vendor.tech_deai.extract_text import READ_ONLY_SUFFIXES, WRITABLE_SUFFIXES

SUPPORTED_DISPLAY = ".docx, .md, .txt, .html"


class FormatError(DocHarnessError):
    """Base class for stable document-format errors."""


class UnsupportedFormatError(FormatError):
    """Raised for an extension outside the document-only whitelist."""

    def __init__(self, path: str | Path) -> None:
        resolved = Path(path)
        suffix = resolved.suffix.lower()
        super().__init__(
            code="E_UNSUPPORTED_FORMAT",
            message=(
                f"unsupported document format {suffix or '<none>'!r} for {resolved}; "
                f"supported writable formats are {SUPPORTED_DISPLAY}. "
                "PDF is read-only audit (not implemented); PPTX/XLSX are not supported. "
                "Convert the file to a supported format and retry."
            ),
            details={"path": str(resolved), "suffix": suffix},
        )


class ReadOnlyFormatError(FormatError):
    """Raised for PDF input, which has no implemented audit or apply path."""

    def __init__(self, path: str | Path) -> None:
        resolved = Path(path)
        super().__init__(
            code="E_FORMAT_READ_ONLY",
            message=(
                f"PDF input {resolved} is read-only and its audit/ingest adapter is not "
                "implemented yet (planned v0.2); PDF is never a rewrite/apply target. "
                f"Convert the PDF to one of {SUPPORTED_DISPLAY} to audit it today."
            ),
            details={"path": str(resolved), "suffix": ".pdf"},
        )


def ensure_supported(path: str | Path) -> None:
    """Validate a path against the format whitelist.

    Raises:
        ReadOnlyFormatError: the suffix is PDF (read-only and not implemented).
        UnsupportedFormatError: the suffix is not in the writable whitelist.
    """
    suffix = Path(path).suffix.lower()
    if suffix in WRITABLE_SUFFIXES:
        return
    if suffix in READ_ONLY_SUFFIXES:
        raise ReadOnlyFormatError(path)
    raise UnsupportedFormatError(path)
