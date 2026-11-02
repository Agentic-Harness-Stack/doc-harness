# Benchmark

- `public/manifest.json`：可随仓库发布的合成 smoke suite，不包含私有文档。
- `private/manifest.local.json`：本地私有 seed，**不提交**（见 `.gitignore`）。
- `run.py`：批量审计并输出 JSON 报告到 `benchmark/reports/`（不提交）。

```bash
# public smoke
uv run python benchmark/run.py

# private seed（需要 DAE_WORKSPACE）
DAE_WORKSPACE=/path/to/workspace uv run python benchmark/run.py --private
```

v0.1 只有 smoke，不宣称 recall/precision。公开 benchmark 在 v0.2 建设。
