# doc-audit：Doc-Harness 的审计引擎包

面向**中文技术领域技术文档**与**给技术领导汇报的专业文档**的审计与编辑决策引擎。

它不是 humanizer，不是“一键去 AI 味”，也不是“全文代写”。它做三件事：

1. **审计**：事实是否可核、论证是否成立、体裁是否合规、读者能否决策。
2. **判级**：L1 轻改 / L2 结构重构 / L3 实质重写，给出理由和证据。
3. **提案**：改写提案、L3 替换方案、需要作者确认的问题；默认不直接覆盖原文。

目标不是“看起来像人写的”，而是**让技术文档可核、可决策、可交付**。

## 1. 目标用户与场景

| 用户 | 场景 | 关键问题 |
|---|---|---|
| 技术负责人 / 架构师 | 技术方案、架构设计、技术总结 | 方案是否成立、边界是否清楚、风险是否说透 |
| CTO 办公室 / 战略 | 技术汇报、白皮书、项目申报 | 结论是否可信、证据是否够、决策请求是否明确 |
| 质量 / 合规 / 标准 | 标准、规范、评审材料 | 必需件是否齐全、要求是否可验证、风险是否遗漏 |
| 文档团队 / 编辑 | AI 生成稿、专家稿、对外材料 | 哪里空泛、哪里编造、哪里需要重写 |

## 2. 五个审计维度

1. **事实与证据审计**：数字、日期、单位、区间、否定、情态、条件、来源、风险、术语一致性。
2. **论证与决策审计**：claim-evidence 映射、跨节矛盾、建议可执行性、路线图 gate/owner/dependency/stop、L3 判级。
3. **体裁与读者任务审计**：必需件、结构自由度、读者能否找到结论/证据/风险/下一步。
4. **AI 痕迹审计**：词法、句式、结构、认知层、翻译腔、路线图模板；raw/suppressed/effective。
5. **可读性与信息架构审计**：句长/段长节奏、扫读结构、标题路标、表格/清单可读性。

其中第 1、2、3 是专业性的核心；第 4 是辅助诊断；第 5 是交付质量。

## 3. 产品形态

```text
审计引擎（确定性规则 + LLM 审计 + 事实/证据库 + Benchmark）
        ↑
审计智能体（Orchestrator + 角色 + 状态机 + 人工签核 + 变更单）
        ↑
MCP Server（tools / resources / prompts / async jobs / artifact store）
        ↑
Skill / CLI / 插件（Word、飞书、Confluence、CI、其他 Agent）
```

- **Engine**：能力核心，模型无关，可本地/私有化部署。
- **Agent**：长文档分段、多角色审计、L3 提案、人工确认。
- **MCP**：标准接口，不是壁垒；默认只读审计，改写是显式提案。
- **Skill**：可移植的操作手册和角色提示，不是引擎本身。

## 4. v0.1 范围（先做窄、做深）

### 文档类型

1. 技术方案 / 架构设计文档
2. CTO / 技术领导汇报材料
3. 技术白皮书章节

### 审计能力

- 事实保真：数字、单位、日期、区间、否定、情态、来源、风险。
- 论证审计：claim-evidence、跨节矛盾、不可执行路线图、L3 判级。
- 体裁合规：必需件、结构自由度、读者任务。
- AI 痕迹：五层扫描 + 上下文抑制 + 共现簇。
- 报告：结构化 JSON + 人读 Markdown。

### 明确不做

- 不做通用 humanizer；不承诺“过 GPTZero/知网 AIGC/朱雀/Turnitin”。
- 不默认全文重写；L3 必须提案 + 人工签核。
- 不编造事实、数字、来源、案例、经历。
- 不做无审计的“一键美化”。

## 5. 报告契约

所有审计输出使用 `schema/audit_report.schema.json`。核心字段：

- `document`：路径、体裁、读者、用途、版本、hash。
- `verdict`：`pass | warn | fail | needs_human`，附置信度和限制。
- `dimensions`：五个维度的分数、状态、问题数。
- `issues`：每个问题的 `severity`、`layer`、`span`、`evidence`、`why`、`fix`、`needs_human`、`confidence`、`rule_id`。
- `l3_proposals`：删除/替换提案，必须附 steelman、反方意见、待确认项。
- `needs_human`：需要作者/评审确认的问题。
- `artifacts`：报告、变更单、复扫结果等。

## 5.5 复用优先：站在巨人肩膀上

不在通用能力上造轮子。详细选型见 `docs/ADR-002-reuse-stack.md`。

