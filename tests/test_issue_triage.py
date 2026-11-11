from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("triage_issues", ROOT / "scripts" / "triage_issues.py")
assert spec and spec.loader
triage = importlib.util.module_from_spec(spec)
sys.modules["triage_issues"] = triage
spec.loader.exec_module(triage)

NOW = datetime(2026, 11, 8, 12, 0, tzinfo=UTC)


def _state(labels: set[str], **overrides) -> object:
    defaults = {
        "number": 1,
        "labels": labels,
        "assignees": [],
        "comments": [],
        "open_prs": 0,
        "merged_prs": 0,
        "updated_at": NOW,
    }
    defaults.update(overrides)
    return triage.IssueState(**defaults)


def test_routes_actionable_priority_issue() -> None:
    plan = triage.plan_issue(_state({"prio:P0", "enhancement"}), NOW)
    assert plan.add == {"status:needs-triage", "agent:ready"}


def test_epic_is_tracking_and_not_agent_ready() -> None:
    plan = triage.plan_issue(_state({"epic", "prio:P0", "status:in-progress"}), NOW)
    assert plan.add == {"status:tracking"}
    assert plan.remove == {"status:in-progress"}
    assert "agent:ready" not in plan.add


def test_epic_drops_agent_ready() -> None:
    plan = triage.plan_issue(_state({"epic", "agent:ready"}), NOW)
    assert plan.remove == {"agent:ready"}


def test_expired_claim_is_blocked_with_comment() -> None:
    comments = [
        {
            "body": f"{triage.CLAIM_MARKER} nightly: taking this slice",
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(hours=9)).isoformat(),
        }
    ]
    plan = triage.plan_issue(_state({"prio:P0"}, comments=comments), NOW)
    assert plan.add == {"status:blocked", "agent:blocked"}
    assert plan.comment and "claim-expired" in plan.comment


def test_blocked_is_cleared_by_fresh_claim_or_assignee() -> None:
    comments = [
        {
            "body": triage.CLAIM_MARKER,
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(hours=1)).isoformat(),
        }
    ]
    plan = triage.plan_issue(_state({"status:blocked", "prio:P0"}, assignees=["owner"], comments=comments), NOW)
    assert plan.add == {"status:in-progress"}
    assert plan.remove == {"status:blocked"}


def test_blocked_stays_blocked_without_activity() -> None:
    plan = triage.plan_issue(_state({"status:blocked", "prio:P0"}), NOW)
    assert plan.add == {"agent:blocked"}
    assert plan.remove == set()


def test_claim_with_open_pr_is_in_progress() -> None:
    comments = [
        {
            "body": f"{triage.CLAIM_MARKER} branch",
            "created_at": (NOW - timedelta(hours=9)).isoformat(),
        }
    ]
    plan = triage.plan_issue(_state({"prio:P0"}, comments=comments, open_prs=1), NOW)
    assert plan.add == {"status:in-progress"}
    assert not plan.comment


def test_fresh_claim_is_in_progress() -> None:
    comments = [
        {
            "body": triage.CLAIM_MARKER,
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(hours=1)).isoformat(),
        }
    ]
    plan = triage.plan_issue(_state({"prio:P0"}, comments=comments), NOW)
    assert plan.add == {"status:in-progress"}


def test_assignee_is_in_progress() -> None:
    plan = triage.plan_issue(_state({"prio:P1"}, assignees=["owner"]), NOW)
    assert plan.add == {"status:in-progress"}


def test_merged_pr_requires_acceptance() -> None:
    plan = triage.plan_issue(_state({"merged", "prio:P1"}, merged_prs=1), NOW)
    assert plan.add == {"status:needs-acceptance"}
    assert plan.comment and "acceptance" in plan.comment


def test_stale_in_progress_without_owner() -> None:
    plan = triage.plan_issue(
        _state({"status:in-progress", "prio:P1"}, updated_at=NOW - timedelta(days=8)),
        NOW,
    )
    assert plan.add == {"status:stale", "agent:ready"}
    assert plan.remove == {"status:in-progress"}


def test_stale_clears_on_assignee() -> None:
    plan = triage.plan_issue(_state({"status:stale", "prio:P1"}, assignees=["owner"]), NOW)
    assert plan.add == {"status:in-progress"}
    assert plan.remove == {"status:stale"}


def test_plan_is_idempotent_after_labels() -> None:
    plan = triage.plan_issue(_state({"prio:P0"}), NOW)
    next_state = _state({"prio:P0"} | plan.add)
    assert triage.plan_issue(next_state, NOW).empty


def test_linked_prs_accepts_refs_and_closes(monkeypatch) -> None:
    def fake_request(method: str, path: str, token: str, payload=None):
        assert "search/issues" in path
        return {
            "items": [
                {"state": "open", "body": "Closes #42", "pull_request": {"merged_at": None}},
                {"state": "open", "body": "Refs #42", "pull_request": {"merged_at": None}},
                {"state": "closed", "body": "Closes #42", "pull_request": {"merged_at": "2026-11-01T00:00:00Z"}},
                {"state": "closed", "body": "Refs #42", "pull_request": {"merged_at": "2026-11-01T00:00:00Z"}},
                {"state": "closed", "body": "Closes #420", "pull_request": {"merged_at": "2026-11-01T00:00:00Z"}},
            ]
        }

    monkeypatch.setattr(triage, "_request", fake_request)
    assert triage._linked_prs("owner/repo", 42, "token") == (2, 1)


def test_acceptance_comment_not_duplicated() -> None:
    comments = [
        {
            "body": f"{triage.TRIAGE_MARKER}acceptance -->\nrecorded",
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(days=1)).isoformat(),
        }
    ]
    plan = triage.plan_issue(_state({"status:needs-acceptance", "prio:P1"}, comments=comments, merged_prs=1), NOW)
    assert plan.add == set()
    assert plan.comment is None


def test_claim_comment_not_duplicated_after_block() -> None:
    comments = [
        {
            "body": triage.CLAIM_MARKER,
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(hours=9)).isoformat(),
        },
        {
            "body": f"{triage.TRIAGE_MARKER}claim-expired -->\nexpired",
            "user": {"login": "ralf003"},
            "created_at": (NOW - timedelta(hours=8)).isoformat(),
        },
    ]
    plan = triage.plan_issue(_state({"status:blocked"}, comments=comments), NOW)
    assert plan.add == {"agent:blocked"}
    assert plan.comment is None


def test_status_labels_are_defined() -> None:
    assert {"status:in-progress", "status:blocked"} <= set(triage.LABELS)
