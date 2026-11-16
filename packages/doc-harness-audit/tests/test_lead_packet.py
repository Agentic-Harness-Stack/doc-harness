from __future__ import annotations

import json
from pathlib import Path

from doc_harness.audit import cli


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_review_lead_packet_with_truth(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    packet_path = tmp_path / "packet.md"
    code = cli.main(["review", str(source), "--truth", "--lead-packet", str(packet_path)])
    assert code == 0
    text = packet_path.read_text(encoding="utf-8")
    assert "Lead packet: BLOCKED" in text
    assert "DH-FACT-NUM-002" in text or "同一指标出现不同数值" in text
    assert "T5" in text and "T7" in text
    assert "not proof of truth" in text


def test_review_lead_packet_without_truth_is_honest(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    packet_path = tmp_path / "packet.md"
    out = tmp_path / "review.json"
    code = cli.main(["review", str(source), "--lead-packet", str(packet_path), "--json", str(out)])
    assert code == 0
    text = packet_path.read_text(encoding="utf-8")
    assert "truth report was not supplied" in text
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "lead_packet" not in payload


def test_review_lead_packet_rejects_source_overwrite(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    assert cli.main(["review", str(source), "--lead-packet", str(source)]) == 2
