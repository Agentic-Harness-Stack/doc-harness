#!/usr/bin/env python3
"""Deterministic weekly maintenance report. Read-only; never deletes branches."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

API = "https://api.github.com"


def token() -> str:
    value = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not value:
        raise SystemExit("GITHUB_TOKEN is required")
    return value


def get(path: str) -> object:
    request = urllib.request.Request(
        API + path,
        headers={
            "Authorization": f"Bearer {token()}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "doc-harness-maintenance",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"GET {path}: HTTP {exc.code}") from exc


def age_days(created_at: str, now: datetime | None = None) -> int:
    stamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    return max(0, ((now or datetime.now(UTC)) - stamp).days)


def lead_hours(created_at: str, merged_at: str) -> float:
    created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    merged = datetime.fromisoformat(merged_at.replace("Z", "+00:00"))
    return max(0.0, (merged - created).total_seconds() / 3600.0)


def median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def main() -> int:
    repo = os.environ["GITHUB_REPOSITORY"]
    now = datetime.now(UTC)
    pulls = get(f"/repos/{repo}/pulls?state=open&per_page=100")
    assert isinstance(pulls, list)
    rows: list[dict[str, object]] = []
    for pull in pulls:
        labels = [label.get("name") for label in pull.get("labels", [])]
        rows.append(
            {
                "number": pull["number"],
                "title": pull["title"],
                "author": (pull.get("user") or {}).get("login"),
                "age_days": age_days(str(pull["created_at"]), now),
                "draft": bool(pull.get("draft")),
                "labels": labels,
                "url": pull["html_url"],
            }
        )
    rows.sort(key=lambda row: (-int(row["age_days"]), int(row["number"])))
    stale = [row for row in rows if int(row["age_days"]) > 7]
    needs_human = [row for row in rows if "needs-human" in row["labels"] or "hold" in row["labels"]]
    closed = get(f"/repos/{repo}/pulls?state=closed&per_page=100")
    assert isinstance(closed, list)
    cutoff = now - timedelta(days=30)
    merged_rows = [
        pull
        for pull in closed
        if pull.get("merged_at") and datetime.fromisoformat(str(pull["created_at"]).replace("Z", "+00:00")) >= cutoff
    ]
    lead_times = [lead_hours(str(pull["created_at"]), str(pull["merged_at"])) for pull in merged_rows]
    merged_by = Counter(str((pull.get("merged_by") or {}).get("login") or "unknown") for pull in merged_rows)
    gate_runs = get(f"/repos/{repo}/actions/workflows/review-gate.yml/runs?per_page=100")
    assert isinstance(gate_runs, dict)
    gate_counts = Counter(
        str(run.get("conclusion") or run.get("status") or "unknown")
        for run in gate_runs.get("workflow_runs", [])
        if datetime.fromisoformat(str(run["created_at"]).replace("Z", "+00:00")) >= cutoff
    )
    metrics = {
        "merged_last_30d": len(merged_rows),
        "median_lead_hours": median(lead_times),
        "merged_by": dict(merged_by),
        "review_gate_last_30d": dict(gate_counts),
    }
    report = {
        "schema": "maintenance-v1",
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "open_prs": len(rows),
        "stale_prs": stale,
        "needs_human": needs_human,
        "items": rows,
        "metrics": metrics,
    }
    text = json.dumps(report, indent=2)
    Path("maintenance-report.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    summary = Path(os.environ.get("GITHUB_STEP_SUMMARY", "maintenance-summary.md"))
    lines = [
        f"# Maintenance report {report['generated_at']}",
        "",
        f"Open PRs: {len(rows)}",
        f"Merged (30d): {metrics['merged_last_30d']}",
        f"Median lead time (h): {metrics['median_lead_hours']}",
        f"Merged by: {metrics['merged_by']}",
        f"Review gate (30d): {metrics['review_gate_last_30d']}",
        "",
    ]
    for row in stale:
        lines.append(f"- #{row['number']} {row['title']} ({row['age_days']}d)")
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
