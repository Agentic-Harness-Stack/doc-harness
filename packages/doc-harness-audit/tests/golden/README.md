# Golden reports

Each file is a stable projection of an audit report: verdict, dimension
statuses, P0/P1 issues, P2 counts, L3 actions, and human questions. IDs,
timestamps, scores, and absolute paths are intentionally excluded so the
goldens survive contract v0.2 migration.

Regenerate after an intended behavior change:

```bash
UPDATE_GOLDEN=1 uv run pytest packages/doc-harness-audit/tests/test_golden.py
```

Review the diff before committing. A changed golden is a behavior change, not a
formatting update.
