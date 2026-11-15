from __future__ import annotations

import hashlib
import json
from pathlib import Path

from doc_harness.audit import cli


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_cli_truth_read_only_default_exit_zero(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    out = tmp_path / "truth.json"
    code = cli.main(["truth", str(source), "--json", str(out)])
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"]["status"] == "review"
    assert report["findings"] == []
    assert any(item["status"] == "partial" for item in report["coverage"])
    assert any(item["status"] == "not_audited" for item in report["coverage"])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == report["document"]["sha256"]


def test_cli_truth_fail_on_is_opt_in(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--fail-on", "P1"]) == 0


def test_cli_truth_fail_on_p1_hits(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n\nP95 延迟为 180 ms。\n")
    assert cli.main(["truth", str(source), "--fail-on", "P1"]) == 1


def test_cli_truth_fail_on_p2_hits(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 容量\n\n支持 1–0 个实例。\n")
    assert cli.main(["truth", str(source), "--fail-on", "P2"]) == 1


def test_cli_truth_markdown(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    markdown = tmp_path / "truth.md"
    assert cli.main(["truth", str(source), "--markdown", str(markdown)]) == 0
    text = markdown.read_text(encoding="utf-8")
    assert "Truth report: REVIEW" in text
    assert "T8" in text
    assert "not external fact verification" in text


def test_cli_review_can_include_truth(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    out = tmp_path / "review.json"
    code = cli.main(["review", str(source), "--truth", "--json", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "audit" in payload and "facts" in payload and "claims" in payload
    assert payload["truth"]["schema_version"] == "1.0.0"
    assert payload["truth"]["claim_grounding"]


def test_cli_truth_rejects_output_over_source(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--json", str(source)]) == 2


def test_cli_truth_rejects_json_markdown_alias(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    out = tmp_path / "truth.out"
    assert cli.main(["truth", str(source), "--json", str(out), "--markdown", str(out)]) == 2


def test_cli_truth_write_failure_maps_to_exit_4(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--json", str(tmp_path)]) == 4
