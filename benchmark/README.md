# Benchmark

- `public/manifest.json`：可随仓库发布的合成 smoke + pilot suite，不包含私有文档。
- `public/cases/`：6 个公开发布的合成 pilot 用例（proposal / architecture /
  report / whitepaper / weekly / minutes）。
- `private/manifest.local.json`：本地私有 seed，**不提交**（见 `.gitignore`）；不进入 CI、日志或发布物。
- 公开用例必须带 `license` 和 `provenance`；`scripts/check_licenses.py` 会在 CI 校验。
- `run.py`：批量审计，输出 JSON 报告到 `benchmark/reports/`（不提交）。
- `diff/`：10 组 source/rewrite 合成对（5 clean / 5 mutated），用于受保护事实漂移回归；见
  [diff/README.md](diff/README.md)。

```bash
# public：1 个 smoke + 6 个 pilot
uv run python benchmark/run.py

# 只跑某个 split，输出 JSONL/CSV
uv run python benchmark/run.py --split public --format jsonl
uv run python benchmark/run.py --split public --format csv

# private seed（需要 DAE_WORKSPACE）
DAE_WORKSPACE=/path/to/workspace uv run python benchmark/run.py --private
```

用例设计、匹配规则、预注册指标和 v0.1 pilot baseline 见
[`docs/benchmarks/case-design.md`](../docs/benchmarks/case-design.md)。
测量模型与最终 gates 见
[`docs/benchmarks/methodology.md`](../docs/benchmarks/methodology.md)。

v0.1 只有 smoke + 6 个短合成 pilot，**不是质量结论**，不宣称
recall/precision、跨体裁泛化或相对 baseline 的优势。公开 30-case suite 与
300-case frozen test 在后续版本建设。
