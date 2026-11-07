"""Deterministic claim/evidence graph over Fact v2."""

from .extract import build_claim_graph
from .segment import split_sentences

__all__ = ["build_claim_graph", "split_sentences"]
