from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from doc_harness.audit import build_claim_graph, build_fact_graph
from doc_harness.audit.cli import main
from doc_harness.audit.ingest import extract
from doc_harness.contracts import ClaimGraph


def _graph(text: str):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "doc.md"
        path.write_text(text, encoding="utf-8")
        extracted, _ = extract(path)
        facts = build_fact_graph(path, text=extracted)
        return build_claim_graph(path, text=extracted, fact_graph=facts), extracted, facts


def test_claims_are_anchored_and_link_fact_v2() -> None:
    graph, text, facts = _graph(
        "# 方案\n\n"
        "P95 延迟为 1000 ms，QPS 从 1000 提升到 2000。\n"
        "## 投入路线\n\n"
        "第一阶段（0-3 个月）完成试点。\n"
        "不需要备份。\n"
    )
    assert graph.claims
    fact_ids = {fact.fact_id for fact in facts.facts}
    for claim in graph.claims:
        assert text[claim.span.start : claim.span.end] == claim.span.text
        assert claim.span.quote_hash
        assert set(claim.fact_ids) <= fact_ids
    for link in graph.links:
        assert link.fact_id in fact_ids
    assert any(claim.type == "roadmap" for claim in graph.claims)
    assert any(claim.modality == "not_required" for claim in graph.claims)
    assert any(claim.polarity == "negative" for claim in graph.claims)


def test_claim_graph_is_deterministic_and_serializable() -> None:
    graph, _, _ = _graph("QPS 从 1000 提升到 2000。\n")
    again, _, _ = _graph("QPS 从 1000 提升到 2000。\n")
    assert graph.graph_id == again.graph_id
    assert [claim.claim_id for claim in graph.claims] == [claim.claim_id for claim in again.claims]
    assert ClaimGraph.from_dict(graph.to_dict()).graph_id == graph.graph_id


def test_headings_and_comments_are_not_claims() -> None:
    graph, _, _ = _graph("# 方案\n\n## 评论\n\n评论 999 ms。\n\n<!-- 延迟 888 ms -->\n\n## 结论\n\nQPS 为 1000。\n")
    assert not any("999" in claim.text for claim in graph.claims)
    assert not any("888" in claim.text for claim in graph.claims)
    assert any("QPS" in claim.text for claim in graph.claims)


def test_claim_cli_is_read_only(tmp_path: Path, capsys) -> None:
    document = tmp_path / "doc.md"
    document.write_text("QPS 为 1000。\n", encoding="utf-8")
    original = document.read_bytes()
    output = tmp_path / "claims.json"
    assert main(["claims", str(document), "--json", str(output)]) == 0
    assert document.read_bytes() == original
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["claims"]
    assert payload["schema_version"] == "1.0.0"
    assert capsys.readouterr().out == ""
