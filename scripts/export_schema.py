#!/usr/bin/env python3
"""Generate JSON Schema from the Pydantic contracts."""

from __future__ import annotations

import json
from pathlib import Path

from doc_harness.contracts import AuditReport

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    schema = AuditReport.model_json_schema()
    schema["$id"] = "https://doc-harness.dev/schema/v2/audit-report.schema.json"
    out = ROOT / "schema" / "v2" / "audit-report.schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(schema, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
