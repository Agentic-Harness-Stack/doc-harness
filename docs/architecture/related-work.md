# Related Work：我们站在谁的肩膀上

本文回答三个问题：

1. 现有项目是什么形态：skill、CLI、MCP，还是 agent？
2. 哪些可以复用，哪些只能借设计，哪些不能碰？
3. Doc-Harness 的差异化和边界在哪里？

> 数据截至 2026-11-02；star 数会变化，仅用于判断赛道热度，不作为质量结论。

## 1. 形态分类

| 项目 | 形态 | 做什么 | 可借鉴 | 许可/风险 |
|---|---|---|---|---|
| `blader/humanizer` | **Skill**（Claude/Codex） | 26 个 AI 写作模式，风格改写，voice matching | 模式目录、before/after、skill 打包、盲测方法 | MIT；**不要借“去 AI 味”定位** |
| `epoko77-ai/im-not-ai` | Skill/工具 | 韩文 humanizer | 韩文规则、分发方式 | 需查许可证 |
| `lynote-ai/humanize-text` | 工具 | 英文 humanizer | 反例：通用改写不解决论证 | 需查许可证 |
| `sloptrim` | **CLI / 检测器** | 71 个 AI 写作模式、200 测试、ROC-AUC、DOCX/PPTX/XLSX | 测试结构、benchmark 方法、本地优先 | 需查许可证 |
| `textlint-rule-preset-ai-writing` | **textlint 规则包 + MCP** | 日文 AI 写作结构规则 | 规则包模型、`allows` 选项、MCP 集成 | MIT |
| `Vale` | **CLI linter** | 语法/风格 lint、YAML 规则、CI | 规则模型、JSON 输出、CI-first | MIT |
| `llm-output-audit` | **CLI + MCP + skill adapters** | claim 抽取、source router、事实核查、报告 | claim taxonomy、source router、audit modes、MCP 工具面 | MIT；已归档，可借设计与代码 |
| `document-review-system` | **多 Agent（LangGraph）+ UI** | 文档审查、事实核查、合规、终审、可视化工作流 | 状态机、SSE 进度、工作流 UI | Apache-2.0；**玩具级完成度，借架构不借质量** |
| `awesome_proofreading_auto` | **多 Agent 审稿工作流** | 中文医学文档，10 技能 + 3 Agent 并行 + 卫健委术语库 | 分块、并行、补位、合并、领域技能包 | **CC BY-NC-SA 4.0，非商业；内容/代码不能直接抄** |
| `dissertation-polisher-zh` | **Skill** | 中文学位论文，44 个 AI 模式 + 8 条规范 + 跨章一致性 | 学术规范、跨章检查、MD 报告 | MIT |
| `official-document-skill` | **Skill** | 中文公文，20+ 文种，去 AI 味 + 质量评分 | 公文文种、格式规则、质量评分 | MIT |
| `PurCL/RepoAudit` | **多 Agent 代码审计** | 仓库级代码审计，ICML 2025 | planner/executor、并行审计、论文级评测 | 需查许可证；只借架构 |
| `mycarta/llm-operational-discipline` | **实践经验文档** | 多 Agent 文档审查（监管提交） | 提取/校验分离、自确认失败、跨文档收敛 | 文档；借原则 |
| `MiniCheck` / `FActScore` / `RAGAS` | **模型/评测原语** | claim-evidence、事实一致性、忠实度 | 作为依赖，不自研模型 | 需逐项核对许可证 |
| `Docling` / `MarkItDown` / `Unstructured` | **解析器** | DOCX/PDF/PPT 解析、表格、OCR | 直接复用 | MIT / Apache-2.0 |
| `Marker` / `PyMuPDF` | 解析器 | PDF 解析 | 可选插件 | **GPL-3.0 / AGPL-3.0，核心不碰** |

## 2. 直接借鉴的三层

### 2.1 代码依赖：直接用

- 解析：Docling、MarkItDown、Unstructured、python-docx
- Lint：Vale、textlint
- 事实核查：MiniCheck、FActScore、SelfCheckGPT、RAGAS
- Agent 编排：LangGraph、Pydantic AI
- MCP：官方 `mcp` SDK、FastMCP
- 评测：Inspect AI、DeepEval；promptfoo 作为 Node CLI 外部工具，不进 Python 依赖
- 可观测性：Langfuse、OpenTelemetry

