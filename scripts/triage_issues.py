#!/usr/bin/env python3
"""Durable, idempotent issue triage for GitHub Actions.

The workflow runs this on a schedule and on issue events. It never edits source
or issues comments repeatedly: every action is derived from the current labels,
comments, linked PRs, and timestamps.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

API = "https://api.github.com"
CLAIM_TTL_HOURS = 8
STALE_DAYS = 7
STATUS_PREFIX = "status:"
CLAIM_MARKER = "<!-- nightly-claim -->"
TRUSTED_ACTORS = set(os.environ.get("TRIAGE_TRUSTED_ACTORS", "ralf003,github-actions[bot]").split(","))
TRIAGE_MARKER = "<!-- issue-triage:"
LABELS: dict[str, tuple[str, str]] = {
    "epic": ("5319e7", "Multi-issue epic; not directly actionable"),
    "tracking": ("0e8a16", "Long-lived tracker; not directly actionable"),
    "agent:ready": ("1d76db", "Actionable and ready for an agent claim"),
    "agent:blocked": ("b60205", "Blocked on owner/dependency"),
    "status:needs-triage": ("fbca04", "Needs routing or priority"),
    "status:tracking": ("0e8a16", "Epic/tracker; excluded from nightly"),
    "status:in-progress": ("1d76db", "A live claim, branch, assignee, or open PR exists"),
    "status:blocked": ("b60205", "Blocked on owner/dependency or an expired claim"),
    "status:needs-acceptance": ("d4c5f9", "Linked PR merged; acceptance evidence pending"),
    "status:stale": ("ededed", "No owner/PR update within stale window"),
}


@dataclass(frozen=True)
class IssueState:
    number: int
    labels: set[str]
    assignees: list[str]
    comments: list[dict[str, Any]]
    open_prs: int
    merged_prs: int
    updated_at: datetime


@dataclass
class TriagePlan:
    add: set[str] = field(default_factory=set)
    remove: set[str] = field(default_factory=set)
    comment: str | None = None

    @property
    def empty(self) -> bool:
        return not self.add and not self.remove and not self.comment


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _trusted(item: dict[str, Any]) -> bool:
    user = item.get("user") or {}
    login = str(user.get("login") or "")
    return bool(login) and login in TRUSTED_ACTORS


def _marker(comments: list[dict[str, Any]], marker: str) -> bool:
    return any(_trusted(item) and marker in str(item.get("body", "")) for item in comments)


def _claim_age(comments: list[dict[str, Any]], now: datetime) -> timedelta | None:
    for item in reversed(comments):
        if not _trusted(item) or CLAIM_MARKER not in str(item.get("body", "")):
            continue
        try:
            return now - _parse(str(item["created_at"]))
        except (KeyError, ValueError):
            return None
    return None


def plan_issue(state: IssueState, now: datetime) -> TriagePlan:
    labels = set(state.labels)
    statuses = {label for label in labels if label.startswith(STATUS_PREFIX)}
    plan = TriagePlan()
    desired: str | None = None
    claim_age = _claim_age(state.comments, now)

    if "epic" in labels or "tracking" in labels:
        desired = "status:tracking"
    elif "status:blocked" in labels:
        if claim_age is not None and claim_age <= timedelta(hours=CLAIM_TTL_HOURS):
            desired = "status:in-progress"
        else:
            desired = "status:blocked"
    elif state.merged_prs > 0 or "status:needs-acceptance" in labels:
        desired = "status:needs-acceptance"
        if not _marker(state.comments, f"{TRIAGE_MARKER}acceptance -->"):
            plan.comment = (
                f"{TRIAGE_MARKER}acceptance -->\n"
                "A merged PR references this issue. Record acceptance evidence "
                "(command/check + result) before closing; the timer does not auto-close."
            )
    elif claim_age is not None and claim_age > timedelta(hours=CLAIM_TTL_HOURS) and state.open_prs == 0:
        desired = "status:blocked"
        if not _marker(state.comments, f"{TRIAGE_MARKER}claim-expired -->"):
            plan.comment = (
                f"{TRIAGE_MARKER}claim-expired -->\n"
                f"Agent claim is older than {CLAIM_TTL_HOURS}h with no open PR. "
                "The claim lease expired; re-claim with `nightly-claim` or mark "
                "`status:blocked` with the blocker."
            )
    elif claim_age is not None or state.open_prs > 0 or state.assignees:
        desired = "status:in-progress"
    elif "status:in-progress" in labels:
        if not state.assignees and not state.open_prs and now - state.updated_at > timedelta(days=STALE_DAYS):
            desired = "status:stale"
            if not _marker(state.comments, f"{TRIAGE_MARKER}stale -->"):
                plan.comment = (
                    f"{TRIAGE_MARKER}stale -->\n"
                    f"`status:in-progress` has no assignee or open PR for {STALE_DAYS} days. "
                    "Re-claim with an owner/branch, or move it back to triage."
                )
        else:
            desired = "status:in-progress"
    elif "status:stale" in labels:
        desired = (
            "status:in-progress" if (state.open_prs > 0 or state.assignees or claim_age is not None) else "status:stale"
        )
    elif not statuses:
        desired = "status:needs-triage"
    elif len(statuses) == 1:
        desired = next(iter(statuses))
    else:
        desired = "status:needs-triage"

    if desired is not None:
        plan.add = {desired} - labels
        plan.remove = statuses - {desired}

    actionable = "epic" not in labels and "tracking" not in labels
    if (
        not actionable
        or desired
        in {
            "status:blocked",
            "status:in-progress",
            "status:needs-acceptance",
            "status:tracking",
        }
    ) and "agent:ready" in labels:
        plan.remove.add("agent:ready")
    has_agent = any(label.startswith("agent:") for label in labels)
    if (
        actionable
        and desired in {"status:needs-triage", "status:stale"}
        and not has_agent
        and labels & {"prio:P0", "prio:P1"}
    ):
        plan.add.add("agent:ready")
    if desired == "status:blocked":
        if "agent:blocked" not in labels:
            plan.add.add("agent:blocked")
    elif "agent:blocked" in labels:
        plan.remove.add("agent:blocked")
    return plan


def _request(method: str, path: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "doc-harness-triage",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path}: HTTP {exc.code} {detail}") from exc


def _paged(path: str, token: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    page = 1
    while True:
        separator = "&" if "?" in path else "?"
        batch = _request("GET", f"{path}{separator}per_page=100&page={page}", token)
        if not batch:
            break
        results.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return results


def _linked_prs(repo: str, number: int, token: str) -> tuple[int, int]:
    open_count = 0
    merged_count = 0
    query = f'repo:{repo} is:pr ("Closes #{number}" OR "Refs #{number}")'
    result = _request("GET", f"/search/issues?q={urllib.parse.quote(query)}&per_page=100", token)
    closes = re.compile(rf"\bCloses\s+#{number}\b", re.IGNORECASE)
    refs = re.compile(rf"\bRefs\s+#{number}\b", re.IGNORECASE)
    for item in result.get("items", []):
        body = str(item.get("body", ""))
        pull = item.get("pull_request", {})
        if item.get("state") == "open" and (closes.search(body) or refs.search(body)):
            open_count += 1
        elif closes.search(body) and pull.get("merged_at"):
            merged_count += 1
    return open_count, merged_count


def _ensure_labels(repo: str, token: str) -> None:
    existing = {item["name"] for item in _request("GET", f"/repos/{repo}/labels?per_page=100", token)}
    for name, (color, description) in LABELS.items():
        if name in existing:
            continue
        _request(
            "POST",
            f"/repos/{repo}/labels",
            token,
            {"name": name, "color": color, "description": description},
        )


def _apply(repo: str, issue: IssueState, plan: TriagePlan, token: str) -> None:
    for label in sorted(plan.remove):
        _request("DELETE", f"/repos/{repo}/issues/{issue.number}/labels/{urllib.parse.quote(label)}", token)
    if plan.add:
        _request("POST", f"/repos/{repo}/issues/{issue.number}/labels", token, {"labels": sorted(plan.add)})
    if plan.comment:
        _request("POST", f"/repos/{repo}/issues/{issue.number}/comments", token, {"body": plan.comment})


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        print("GITHUB_TOKEN and GITHUB_REPOSITORY are required", file=sys.stderr)
        return 2
    dry_run = os.environ.get("TRIAGE_DRY_RUN", "").lower() in {"1", "true", "yes"}
    now = datetime.now(UTC)
    try:
        _ensure_labels(repo, token) if not dry_run else None
        issues = _paged(f"/repos/{repo}/issues?state=open", token)
        for raw in issues:
            if "pull_request" in raw:
                continue
            comments = _paged(f"/repos/{repo}/issues/{raw['number']}/comments", token)
            open_prs, merged_prs = _linked_prs(repo, raw["number"], token)
            state = IssueState(
                number=raw["number"],
                labels={item["name"] for item in raw.get("labels", [])},
                assignees=[item["login"] for item in raw.get("assignees", [])],
                comments=comments,
                open_prs=open_prs,
                merged_prs=merged_prs,
                updated_at=_parse(raw["updated_at"]),
            )
            plan = plan_issue(state, now)
            if plan.empty:
                print(f"#{state.number}: no change")
                continue
            print(f"#{state.number}: +{sorted(plan.add)} -{sorted(plan.remove)} comment={bool(plan.comment)}")
            if not dry_run:
                _apply(repo, state, plan, token)
    except RuntimeError as exc:
        print(f"triage failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
