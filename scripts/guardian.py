#!/usr/bin/env python3
"""Deterministic merge guardian for the unified agent workflow.

It reads exact-head checks and the review-gate summary, then performs a CAS
rebase merge. It never runs pull-request code and never uses labels as approval.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_gate_common import (
    CI_GATE,
    REVIEW_CHECK,
    api,
    find_check,
    paged,
    repository,
    token,
)

SKIP_LABELS = {"hold", "needs-human", "guardian:hold", "security-incident", "gate-break-glass"}


def _prs(pr: int | None) -> list[dict[str, Any]]:
    repo = repository()
    if pr:
        return [api("GET", f"/repos/{repo}/pulls/{pr}", token())]
    return [item for item in paged(f"/repos/{repo}/pulls?state=open", token()) if str(item.get("state")) == "open"]


def _runs(head: str) -> list[dict[str, Any]]:
    data = api("GET", f"/repos/{repository()}/commits/{head}/check-runs?per_page=100&filter=latest", token())
    return list((data or {}).get("check_runs", []))


def _main_broken() -> bool:
    repo = repository()
    issues = paged(f"/repos/{repo}/issues?state=open&labels=main-broken", token())
    return bool(issues)


def _label(pr: int, name: str, color: str = "fbca04") -> None:
    repo = repository()
    with contextlib.suppress(RuntimeError):
        api("POST", f"/repos/{repo}/labels", token(), {"name": name, "color": color, "description": name})
    with contextlib.suppress(RuntimeError):
        api("POST", f"/repos/{repo}/issues/{pr}/labels", token(), {"labels": [name]})


def _comment(pr: int, body: str) -> None:
    api("POST", f"/repos/{repository()}/issues/{pr}/comments", token(), {"body": body})


def evaluate(item: dict[str, Any]) -> dict[str, Any]:
    number = int(item["number"])
    head = str(item["head"]["sha"])
    labels = {str(label.get("name")) for label in item.get("labels") or []}
    result: dict[str, Any] = {"pr": number, "head": head, "action": "skip", "reasons": []}
    if item.get("draft"):
        result["reasons"].append("draft")
        return result
    if str(item.get("base", {}).get("ref")) != "main":
        result["reasons"].append("base is not main")
        return result
    if labels & SKIP_LABELS:
        result["reasons"].append("hold/needs-human label")
        return result
    if _main_broken():
        result["reasons"].append("main-broken incident is open")
        return result
    runs = _runs(head)
    ci = find_check(runs, CI_GATE, head, app="github-actions")
    review = find_check(runs, REVIEW_CHECK, head, app="github-actions")
    if ci is None or str(ci.get("conclusion")) != "success":
        result["reasons"].append("CI gate is not successful on the head")
        return result
    if review is None or str(review.get("conclusion")) != "success":
        result["reasons"].append("review-gate is not successful on the head")
        return result
    try:
        output = review.get("output") or {}
        summary = json.loads(str(output.get("summary") or output.get("text") or "{}"))
    except ValueError:
        summary = {}
    if (
        not isinstance(summary, dict)
        or summary.get("schema") != "review-gate-v1"
        or summary.get("head_sha") != head
        or not all(key in summary for key in ("hard", "truth", "needs_human"))
    ):
        result["reasons"].append("review-gate summary is missing, truncated or not bound to the head")
        return result
    if summary.get("hard") or summary.get("truth") or summary.get("needs_human"):
        result["action"] = "needs-human"
        result["reasons"].append("hard-protected/truth document")
        return result
    result["action"] = "merge"
    result["risk"] = summary.get("risk")
    return result


def merge(number: int, head: str) -> bool:
    try:
        response = api(
            "PUT",
            f"/repos/{repository()}/pulls/{number}/merge",
            token(),
            {"merge_method": "rebase", "sha": head},
        )
    except RuntimeError as exc:
        print(f"merge #{number} failed: {exc}", file=sys.stderr)
        return False
    return bool(isinstance(response, dict) and response.get("merged"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr", type=int)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json-out")
    args = parser.parse_args()
    if not args.pr and not args.all:
        args.all = True
    results: list[dict[str, Any]] = []
    for item in _prs(args.pr):
        number = int(item["number"])
        result = evaluate(item)
        head = str(item["head"]["sha"])
        if result["action"] == "needs-human":
            if args.apply:
                _label(number, "needs-human")
                _comment(number, "Guardian: hard-protected or truth-document change; a human must merge.")
        elif result["action"] == "merge":
            result["merged"] = merge(number, head) if args.apply else False
            if result.get("merged"):
                result["action"] = "merged"
        results.append(result)
    text = json.dumps({"schema": "guardian-v1", "results": results}, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
