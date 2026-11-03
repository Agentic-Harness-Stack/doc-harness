from __future__ import annotations

import json
from pathlib import Path

import pytest
from doc_harness.audit import DiffReport, cli, diff_documents
from doc_harness.audit.diff import render_diff_markdown

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "diff"
CLEAN = [f"clean-{index:02d}" for index in range(1, 6)]
MUTATED = [
    ("mutated-number-01", "fact_lost", "percentage", "P0"),
    ("mutated-unit-01", "unit_mismatch", "number", "P0"),
    ("mutated-date-01", "fact_lost", "date", "P0"),
    ("mutated-negation-01", "fact_added", "negation", "P0"),
    ("mutated-range-01", "fact_lost", "range", "P0"),
]


def _p(name: str, side: str) -> Path:
    return FIXTURES / f"{name}-{side}.md"


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _data(name: str) -> dict:
    return diff_documents(_p(name, "before"), _p(name, "after")).to_dict()


@pytest.mark.parametrize("name", CLEAN)
def test_clean_pairs_have_no_false_positives(name: str):
    report = diff_documents(_p(name, "before"), _p(name, "after"))
    data = report.to_dict()
    assert report.has_hard_drift is False
    assert data["verdict"] == {"status": "clean", "hard_drift": False, "p0": 0, "p1": 0, "warnings": 0}
    assert data["hard_drift"] == [] and data["warnings"] == []


@pytest.mark.parametrize(("name", "kind", "fact_type", "severity"), MUTATED)
def test_mutations_are_detected_with_matching_spans(name: str, kind: str, fact_type: str, severity: str):
    report = diff_documents(_p(name, "before"), _p(name, "after"))
    data = report.to_dict()
    assert report.has_hard_drift is True and data["verdict"]["status"] == "drift"
    assert (kind, fact_type, severity) in {
        (item["kind"], item["fact_type"], item["severity"]) for item in data["hard_drift"]
    }
    for item in data["hard_drift"]:
        assert item["source_span"] or item["rewrite_span"]
        if item["kind"] == "fact_lost":
            assert item["source_span"]["text"] == item["source_text"] and item["rewrite_span"] is None
        elif item["kind"] == "fact_added":
            assert item["rewrite_span"]["text"] == item["rewrite_text"] and item["source_span"] is None
        else:
            assert item["source_span"]["text"] == item["source_text"]
            assert item["rewrite_span"]["text"] == item["rewrite_text"]


def test_report_contract_and_input_errors(tmp_path: Path):
    data = _data("mutated-number-01")
    assert set(data) >= {"source", "rewrite", "verdict", "hard_drift", "warnings", "counts", "limitations"}
    assert data["source"]["sha256"] and data["rewrite"]["sha256"] and data["counts"]["source_facts"] > 0
    json.dumps(data, ensure_ascii=False)
    assert isinstance(diff_documents(_p("clean-01", "before"), _p("clean-01", "after")), DiffReport)
    for args in ((tmp_path / "missing.md", _p("clean-01", "after")), (_p("clean-01", "before"), tmp_path / "x.md")):
        with pytest.raises(FileNotFoundError):
            diff_documents(*args)


def test_unit_mismatch_and_unit_mention_warning(tmp_path: Path):
    mismatch = next(item for item in _data("mutated-unit-01")["hard_drift"] if item["kind"] == "unit_mismatch")
    assert (mismatch["source_text"], mismatch["rewrite_text"], mismatch["count"]) == ("30 分钟", "30 小时", 1)
    changed = diff_documents(
        _write(tmp_path, "before.md", "# 配置\n\n超时时间为 30 分钟。\n"),
        _write(tmp_path, "after.md", "# 配置\n\n超时时间为 45 小时。\n"),
    ).to_dict()
    assert any(item["fact_type"] == "number" for item in changed["hard_drift"])
    assert {(item["fact_type"], item["severity"]) for item in changed["warnings"]} == {("unit", "P2")}


def test_condition_modality_and_synonyms(tmp_path: Path):
    lost = {
        (item["fact_type"], item["severity"])
        for item in diff_documents(
            _write(tmp_path, "b.md", "# 约束\n\n如果超时，任务必须重试。\n"),
            _write(tmp_path, "a.md", "# 约束\n\n任务会重试。\n"),
        ).to_dict()["hard_drift"]
    }
    assert ("condition", "P1") in lost and ("modality", "P1") in lost
    synonyms = diff_documents(
        _write(tmp_path, "sb.md", "# 约束\n\n产品目前应当在 2 个工作日内响应，尚未完成验收。\n"),
        _write(tmp_path, "sa.md", "# 约束\n\n产品当前应该在 2 个工作日内响应，未完成验收。\n"),
    ).to_dict()
    assert synonyms["hard_drift"] == [] and synonyms["warnings"] == []


