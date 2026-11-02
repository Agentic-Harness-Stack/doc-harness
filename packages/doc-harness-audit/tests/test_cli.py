from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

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
    assert proc.returncode == 1, proc.stderr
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
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    validate_report(report)
    assert report["verdict"]["status"] == "fail"
