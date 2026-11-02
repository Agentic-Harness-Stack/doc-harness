# Doc-Harness

**中文技术文档审计栈**（Chinese Technical Document Audit Stack）。

只聚焦一类文档：**中文技术类文档**与**给技术领导汇报的专业文档**。

- 技术方案 / 架构设计文档
- 技术白皮书 / 章节稿
- CTO / 技术管理层汇报
- 项目申报书 / 技术总结
- 标准、规范、评审材料
- 周报、会议纪要、技术邮件（轻量场景）

它不是 humanizer，不是“一键去 AI 味”，也不做 AI 检测规避。它做三件事：

1. **审计**：事实是否可核、论证是否成立、体裁是否合规、读者能否决策。
2. **判级**：L1 轻改 / L2 结构重构 / L3 实质重写，给出证据和理由。
3. **提案**：改写提案、L3 替换方案、需要作者确认的问题；默认不直接覆盖原文。

目标不是“看起来像人写的”，而是**让技术文档可核、可决策、可交付**。

## 方案 A：伞项目 + 包

```text
doc-harness/
  packages/
    doc-audit/       # 审计引擎：CLI、报告 schema、规则适配（v0.1 已可运行）
    doc-ledger/      # 事实/claim 台账（规划中）
    doc-mcp/         # MCP server（规划中）
    doc-benchmark/   # 30/300 篇中文技术文档 benchmark（规划中）
  docs/
    ADR-001-architecture.md
    ADR-002-reuse-stack.md
    SPRINT-0.md
    SPRINT-0-RESULT.md
```

- **`doc-audit`** 是当前可运行的引擎包。
- **`doc-ledger`** 负责事实、claim、来源、span、跨节一致性。
- **`doc-mcp`** 用官方 MCP SDK / FastMCP 暴露审计工具，不自造协议。
- **`doc-benchmark`** 负责公开/私有评测、人类盲评、误报/过度改写指标。

## 快速开始

```bash
cd packages/doc-audit

python3 cli.py audit "../../../AI在操作系统领域研发提效的能力分析.md" \
  --genre analysis --audience CTO --purpose decide \
  --json /tmp/dae/report.json --markdown /tmp/dae/report.md

python3 benchmark/run.py
python3 -m unittest discover -s tests -v
```

v0.1 复用本地 `tech-deai/scripts` 的确定性规则。默认向上查找 `tech-deai`；也可设置：

```bash
export TECH_DEAI_SCRIPTS=/path/to/tech-deai/scripts
export DAE_WORKSPACE=/path/to/workspace
```

公开开源前，需要把 `tech-deai` 规则以明确许可证 vendor 进本仓库，或拆成独立依赖。

## 当前状态

- v0.1 可运行：报告 schema、10 篇 seed、CLI、benchmark runner、3 个 unittest。
- 已跑通：DAE-001 产出 L3 路线图提案；DAE-004 判 `needs_human`（提纲）；DAE-005 判 `warn`（保留经验、清理浮夸）。
- 只做确定性审计；D 层论证、claim-evidence、读者任务、steelman 需要 Sprint 1 的 LLM judge。
- 解析仍用 `tech-deai` 的 python-docx 提取；Docling/MarkItDown、MiniCheck/ProvenanceGuard、Vale 在 Sprint 1 接入。

## 复用优先

不在通用能力上造轮子。详细选型见 `docs/ADR-002-reuse-stack.md`。

| 能力 | 复用 |
|---|---|
| DOCX/PDF/PPT 解析 | Docling、MarkItDown、Unstructured、python-docx |
| 中文 NLP | HanLP、LTP、spaCy、jieba |
| 风格/语法 lint | Vale、textlint、LanguageTool |
| 事实核查 | MiniCheck、FActScore、SelfCheckGPT、RAGAS、ProvenanceGuard |
| 引用核验 | GROBID、anystyle、Crossref、OpenAlex |
| 结构化输出 | pydantic、instructor、outlines |
| Agent 编排 | LangGraph、Pydantic AI、DSPy |
| MCP | 官方 `mcp` Python SDK v2 / FastMCP 4 |
| 评测 | promptfoo、Inspect AI、DeepEval、RAGAS |
| 可观测性 | Langfuse、Arize Phoenix、OpenTelemetry |

**自研只做差异化层**：中文技术文档体裁契约、L1/L2/L3 判级、事实台账、论证审计、报告契约、benchmark。

## 路线图

| 阶段 | 交付 | 验收 |
|---|---|---|
| Sprint 0（已完成） | 报告 schema、10 篇 seed、CLI、benchmark runner、测试 | 10/10 文档可审计；DAE-001 L3；DAE-004 needs_human |
| Sprint 1 | Docling/MarkItDown、MiniCheck/ProvenanceGuard、Vale、claim-evidence、30 篇盲评 | 事实漏检=0；误报/过度改写有数据 |
| Sprint 2 | MCP server 6 工具、Word/飞书/CI 集成、公开 benchmark | 外部可用；审计留痕 |
| Sprint 3 | 领域包、私有化、SLA、社区运营 | 真实团队试点 |

## 非目标

- 不做通用 humanizer；不承诺过 GPTZero/知网 AIGC/朱雀/Turnitin。
- 不默认全文重写；L3 必须提案 + 人工签核。
- 不编造事实、数字、来源、案例、经历。
- 不做无审计的“一键美化”。

## License

私有开发阶段暂不设开源许可证；公开开源前单独决策并补充 `LICENSE`。
