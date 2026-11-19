#!/usr/bin/env python3
"""Deterministic weekly maintenance report. Read-only; never deletes branches."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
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
    report = {
        "schema": "maintenance-v1",
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "open_prs": len(rows),
        "stale_prs": stale,
        "needs_human": needs_human,
        "items": rows,
    }
    text = json.dumps(report, indent=2)
    Path("maintenance-report.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    summary = Path(os.environ.get("GITHUB_STEP_SUMMARY", "maintenance-summary.md"))
    lines = [f"# Maintenance report {report['generated_at']}", "", f"Open PRs: {len(rows)}", ""]
    for row in stale:
        lines.append(f"- #{row['number']} {row['title']} ({row['age_days']}d)")
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