def test_source_drift_levels(tmp_path: Path):
    usable = diff_documents(
        _write(tmp_path, "ub.md", "# 报告\n\n成本下降 18%（来源：https://example.com/report）。\n"),
        _write(tmp_path, "ua.md", "# 报告\n\n成本下降 18%。\n"),
    ).to_dict()
    assert ("fact_lost", "source", "P1") in {
        (item["kind"], item["fact_type"], item["severity"]) for item in usable["hard_drift"]
    }
    vague = diff_documents(
        _write(tmp_path, "vb.md", "# 报告\n\n据内部数据显示，成本下降 18%。\n"),
        _write(tmp_path, "va.md", "# 报告\n\n成本下降 18%。\n"),
    ).to_dict()
    assert vague["hard_drift"] == []
    assert ("fact_lost", "P2") in {(item["kind"], item["severity"]) for item in vague["warnings"]}
    added = diff_documents(
        _write(tmp_path, "ab.md", "# 报告\n\n成本下降 18%。\n"),
        _write(tmp_path, "aa.md", "# 报告\n\n成本下降 18%（数据来源：SRE 手册）。\n"),
    ).to_dict()
    assert ("fact_added", "P2") in {(item["kind"], item["severity"]) for item in added["warnings"]}


def test_roadmap_drift_and_missing_section(tmp_path: Path):
    before = _write(
        tmp_path,
        "rb.md",
        "# 实施计划\n\n- 负责人：平台组\n- 前置依赖：网关改造完成\n"
        "- 验收标准：错误率低于 1%\n- 停止条件：连续失败则回滚\n",
    )
    after = _write(tmp_path, "ra.md", "# 实施计划（改写）\n\n- 负责人：平台组\n- 验收标准：错误率低于 1%\n")
    lost = [
        item for item in diff_documents(before, after).to_dict()["hard_drift"] if item["kind"] == "roadmap_marker_lost"
    ]
    assert {item["title"] for item in lost} == {"路线图丢失前置依赖", "路线图丢失停止/回退条件"}
    assert all(item["source_span"] and item["rewrite_span"] for item in lost)
    missing = diff_documents(before, _write(tmp_path, "nr.md", "# 说明\n\n没有排期内容。\n")).to_dict()
    assert ("roadmap_missing", "P1") in {(item["kind"], item["severity"]) for item in missing["hard_drift"]}


def test_duplicate_fact_removal_is_detected(tmp_path: Path):
    data = diff_documents(
        _write(tmp_path, "db.md", "# 指标\n\n覆盖率为 1%，采样率为 1%。\n"),
        _write(tmp_path, "da.md", "# 指标\n\n覆盖率为 1%。\n"),
    ).to_dict()
    assert ("fact_lost", "percentage", 1) in {
        (item["kind"], item["fact_type"], item["count"]) for item in data["hard_drift"]
    }


def test_cli_exit_codes_and_internal_error(tmp_path: Path, monkeypatch, capsys):
    assert cli.main(["diff", str(_p("clean-01", "before")), str(_p("clean-01", "after"))]) == 0
    assert cli.main(["diff", str(_p("mutated-unit-01", "before")), str(_p("mutated-unit-01", "after"))]) == 1
    assert cli.main(["diff", str(tmp_path / "missing.md"), str(_p("clean-01", "after"))]) == 2
    assert cli.main(["diff", str(_write(tmp_path, "input.pdf", "x")), str(_p("clean-01", "after"))]) == 2

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(cli, "diff_documents", boom)
    assert cli.main(["diff", str(_p("clean-01", "before")), str(_p("clean-01", "after"))]) == 4
    assert "E_DIFF_FAILED" in capsys.readouterr().err


def test_cli_outputs_and_stdout_formats(tmp_path: Path, capsys):
    out_json, out_md = tmp_path / "diff.json", tmp_path / "diff.md"
    code = cli.main(
        [
            "diff",
            str(_p("mutated-negation-01", "before")),
            str(_p("mutated-negation-01", "after")),
            "--json",
            str(out_json),
            "--markdown",
            str(out_md),
        ]
    )
    assert code == 1 and json.loads(out_json.read_text(encoding="utf-8"))["hard_drift"]
    assert "事实漂移" in out_md.read_text(encoding="utf-8")
    clean = diff_documents(_p("clean-01", "before"), _p("clean-01", "after"))
    assert "CLEAN" in render_diff_markdown(clean) and "未检测到受保护事实漂移" in render_diff_markdown(clean)
    drift_text = render_diff_markdown(diff_documents(_p("mutated-range-01", "before"), _p("mutated-range-01", "after")))
    assert "DRIFT" in drift_text and "10-20 个服务" in drift_text and "## 硬漂移" in drift_text
    assert cli.main(["diff", str(_p("clean-02", "before")), str(_p("clean-02", "after")), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"]["status"] == "clean"
    code = cli.main(["diff", str(_p("mutated-number-01", "before")), str(_p("mutated-number-01", "after"))])
    assert code == 1 and "DRIFT" in capsys.readouterr().out
