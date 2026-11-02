> Historical: this is the pre-redesign Sprint 0 record. Package names and paths may differ from the current tree.

# Sprint 0：跑通 10 篇 seed 的最小审计引擎

**目标**：不接 LLM、不做 MCP，先把“文档 → 结构化审计报告”的确定性链路跑通。为后续事实台账、论证审计、MCP 打底。

## 范围

- 3 类文档：技术方案/架构、技术决策材料、白皮书章节。
- 5 个维度：事实保真、论证、体裁、AI 痕迹、可读性/信息架构。
- 10 篇 seed（见 `benchmark/manifest.json`）。
- 输出：`AuditReport` JSON + Markdown 报告。
- 复用：`tech-deai` 的扫描器、保真校验、路线图检测、体裁契约；不重写解析器。

## 任务

| # | 任务 | 产物 | 验收 |
|---|---|---|---|
| 1 | 报告模型 | `src/doc_audit/models.py` | 与 `schema/audit_report.schema.json` 对齐；`pytest` 通过 |
| 2 | 解析适配 | `src/doc_audit/ingest.py` | docx/md/txt 可读；保留标题/列表/表格/段落边界 |
| 3 | 规则适配 | `src/doc_audit/rules/` | 复用 `scan_ai_tells`/`verify_fidelity`/roadmap 检测；输出统一 `Issue` |
| 4 | 引擎编排 | `src/doc_audit/engine.py` | `audit(path, genre)` 返回 `AuditReport` |
| 5 | CLI | `cli.py` | `audit <file> --json/--markdown` 可运行 |
| 6 | Benchmark runner | `benchmark/run.py` | 10 篇全跑通，输出 summary 表 |
| 7 | 回归测试 | `tests/` | DAE-001 有 L3；DAE-004 outline；DAE-005 不误删经验 |
| 8 | 文档 | `README`/`SPRINT-0` | 命令、限制、下一步清楚 |

## 验收标准

1. **10/10 文档可处理**：docx/md 不崩溃，报告通过 schema 校验。
2. **DAE-001**：报告包含 `argument` 维度的 L3 提案（路线图缺 owner/dependency/stop），状态 `needs_human`。
3. **DAE-004**：报告包含 `outline_mode` 或 `genre` 维度的“提纲/成稿度”问题。
4. **DAE-005**：`ai_tells` 命中浮夸词，但不把源码路径/第一人称/具体机制判为问题。
5. **高质量文档不误杀**：至少 1 篇高具体度文档 `verdict` 不为 `fail`。
6. **可解释**：每个 Issue 有 `why`、`fix`、`span`、`rule_id`、`confidence`。
7. **可复现**：`python3 benchmark/run.py` 输出固定 summary；规则版本写入报告。

## 明确不做

- 不接 LLM judge；不做语义 claim-evidence。
- 不做 MCP server。
- 不做 Word/飞书插件。
- 不做全文改写；只输出审计报告和 L3 提案。
- 不引入 Docling/MarkItDown 等重依赖；先用 python-docx，Sprint 1 再接。

## 复用清单

| 能力 | Sprint 0 方案 |
|---|---|
| 文档解析 | `tech-deai/scripts/extract_text.py`（python-docx） |
| AI 痕迹 | `tech-deai/scripts/scan_ai_tells.py` |
| 保真 | `tech-deai/scripts/verify_fidelity.py` |
| 路线图/计划 | `scan_ai_tells.find_roadmap_template` |
| 体裁契约 | `tech-deai/references/14-genre-profiles.md` |
| 报告模型 | 自研 `AuditReport`（pydantic/dataclass） |
| Benchmark | 自研 manifest + runner |

## 风险

- `tech-deai` 脚本是单文件、非包结构；先用适配层导入，Sprint 1 再抽包。
- 规则输出格式不统一；适配层负责映射到 `Issue`。
- 10 篇 seed 的期望是假设，不是金标准；Sprint 1 要做人工复核。
- 没有 LLM，论证审计只能做结构性检查（路线图、必需件、claim 标记），不能做语义判断。

## 下一步

Sprint 0 通过后，进入 Sprint 1：

- 接入 Docling/MarkItDown 做高保真解析。
- 接 MiniCheck/ProvenanceGuard 做 claim-evidence。
- 接 Vale 做风格规则。
- 做 30 篇 benchmark 和人类盲评。