### 2.2 架构/模式：借思想，重写实现

- **claim taxonomy**（`llm-output-audit`）：DATE / NUMBER / EVENT / ATTR / STATUS / FEATURE / REQUIREMENT / COMPAT / WORKFLOW / EVAL / CAUSAL。  
  Doc-Harness 扩展中文技术文档类型：指标口径、路线图、责任分配、风险、标准条款。
- **source router**：按 claim 类型路由到 GitHub、PyPI、npm、arXiv、Crossref、内部知识库、标准库、测试报告。  
  Doc-Harness 增加：公司年报、内部文档、Confluence、飞书、代码仓库、测试报告。
- **audit modes**：fast / spot / draft / full → quick / standard / deep / fidelity_diff。
- **两 Agent 分离**（`mycarta`）：提取 Agent + 校验 Agent，禁止自确认。  
  Doc-Harness 对应 evidence editor + fidelity auditor。
- **多 Agent 分块/并行/合并**（`awesome_proofreading_auto`）：长文档分块、并行审校、补位、结果合并。  
  只学调度，不抄内容。
- **多 Agent 审计架构**（`RepoAudit`）：planner / executor / parallel workers / evidence-backed findings。  
  借结构，不借代码审计领域逻辑。
- **规则包模型**（`textlint` / `Vale`）：规则、选项、`allows`、severity、JSON 输出、CI。  
  直接复用，不自造规则引擎。

### 2.3 内容/词表：注意许可证

- `blader/humanizer` 的模式目录可借，保留 MIT attribution；不要复制其“去 AI 味”定位。
- `textlint-ai-writing` 的规则是 MIT，可借结构；日文规则需重写为中文。
- `awesome_proofreading_auto` 是 **CC BY-NC-SA 4.0**：不能直接复制到商业/开源产品；只能学架构和流程。
- Wikipedia “Signs of AI writing” 是 CC BY-SA：引用需署名，不能大段复制。
- `Marker` GPL-3.0、`PyMuPDF` AGPL-3.0：核心不 in-process 使用。

## 3. 竞品空白

| 能力 | Humanizer | Linter | LLM output audit | 中文领域审校 | Doc-Harness |
|---|---|---|---|---|---|
| 中文技术文档 | 弱 | 弱 | 弱 | 医学/学术/公文 | **核心** |
| 事实/来源审计 | 无 | 无 | 有（英文通用） | 部分 | **计划中** |
| 论证/路线图审计 | 无 | 无 | 部分 | 无 | **核心** |
| 体裁必需件 | 无 | 无 | 无 | 有（领域） | **核心** |
| L3 治理 | 无 | 无 | 无 | 无 | **核心** |
| MCP | 部分 | 有 | 有 | 无 | **计划中** |
| 中文 benchmark | 无 | 无 | 无 | 领域内 | **计划中** |

结论：**没有项目同时覆盖“中文技术文档 + 事实/论证/体裁 + L3 + MCP + benchmark”。** 这个位置是空的。

## 4. 我们的边界

### 不做

- 不做通用 humanizer；不承诺过 GPTZero/知网 AIGC/朱雀/Turnitin。
- 不默认覆盖原文；`rewrite` 只提案，`fix` 给完整修订副本但不改原文，L3 需人工签核。
- 不编造事实、数字、来源、案例、经历。
- 不复制 CC BY-NC-SA 内容；不把 GPL/AGPL 代码放进核心。

### 做

- 中文技术文档的体裁契约、事实台账、论证审计、L3 治理。
- 复用 Vale/textlint 做风格层，复用 MiniCheck 做事实层，复用 Docling 做解析层。
- 用 MCP/CLI/Skill 三种形态分发，但核心是审计引擎。
- 用公开 benchmark 证明“更少误报、更少过度改写、更高事实保真”。

## 5. 一句话

**站在巨人肩上，但不站在他们的影子里。**  
现有项目要么是 skill，要么是 linter，要么是玩具级 agent；Doc-Harness 的位置是“有类型契约、有 L3 治理、有 benchmark 的中文技术文档审计 Agent Runtime”。
