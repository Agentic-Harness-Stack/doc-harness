from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.append(str(SCRIPTS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_risk_precedence_and_fail_closed():
    mod = load("agent_gate_common")
    assert mod.classify([".github/workflows/ci.yml"]) == {
        "risk": "R2a",
        "hard": True,
        "truth": False,
        "paths": [".github/workflows/ci.yml"],
    }
    assert mod.classify(["scripts/review_gate.py"])["hard"] is False
    assert mod.classify(["scripts/review_gate.py"])["risk"] == "R2a"
    assert mod.classify(["tests/test_tooling.py"])["risk"] == "R1"
    assert mod.classify(["docs/README.md"])["risk"] == "R0"
    assert mod.classify(["docs/process/CI.md"])["hard"] is True
    assert mod.classify(["unknown.bin"])["risk"] == "R2b"


def test_kilo_verdict_is_strict_json_or_single_marker():
    mod = load("agent_gate_common")
    head = "a" * 40
    assert (
        mod.parse_kilo('{"schema":"kilo-verdict-v1","head_sha":"' + head + '","critical":0,"warning":0}')["critical"]
        == 0
    )
    assert mod.parse_kilo(f"kilo-verdict: head={head} critical=0 warning=0")["warning"] == 0
    assert (
        mod.parse_kilo(
            f"kilo-verdict: head={head} critical=0 warning=0\nkilo-verdict: head={head} critical=0 warning=0"
        )
        is None
    )
    assert mod.parse_kilo("") is None
    assert mod.parse_kilo("something else") is None


def test_approval_requires_head_and_no_changes_requested():
    mod = load("agent_gate_common")
    head = "a" * 40
    approved = {
        "state": "APPROVED",
        "commit_id": head,
        "author_association": "MEMBER",
        "submitted_at": "2026-11-19T00:00:00Z",
        "user": {"login": "maintainer"},
    }
    changes = {
        "state": "CHANGES_REQUESTED",
        "commit_id": head,
        "author_association": "MEMBER",
        "submitted_at": "2026-11-19T01:00:00Z",
        "user": {"login": "maintainer"},
    }
    assert mod.approval_for_head([approved], head, "author")[0] is True
    assert mod.approval_for_head([approved, changes], head, "author")[0] is False
    assert mod.approval_for_head([approved], "b" * 40, "author")[0] is False
    assert mod.approval_for_head([{**approved, "user": {"login": "author"}}], head, "author")[0] is False


def test_waiver_requires_association_and_future_expiry():
    mod = load("agent_gate_common")
    head = "a" * 40
    body = f"<!-- waiver-v1 head={head} findings=W1 expires=2999-01-01T00:00:00Z reason=accepted -->"
    assert mod.find_waiver([{"body": body, "author_association": "OWNER"}], head) == {"W1"}
    assert mod.find_waiver([{"body": body, "author_association": "NONE"}], head) is None
    assert mod.find_waiver([{"body": body.replace("2999", "2000"), "author_association": "OWNER"}], head) is None


def test_escalation_hash_and_head_binding():
    mod = load("agent_gate_common")
    head = "a" * 40
    report = "A7 report: PASS\nNo findings."
    body = f"<!-- escalation-v1 head={head} role=a7 verdict=PASS report_sha256={mod.sha256(report)} -->\n{report}"
    assert mod.find_escalation([{"body": body, "user": {"login": "ralf003"}}], head, "a7", ["ralf003"]) is True
    assert mod.find_escalation([{"body": body, "user": {"login": "author"}}], head, "a7", ["ralf003"]) is False
    assert mod.find_escalation([{"body": body, "user": {"login": "ralf003"}}], "b" * 40, "a7", ["ralf003"]) is False
    assert (
        mod.find_escalation([{"body": body + "\ntampered", "user": {"login": "ralf003"}}], head, "a7", ["ralf003"])
        is False
    )


def test_kilo_comment_parser_reads_status_and_warning_ids():
    mod = load("agent_gate_common")
    body = """<!-- kilo-review -->

## Code Review Summary

**Status:** 15 Issues Found | **Recommendation:** Address before merge

| Severity | Count |
|----------|-------|
| CRITICAL | 1 |
| WARNING | 14 |

#### WARNING
| File | Line | Issue |
|------|------|-------|
| `scripts/guardian.py` | 89 | reads text |
"""
    parsed = mod.parse_kilo_comment(body)
    assert parsed is not None
    assert parsed["critical"] == 1
    assert parsed["warning"] == 14
    assert parsed["warning_ids"] == ["scripts/guardian.py:89"]
    assert mod.parse_kilo_comment("no marker") is None


def test_find_kilo_comment_requires_bot_login_and_freshness():
    mod = load("agent_gate_common")
    body = "<!-- kilo-review -->\n\n**Status:** No issues found\n"
    comment = {"body": body, "user": {"login": "kilo-code-bot[bot]"}, "created_at": "2026-11-19T04:00:00Z"}
    assert mod.find_kilo_comment([comment], "2026-11-19T03:00:00Z") is comment
    assert mod.find_kilo_comment([comment], "2026-11-19T05:00:00Z") is None
    assert mod.find_kilo_comment([{**comment, "user": {"login": "author"}}], "") is None


def test_approval_comment_binds_head_and_scope():
    mod = load("agent_gate_common")
    head = "a" * 40
    normal = {
        "body": f"<!-- approval-v1 head={head} verdict=APPROVE scope=normal -->",
        "user": {"login": "maintainer"},
        "author_association": "MEMBER",
    }
    self_ping = {
        "body": f"<!-- approval-v1 head={head} verdict=APPROVE scope=owner-self-review -->",
        "user": {"login": "author"},
        "author_association": "OWNER",
    }
    bad_self = {
        "body": f"<!-- approval-v1 head={head} verdict=APPROVE scope=normal -->",
        "user": {"login": "author"},
        "author_association": "OWNER",
    }
    assert mod.find_approval_comment([normal], head, "author") == "normal"
    assert mod.find_approval_comment([self_ping], head, "author") == "owner-self-review"
    assert mod.find_approval_comment([bad_self], head, "author") is None
    assert mod.find_approval_comment([normal], "b" * 40, "author") is None


def test_owner_self_review_report_binds_head():
    mod = load("agent_gate_common")
    head = "a" * 40
    report = "Adversarial review: PASS"
    body = (
        f"<!-- review-report-v1 head={head} role=review verdict=PASS "
        f"report_sha256={mod.sha256(report)} scope=owner-self-review -->\n{report}"
    )
    assert mod.find_escalation([{"body": body, "user": {"login": "ralf003"}}], head, "review", ["ralf003"], "ralf003")
    normal = body.replace(" scope=owner-self-review", "")
    assert not mod.find_escalation(
        [{"body": normal, "user": {"login": "ralf003"}}], head, "review", ["ralf003"], "ralf003"
    )


def test_dependency_bot_carveout_is_narrow():
    mod = load("agent_gate_common")
    assert mod.is_dependency_bot("dependabot[bot]")
    assert mod.dependency_paths_only(["uv.lock"])
    assert not mod.dependency_paths_only([".github/workflows/ci.yml"])
    assert mod.dependency_major_update("Bump mypy from 1.20.2 to 2.4.1")
    assert not mod.dependency_major_update("Bump group with 5 updates")


def test_kilo_comment_parser_accepts_chinese_status():
    mod = load("agent_gate_common")
    body = """<!-- kilo-review -->

## Code Review Summary

**状态：** 有建议（0 阻断 / 2 major / 2 suggestion） | **Recommendation:** Address before merge

| Severity | Count |
|----------|-------|
| CRITICAL | 0 |
| WARNING | 2 |
"""
    parsed = mod.parse_kilo_comment(body)
    assert parsed is not None
    assert parsed["critical"] == 0
    assert parsed["warning"] == 2


def test_hard_scope_is_narrow():
    mod = load("agent_gate_common")
    release = mod.classify(["docs/process/RELEASE-CHECKLIST.md"])
    assert release["hard"] is False
    assert release["risk"] == "R2b"
    policy = mod.classify(["docs/process/UNIFIED-AGENT-WORKFLOW.md"])
    assert policy["hard"] is True
    assert policy["risk"] == "R2b"
    audit = mod.classify(["packages/doc-harness-audit/src/x.py"])
    assert audit["hard"] is False
    assert audit["risk"] == "R2b"
    contracts = mod.classify(["packages/doc-harness-contracts/src/x.py"])
    assert contracts["hard"] is True
    lock = mod.classify(["uv.lock"])
    assert lock["hard"] is False
    assert lock["risk"] == "R2b"
    dependabot = mod.classify([".github/dependabot.yml"])
    assert dependabot["hard"] is False
    assert dependabot["risk"] == "R2b"