| 能力 | 复用 | 自研 |
|---|---|---|
| DOCX/PDF/PPT 解析 | Docling、MarkItDown、Unstructured、python-docx | 块级事实 span、表格单元格保真、批注/修订适配 |
| 中文 NLP | HanLP、LTP、spaCy、jieba | 领域词表、上下文抑制、体裁词表 |
| 风格/语法 lint | Vale、textlint、LanguageTool | 中文技术文档规则、体裁契约、L3 判级 |
| 事实核查 | MiniCheck、FActScore、SelfCheckGPT、RAGAS、ProvenanceGuard | claim-evidence 台账、来源质量、跨节一致性 |
| 引用核验 | GROBID、anystyle、Crossref、OpenAlex | 引用-claim 对齐、来源可信度 |
| 结构化输出 | pydantic、instructor、outlines | AuditReport schema、L3 提案 schema |
| Agent 编排 | LangGraph、Pydantic AI、DSPy | 审计状态机、角色契约、人工签核 |
| MCP | 官方 `mcp` Python SDK v2 / FastMCP 4 | 工具契约、异步任务、artifact store |
| 评测 | promptfoo、Inspect AI、DeepEval、RAGAS | 中文 benchmark、rubric、人类盲评 |
| 可观测性 | Langfuse、Arize Phoenix、OpenTelemetry | 审计留痕、规则/模型版本 |

**只在差异化能力上自研**：中文技术文档体裁契约、L1/L2/L3 判级、事实台账、论证审计、报告契约、benchmark。

## 6. 判级与治理

| 级别 | 触发 | 动作 |
|---|---|---|
| L1 轻改 | 事实、论证、结构成立；只有表达问题 | 改句、改词、分段 |
| L2 结构重构 | 内容成立，但主线/章节功能/详略/模板结构失效 | 重排章节、替换结构 |
| L3 实质重写 | 建议不可执行、与证据矛盾、空泛套话、数据无来源、整节换主体也成立 | 删除/替换整节，补 gate/owner/criteria/stop |

治理原则：

- **L3 默认提案，不默认删除。** 涉及核心结论、风险、合规、战略取舍，必须人类签核。
- **事实保真 ≠ 论证保真。** 事实不能编；坏论证必须改/删；空建议必须重写。
- **审计与改写分离。** 审计员不改写，改写者不自审。
- **留痕。** 规则版本、模型版本、报告版本、人工覆盖全部可追溯。

## 7. 快速开始

```bash
cd packages/doc-audit

# 审计一份文档，输出 JSON + Markdown
python3 cli.py audit "../../../AI在操作系统领域研发提效的能力分析.md" \
  --genre analysis --audience CTO --purpose decide \
  --json /tmp/dae/report.json --markdown /tmp/dae/report.md

# 跑 10 篇 seed benchmark
python3 benchmark/run.py

# 跑测试
python3 -m unittest discover -s tests -v
```

默认从 `../tech-deai/scripts` 导入规则；可用 `TECH_DEAI_SCRIPTS` 覆盖。

## 8. 目录

```text
doc-audit-engine/
  README.md
  schema/audit_report.schema.json
  benchmark/manifest.json
  docs/
    ADR-001-architecture.md
    SPRINT-0.md
  src/doc_audit/
    models.py          # 报告数据模型
    engine.py          # 编排入口（待实现）
    rules/             # 确定性规则（从 tech-deai 适配）
    judges/            # LLM 审计（待实现）
    report/            # Markdown/JSON 渲染
  tests/
```

## 9. 路线图

| 阶段 | 时间 | 交付 | 验收 |
|---|---|---|---|
| Sprint 0 | 1 周 | 报告 schema、10 篇 seed 基准、CLI 骨架、规则适配层 | 能对 10 篇文档输出结构化报告 |
| Sprint 1 | 2–3 周 | 事实台账、论证审计、体裁合规、L3 提案 | 10 篇 seed 上 P0 事实漏检=0；L3 有 steelman |
| Sprint 2 | 3–4 周 | 30 篇盲评、误报/过度改写报告、MCP MVP | 人类盲评 + 基线对照；MCP 6 工具可用 |
| Sprint 3 | 4–6 周 | 领域包、Word/飞书插件、CI、私有化 | 真实团队试点；SLA/审计留痕 |

## 10. 成功标准

不是“分数下降”，而是：

- 目标读者能更快、更准地做决策；
- 事实可核、来源可追；
- 体裁必需件齐全；
- 坏论证被识别并处理，而不是被润色；
- 过度改写率可控；
- 高质量真人文档的误报率足够低；
- 审计结论可解释、可追溯、可人工覆盖。

## 11. 当前状态

- v0.1 骨架可运行：报告 schema、10 篇 seed、CLI、benchmark runner、3 个 unittest。
- 已跑通：10/10 seed；DAE-001 产出 L3 路线图提案；DAE-004 判 `needs_human`（提纲）；DAE-005 判 `warn`（保留经验、清理浮夸）。
- 规则来源：`tech-deai` 的扫描器、保真校验、论证审计、体裁契约、风格指纹。
- 已知边界：Sprint 0 只做确定性规则；D 层论证、claim-evidence、读者任务、steelman 需要 Sprint 1 的 LLM judge；部分文档会产生大量 P2 噪声。
- 下一步：Sprint 1 接入 Docling/MarkItDown、MiniCheck/ProvenanceGuard、Vale，跑 30 篇盲评。
