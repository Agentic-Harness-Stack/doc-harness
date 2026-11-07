from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from doc_harness.audit import cli
from doc_harness.contracts import validate_report

ROOT = Path(__file__).resolve().parents[3]


def test_cli_audit_synthetic_example(tmp_path: Path):
    out = tmp_path / "report.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "doc_harness.audit.cli",
            "audit",
            "examples/quickstart/sample.md",
            "--genre",
            "proposal",
            "--json",
            str(out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert proc.returncode == 5, proc.stderr
    report = json.loads(out.read_text(encoding="utf-8"))
    validate_report(report)
    assert report["verdict"]["status"] == "fail"
    assert report["verdict"]["l3_required"] is True
    assert any(p["action"] == "restructure" for p in report["l3_proposals"])
    assert any(i["title"] == "不可执行的计划/路线图" for i in report["issues"])


def test_cli_version():
    proc = subprocess.run(
        [sys.executable, "-m", "doc_harness.audit.cli", "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert proc.returncode == 0
    assert "doc-harness" in proc.stdout


def test_cli_main_in_process(tmp_path: Path):
    out = tmp_path / "report.json"
    code = cli.main(
        [
            "audit",
            str(ROOT / "examples/quickstart/sample.md"),
            "--genre",
            "proposal",
            "--json",
            str(out),
        ]
    )
    assert code == 5
    report = json.loads(out.read_text(encoding="utf-8"))
    validate_report(report)
    assert report["verdict"]["status"] == "fail"


def test_summary_utf8_under_cp1252():
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "doc_harness.audit.cli",
            "audit",
            "examples/quickstart/sample.md",
            "--genre",
            "proposal",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    output = proc.stdout + proc.stderr
    assert proc.returncode == 5, output
    assert "FAIL" in proc.stdout
    assert "不可执行" in proc.stdout
    assert "UnicodeEncodeError" not in output


@pytest.mark.parametrize("suffix", [".pptx", ".xlsx"])
def test_cli_rejects_unsupported_formats(tmp_path: Path, capsys, suffix: str):
    path = tmp_path / f"unsupported{suffix}"
    path.write_bytes(b"x")
    assert cli.main(["audit", str(path)]) == 2
    err = capsys.readouterr().err
    assert "E_UNSUPPORTED_FORMAT" in err
    assert suffix in err
    assert "PPTX/XLSX are not supported" in err


def test_cli_rejects_pdf_as_read_only(tmp_path: Path, capsys):
    path = tmp_path / "paper.pdf"
    path.write_bytes(b"x")
    assert cli.main(["audit", str(path)]) == 2
    err = capsys.readouterr().err
    assert "E_FORMAT_READ_ONLY" in err
    assert "read-only" in err
    assert "not implemented" in err


def test_cli_ledger_rejects_unsupported_format(tmp_path: Path, capsys):
    path = tmp_path / "slides.pptx"
    path.write_bytes(b"x")
    assert cli.main(["ledger", str(path)]) == 2
    assert "E_UNSUPPORTED_FORMAT" in capsys.readouterr().err


def test_cli_diff_rejects_pdf_read_only(tmp_path: Path, capsys):
    source = tmp_path / "source.md"
    source.write_text("# 标题\n\n正文。", encoding="utf-8")
    rewrite = tmp_path / "rewrite.pdf"
    rewrite.write_bytes(b"x")
    assert cli.main(["diff", str(source), str(rewrite)]) == 2
    assert "E_FORMAT_READ_ONLY" in capsys.readouterr().err


@pytest.mark.parametrize("suffix", [".md", ".txt", ".html"])
def test_cli_accepts_writable_formats(tmp_path: Path, capsys, suffix: str):
    path = tmp_path / f"doc{suffix}"
    path.write_text("<h1>标题</h1><p>正文。</p>" if suffix == ".html" else "# 标题\n\n正文。", encoding="utf-8")
    code = cli.main(["audit", str(path)])
    assert code in {0, 1, 5}
    assert "E_UNSUPPORTED_FORMAT" not in capsys.readouterr().err


def test_cli_facts_writes_fact_graph(tmp_path: Path):
    doc = tmp_path / "doc.md"
    doc.write_text("延迟 120 ms，增长 20%。\n", encoding="utf-8")
    out = tmp_path / "facts.json"
    code = cli.main(["facts", str(doc), "--json", str(out)])
    assert code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0.0"
    assert any(fact["kind"] == "number" and fact["unit"] == "ms" for fact in data["facts"])
    assert any(fact["kind"] == "percentage" for fact in data["facts"])
