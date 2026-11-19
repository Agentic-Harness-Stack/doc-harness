from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

# `check_commits` and `check_pr_title` import the shared type list by name, so the
# loader has to make `scripts/` importable the way running them directly does.
if str(SCRIPTS) not in sys.path:
    sys.path.append(str(SCRIPTS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_pr_size_bootstrap_is_restricted_to_13():
    mod = load("check_pr_size")
    assert mod.bootstrap_exception_allowed({"size:bootstrap"}, "Bootstrap-Exception: 2999-12-31")
    assert not mod.bootstrap_exception_allowed({"size:bootstrap"}, "Bootstrap-Exception: 2000-01-01")
    assert not mod.bootstrap_exception_allowed(set(), "Bootstrap-Exception: 2999-12-31")
    assert not mod.bootstrap_exception_allowed({"size:bootstrap"}, "no exception")
    assert not mod.bootstrap_exception_allowed({"size:justified"}, "13")


def test_pr_title_validation():
    mod = load("check_pr_title")
    assert mod.validate_title("docs(process): add review checklist")
    assert mod.validate_title("fix(cli)!: change exit code")
    assert mod.validate_title("build(deps): bump pydantic from 2.14.2 to 2.14.3")
    assert mod.validate_title("style: reformat")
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
    # Dependabot writes this form verbatim; it is a valid Conventional Commit and
    # used to fail the gate on every dependency PR.
    assert mod.validate_subject("build(deps): bump pydantic from 2.14.2 to 2.14.3")
    assert mod.validate_subject("style: reformat")
    assert not mod.validate_subject("random message")
    assert not mod.validate_subject("docs: " + "x" * 80)
    assert not mod.validate_subject("Merge abc123 into def456")


def test_working_agreements_type_list_matches_commit_types():
    from commit_types import COMMIT_TYPES

    text = (ROOT / "docs/process/WORKING-AGREEMENTS.md").read_text(encoding="utf-8")
    match = re.search(r"\^\((feat\|[^)]+)\)", text)
    assert match, "WORKING-AGREEMENTS.md is missing the conventional type regex"
    assert set(match.group(1).split("|")) == set(COMMIT_TYPES)


def test_both_linters_share_one_type_list():
    """Adding a type to one gate must not split it from the other."""

    commits = load("check_commits")
    title = load("check_pr_title")
    assert commits.COMMIT_RE.pattern == title.TITLE_RE.pattern

    # The tuple is the source of truth; both regexes are built from it.
    from commit_types import COMMIT_TYPES

    assert set(COMMIT_TYPES) == {
        "feat",
        "fix",
        "rule",
        "contract",
        "docs",
        "test",
        "ci",
        "chore",
        "refactor",
        "perf",
        "revert",
        "build",
        "style",
    }
    for commit_type in COMMIT_TYPES:
        assert commits.validate_subject(f"{commit_type}: x"), commit_type
        assert title.validate_title(f"{commit_type}: x"), commit_type


def test_a_type_with_a_metacharacter_matches_itself():
    """The alternation is built from escaped values, not from raw strings."""

    import re

    from commit_types import subject_pattern

    # `c++` reads as a possessive quantifier (`c+` followed by `+`), so the raw
    # alternation accepts `c: x` and rejects `c++: x`; a `(` would not compile at all.
    pattern = re.compile(subject_pattern(("c++", "ci/v2")))
    assert pattern.match("c++: x")
    assert pattern.match("ci/v2(scope): x")
    assert not pattern.match("c: x")
    assert not pattern.match("ci: x")


def test_importing_a_validator_does_not_mutate_sys_path():
    """The shared list is loaded by path, so neither validator edits `sys.path`.

    Appending was the previous fix; it moved the shared list to the *end* of the
    search path, where any other `commit_types` module would win. Inserting at the
    front risked shadowing stdlib. Loading by path has neither failure mode.
    """

    before = list(sys.path)
    load("check_commits")
    load("check_pr_title")

    assert sys.path == before


def test_a_blank_type_is_rejected():
    """An empty member would compile to `^()...`, which accepts every subject."""

    import pytest
    from commit_types import subject_pattern

    for bad in ((), ("feat", ""), ("feat", "   "), ("feat", " feat ")):
        with pytest.raises(ValueError):
            subject_pattern(bad)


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
    assert mod.validate_record(_record(), "abc", "nightly-1", "ralf003", "ralf003") == []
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
    assert any("integer" in e for e in mod.validate_record(_record(kilo_critical="x"), "abc", "nightly-1"))


def test_review_record_parser_is_block_scoped():
    mod = load("check_review_record")
    canonical = "```text\nreview-record: v1\nverdict: APPROVE\n```\n"
    assert mod.parse_record(canonical) == {"verdict": "APPROVE"}
    shadow = canonical + "review-record: v1\nreviewer: x\n"
    try:
        mod.parse_record(shadow)
    except ValueError as exc:
        assert "exactly one" in str(exc)
    else:
        raise AssertionError("shadow accepted")
    indented = "    review-record: v1\n    verdict: APPROVE\n"
    assert mod.parse_record(indented) == {"verdict": "APPROVE"}
    try:
        mod.parse_record("review-record: v1\nreviewer: a\n\nreview-record: v1\nreviewer: b\n")
    except ValueError as exc:
        assert "exactly one" in str(exc)
    else:
        raise AssertionError("multiple accepted")


def test_review_gate_dependency_bot_exemption():
    mod = load("review_gate")
    assert mod.dependency_bot("dependabot[bot]")
    assert not mod.dependency_bot("ralf003")
    assert mod.latest_record(
        [{"user": {"login": "ralf003"}, "body": "review-record: v1\nverdict: APPROVE"}],
        "ralf003",
    )
    assert not mod.latest_record(
        [{"user": {"login": "someone"}, "body": "review-record: v1\nverdict: APPROVE"}],
        "ralf003",
    )
