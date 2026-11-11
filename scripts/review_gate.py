#!/usr/bin/env python3
"""Create the required `review-gate` check for a PR head.

The check is created from a GitHub event:
- dependabot PR: pass on `pull_request`, relying on CI;
- other PR: wait for a trusted `review-record: v1` comment, then validate it
  against the exact head and create the check on that head.

The workflow runs on `issue_comment`, so the check appears when the QM posts the
record; the QM does not need to re-run CI.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

from check_review_record import MARKER, parse_record, validate_record

API = "https://api.github.com"
TRUSTED_AUTHOR = os.environ.get("REVIEW_TRUSTED_AUTHOR", "ralf003")


def dependency_bot(login: str) -> bool:
    return login in {"dependabot[bot]", "dependabot"}


def latest_record(comments: list[dict[str, Any]], trusted: str) -> tuple[dict[str, str], str] | None:
    for comment in reversed(comments):
        if str(comment.get("user", {}).get("login")) != trusted:
            continue
        body = str(comment.get("body", ""))
        if MARKER not in [line.strip() for line in body.splitlines()]:
            continue
        return parse_record(body), trusted
    return None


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


def _request(method: str, path: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "doc-harness-review-gate",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path}: HTTP {exc.code} {detail}") from exc


def post_check(token: str, repo: str, head: str, conclusion: str, summary: str) -> None:
    _request(
        "POST",
        f"/repos/{repo}/check-runs",
        token,
        {
            "name": "review-gate",
            "head_sha": head,
            "status": "completed",
            "conclusion": conclusion,
            "completed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "output": {"title": "review-gate", "summary": summary[:65000]},
        },
    )


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not token or not repo or not event_path:
        print("GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_EVENT_PATH are required", file=sys.stderr)
        return 2
    with open(event_path, encoding="utf-8") as handle:
        event = json.loads(handle.read())
    kind = os.environ.get("GITHUB_EVENT_NAME", "")
    head = ""
    try:
        if kind == "pull_request_target":
            pr = event["pull_request"]
            if not dependency_bot(str(pr["user"]["login"])):
                print("non-bot PR: waiting for review-record")
                return 0
            post_check(
                token, repo, str(pr["head"]["sha"]), "success", "Dependency bot exemption: CI gate is authoritative."
            )
            return 0
        if kind != "issue_comment" or "pull_request" not in event.get("issue", {}):
            return 0
        issue = event["issue"]
        pr = _request("GET", f"/repos/{repo}/pulls/{issue['number']}", token)
        head = str(pr["head"]["sha"])
        comments = _paged(f"/repos/{repo}/issues/{issue['number']}/comments", token)
        selected = latest_record(comments, TRUSTED_AUTHOR)
        if selected is None:
            return 0
        record, comment_author = selected
        errors = validate_record(
            record,
            str(pr["head"]["sha"]),
            record.get("author_session", ""),
            comment_author,
            str(pr["user"]["login"]),
        )
        if errors:
            post_check(token, repo, str(pr["head"]["sha"]), "failure", "; ".join(errors))
            return 1
        post_check(token, repo, str(pr["head"]["sha"]), "success", "review-record validated for the exact head")
        return 0
    except (RuntimeError, ValueError, KeyError) as exc:
        if head:
            post_check(token, repo, str(head), "failure", str(exc))
        print(f"review-gate failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
