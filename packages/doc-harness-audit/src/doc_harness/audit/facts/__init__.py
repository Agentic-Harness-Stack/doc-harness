"""Slot-complete protected facts and canonicalization."""

from .graph import build_fact_graph, equivalent
from .units import canonical_date, decimal_text, modality, parse_number, unit_from_prefix

__all__ = [
    "build_fact_graph",
    "canonical_date",
    "decimal_text",
    "equivalent",
    "modality",
    "parse_number",
    "unit_from_prefix",
]
