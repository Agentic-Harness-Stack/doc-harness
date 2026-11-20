"""Build a deterministic claim/evidence graph over slot-complete facts."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, cast

from doc_harness.contracts import (
    Claim,
    ClaimGraph,
    ClaimType,
    EvidenceKind,
    EvidenceLink,
    EvidenceRelation,
    FactGraph,
    ProtectedFact,
    Span,
)

from ..facts import build_fact_graph
from ..ingest import extract
from ..ingest.blocks import build_block_map, normalize_whitespace, quote_hash, table_shape
from .segment import claim_conditions, claim_modality, claim_polarity, classify_claim, split_sentences

_SKIP_SECTION_CUES = ("评论", "批注", "comments", "revision", "修订记录")
_SKIP_BLOCK_TYPES = {"heading", "code", "table", "table_cell", "table_row", "comment", "revision"}


def _claim_id(claim_type: str, normalized: str, block_id: str, start: int, end: int) -> str:
    raw = f"{claim_type}|{normalized}|{block_id}|{start}|{end}"
    return "C-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _evidence_id(claim_id: str, fact_id: str, relation: str) -> str:
    raw = f"{claim_id}|{fact_id}|{relation}"
    return "E-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _skip_block(block_type: str, section_path: tuple[str, ...]) -> bool:
    if block_type in _SKIP_BLOCK_TYPES:
        return True
    path = " ".join(section_path).lower()
    return any(cue in path for cue in _SKIP_SECTION_CUES)


def _claim_modality(facts: list[ProtectedFact], sentence: str) -> str:
    for fact in facts:
        if fact.modality:
            return fact.modality
    return claim_modality(sentence)


def _claim_polarity(facts: list[ProtectedFact], sentence: str) -> str:
    if any(fact.polarity == "negative" for fact in facts):
        return "negative"
    return claim_polarity(sentence)


def _claim_conditions(facts: list[ProtectedFact], sentence: str) -> list[str]:
    values: list[str] = []
    for fact in facts:
        for condition in fact.conditions:
            if condition not in values:
                values.append(condition)
    return values or claim_conditions(sentence)


def build_claim_graph(
    path: str | Path,
    *,
    text: str | None = None,
    blocks: list[dict] | None = None,
    fact_graph: FactGraph | None = None,
) -> ClaimGraph:
    """Extract atomic surface claims and link local Fact v2 facts.

    The graph is read-only and deterministic. It does not resolve coreference,
    infer implicit claims, or judge truth; those are explicit limitations.
    """
    path = Path(path)
    if text is None or blocks is None:
        text, blocks = extract(path)
    block_map = build_block_map(text, blocks)
    fact_graph = fact_graph or build_fact_graph(path, text=text, blocks=blocks)

    claims: list[Claim] = []
    links: list[EvidenceLink] = []

    for block in block_map.blocks:
        if not block.anchored or _skip_block(block.type, block.section_path):
            continue
        block_facts = [fact for fact in fact_graph.facts if fact.span.end > block.start and fact.span.start < block.end]
        block_text = re.sub(
            r"<!--.*?-->",
            lambda match: " " * len(match.group(0)),
            block.text,
            flags=re.S,
        )
        for local_start, local_end, sentence in split_sentences(block_text):
            normalized = normalize_whitespace(sentence)
            if len(normalized) < 4:
                continue
            start = block.start + local_start
            end = block.start + local_end
            overlapping = [fact for fact in block_facts if fact.span.end > start and fact.span.start < end]
            fact_types = {fact.kind for fact in overlapping}
            claim_type = cast(ClaimType, classify_claim(sentence, fact_types))
            claim_id = _claim_id(claim_type, normalized, block.block_id, start, end)
            span = Span(
                start=start,
                end=end,
                text=sentence,
                paragraph=block.paragraph_index,
                section=block.section_path[-1] if block.section_path else "",
                block_id=block.block_id,
                block_offset_start=local_start,
                block_offset_end=local_end,
                quote_hash=quote_hash(sentence),
                section_path=list(block.section_path),
                table_cell=block.table_cell,
                span_quality="exact",
            )

            fact_ids: list[str] = []
            evidence_ids: list[str] = []
            for fact in overlapping:
                relation = cast(EvidenceRelation, "mentions")
                kind = cast(EvidenceKind, "source" if fact.kind == "source" else "fact")
                evidence_id = _evidence_id(claim_id, fact.fact_id, relation)
                evidence_ids.append(evidence_id)
                if fact.fact_id not in fact_ids:
                    fact_ids.append(fact.fact_id)
                links.append(
                    EvidenceLink(
                        evidence_id=evidence_id,
                        claim_id=claim_id,
                        kind=kind,
                        relation=relation,
                        ref=fact.normalized,
                        fact_id=fact.fact_id,
                        span=fact.span,
                        quote_hash=fact.span.quote_hash,
                        confidence=0.8,
                    )
                )

            claims.append(
                Claim(
                    claim_id=claim_id,
                    type=claim_type,
                    text=sentence,
                    normalized=normalized,
                    span=span,
                    section_path=list(block.section_path),
                    fact_ids=fact_ids,
                    evidence_ids=evidence_ids,
                    confidence=0.8 if fact_ids else 0.65,
                    polarity=cast(Any, _claim_polarity(overlapping, sentence)),
                    modality=_claim_modality(overlapping, sentence),
                    conditions=_claim_conditions(overlapping, sentence),
                )
            )

    claims.sort(key=lambda claim: (claim.span.start, claim.span.end, claim.claim_id))
    links.sort(key=lambda link: (link.claim_id, link.evidence_id))
    graph_id = (
        "CG-"
        + hashlib.sha256(
            "|".join([fact_graph.document.sha256, *(claim.claim_id for claim in claims)]).encode("utf-8")
        ).hexdigest()[:16]
    )
    table_rows, table_cells = table_shape(block_map.blocks)
    if table_rows:
        table_limitation = (
            "table content is not extracted: "
            f"{table_rows} table row(s) with {table_cells} cell(s) were skipped, "
            "so a table-only document yields no claims"
        )
    else:
        table_limitation = "table content is not extracted: table cells are outside the prose claim graph"
    return ClaimGraph(
        graph_id=graph_id,
        document=fact_graph.document,
        claims=claims,
        links=links,
        limitations=[
            "claims are atomic surface sentences; coreference and implicit claims are not resolved",
            "evidence links record local Fact v2 mentions; they do not verify truth or source quality",
            "LLM/NLI evidence adjudication is intentionally absent in this deterministic slice",
            table_limitation,
        ],
    )
