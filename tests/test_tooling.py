from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_pr_size_bootstrap_is_restricted_to_13():
    mod = load("check_pr_size")
    assert mod.bootstrap_exception_allowed({"size:bootstrap"}, "13")
    assert not mod.bootstrap_exception_allowed({"size:bootstrap"}, "99")
    assert not mod.bootstrap_exception_allowed({"size:justified"}, "13")


def test_pr_title_validation():
    mod = load("check_pr_title")
    assert mod.validate_title("docs(process): add review checklist")
    assert mod.validate_title("fix(cli)!: change exit code")
    assert not mod.validate_title("random title")
    assert not mod.validate_title("docs: " + "x" * 80)


def test_dco_signoff_detection():
    mod = load("check_dco")
    assert mod.has_signoff("Subject\n\nSigned-off-by: A <a@example.com>")
    assert not mod.has_signoff("Subject\n\nbody")


def test_privacy_scan_text():
    mod = load("check_privacy")
    assert mod.scan_text("token sk-" + "a" * 24)
    assert mod.scan_text("path " + "/" + "home/alice/project")
    assert not mod.scan_text("ordinary text with /api/v1/users")


def test_commit_message_validation():
    mod = load("check_commits")
    assert mod.validate_subject("ci(process): add commit lint")
    assert mod.validate_subject("fix: bug")
    assert not mod.validate_subject("random message")
    assert not mod.validate_subject("docs: " + "x" * 80)
    assert not mod.validate_subject("Merge abc123 into def456")


def test_commit_read_failure_is_none():
    mod = load("check_commits")
    assert mod.read_subjects("definitely-not-a-ref") is None


def _record(**overrides):
    base = {
        "reviewer": "QM/A6/A7",
        "reviewer_login": "ralf003",
        "reviewer_session": "qm-1",
        "reviewer_kind": "agent",
        "author": "ralf003",
        "author_session": "nightly-1",
        "head_sha": "abc",
        "verdict": "APPROVE",
        "a6": "PASS",
        "a7": "PASS",
        "kilo_critical": "0",
        "kilo_warning": "0",
        "scope": "docs",
        "not_reviewed": "remote CI",
        "evidence": "pytest",
        "blocking": "0",
    }
    base.update(overrides)
    return base


def test_review_record_validation():
    mod = load("check_review_record")
    assert mod.validate_record(_record(), "abc", "nightly-1", "ralf003") == []
    assert any("head_sha" in e for e in mod.validate_record(_record(head_sha="def"), "abc", "nightly-1"))
    assert any("blocking" in e for e in mod.validate_record(_record(blocking="1"), "abc", "nightly-1"))
    assert any("kilo_warning" in e for e in mod.validate_record(_record(kilo_warning="2"), "abc", "nightly-1"))
    assert any("session" in e for e in mod.validate_record(_record(reviewer_session="nightly-1"), "abc", "nightly-1"))
    assert any("verdict" in e for e in mod.validate_record(_record(verdict="COMMENT"), "abc", "nightly-1"))
    assert any("reviewer_kind" in e for e in mod.validate_record(_record(reviewer_kind="bot"), "abc", "nightly-1"))
    assert any("author_session" in e for e in mod.validate_record(_record(), "abc", "other"))
    assert any("reviewer_login" in e for e in mod.validate_record(_record(), "abc", "nightly-1", "other", "ralf003"))
    assert any(
        "human reviewer" in e
        for e in mod.validate_record(_record(reviewer_kind="human"), "abc", "nightly-1", "ralf003", "ralf003")
    )
    assert any(
        "author" in e for e in mod.validate_record(_record(author="evil"), "abc", "nightly-1", "ralf003", "ralf003")
    )
    assert any("integer" in e for e in mod.validate_record(_record(kilo_critical="x"), "abc", "nightly-1"))


def test_review_record_parser_is_block_scoped():
    mod = load("check_review_record")
    text = "noise: 1\n`verdict: APPROVE`\nreview-record: v1\nreviewer: x\n"
    fields = mod.parse_record(text)
    assert fields == {"reviewer": "x"}
    try:
        mod.parse_record("review-record: v1\nreviewer: a\nreviewer: b\n")
    except ValueError as exc:
        assert "duplicate" in str(exc)
    else:
        raise AssertionError("duplicate key accepted")
    assert mod.parse_record("review-record: v1\nunknown: value\n") == {}
    assert mod.parse_record("review-record: v1\na6: PASS\na7: PASS\n") == {"a6": "PASS", "a7": "PASS"}
    canonical = "```text\nreview-record: v1\nverdict: APPROVE\n```\n"
    assert mod.parse_record(canonical) == {"verdict": "APPROVE"}
    shadow = canonical + "review-record: v1\nreviewer: x\n"
    try:
        mod.parse_record(shadow)
    except ValueError as exc:
        assert "multiple" in str(exc)
    else:
        raise AssertionError("shadow marker accepted")
    indented = "    review-record: v1\n    verdict: APPROVE\n"
    assert mod.parse_record(indented) == {"verdict": "APPROVE"}
    try:
        mod.parse_record("review-record: v1\nreviewer: a\n\nreview-record: v1\nreviewer: b\n")
    except ValueError as exc:
        assert "multiple" in str(exc)
    else:
        raise AssertionError("multiple markers accepted")
