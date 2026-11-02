> Historical: this is the pre-redesign Sprint 0 record. Package names and paths may differ from the current tree.

# Sprint 0 结果：确定性审计链路跑通

日期：2026-11-02

## 交付

- `schema/audit_report.schema.json`：统一审计报告契约。
- `src/doc_audit/models.py`：报告数据模型 + schema 校验。
- `src/doc_audit/engine.py`：单文档审计编排，复用 `tech-deai` 扫描器/路线图检测。
- `src/doc_audit/render.py`：Markdown 报告渲染。
- `cli.py`：`audit <file> --json/--markdown`。
- `benchmark/run.py`：10 篇 seed 批量审计。
- `tests/test_engine.py`：3 个 unittest 通过。

## 10 篇 seed 结果

| doc_id | genre | verdict | issues | L3 | 说明 |
|---|---|---|---|---:|---:|---|
| DAE-001 | analysis | fail | 2 | 1 | 检出不可执行路线图，产出 L3 提案 |
| DAE-002 | whitepaper | pass | 29 | 0 | 2.4 协作版；D 层问题待 Sprint 1 LLM |
| DAE-003 | whitepaper | warn | 48 | 0 | 2.4 修订稿；AI-tell 命中多，符合“修订不等于更干净” |
| DAE-004 | whitepaper | needs_human | 37 | 0 | 提纲/工作稿；正确判“不是成稿” |
| DAE-005 | discussion | warn | 61 | 0 | 保留源码路径/第一人称；浮夸词命中 |
| DAE-006 | brainstorm | warn | 18 | 0 | 探索型文档；不按正式白皮书要求 |
| DAE-007 | architecture | warn | 60 | 0 | 大量 P2 诊断项，需抽样清理 |
| DAE-008 | report | pass | 27 | 0 | 待 LLM 检查决策请求/读者任务 |
| DAE-009 | analysis | warn | 46 | 0 | 竞争分析；待检查对比公平性/来源 |
| DAE-010 | report | warn | 59 | 0 | 演讲体；待检查断言强度/证据 |

verdict counts：`fail=1, warn=6, pass=2, needs_human=1`。

## 测试

```text
python3 -m unittest discover -s tests -v
Ran 3 tests ... OK
```

覆盖：

1. DAE-001 必须产出 L3 路线图提案，verdict=fail。
2. DAE-004 必须判 needs_human，包含 outline_mode。
3. manifest 中 10 篇路径必须存在。

## 已证明

- 报告 schema 能承载维度、问题、L3 提案、人工确认、限制。
- `tech-deai` 规则可以被新引擎复用，不需要重写扫描器。
- 路线图问题能被识别并进入 L3 流程。
- 提纲/成稿度能被区分，不会按成稿去味。
- 高质量分析文档不会因为 1 处否定对比被判 fail；路线图才是 P0。

## 已知缺口

1. **D 层论证**：2.4 协作版的“缺主线/类比替代论证”没有确定性规则，需 Sprint 1 LLM/架构师 judge。
2. **claim-evidence**：没有语义核对；只有规则命中。
3. **P2 噪声**：部分文档 60+ P2 诊断项；需要分组/排序/抑制。
4. **解析**：仍用 `tech-deai` 的 python-docx 提取；文本框、批注、修订、表格语义未覆盖。
5. **无 MCP**：Sprint 0 只做本地 CLI。
6. **无人类盲评**：10 篇 seed 是开发集，不是验证集。

## 下一步（Sprint 1）

1. 接入 Docling/MarkItDown 做高保真解析。
2. 接入 MiniCheck/ProvenanceGuard 做 claim-evidence。
3. 接入 Vale 做风格规则。
4. 做 30 篇 benchmark + 人类盲评。
5. 把 L3 提案 schema 落到 change log。
