# ADR-002：复用优先的技术栈

- 状态：Accepted for v0.1
- 日期：2026-11-02

## 背景

文档审计引擎需要处理解析、中文 NLP、风格检查、事实核查、引用核验、结构化输出、Agent 编排、MCP、评测和可观测性。这些领域都有成熟开源项目，从零实现既慢又不可信。

原则：**只在差异化能力上自研；通用能力一律复用社区轮子。**

## 决策

采用“复用优先”的分层技术栈：

| 能力 | 复用什么 | 自研什么 |
|---|---|---|
| DOCX/PDF/PPT 解析 | Docling、MarkItDown、Unstructured、python-docx | 块级事实 span、表格单元格保真、批注/修订适配 |
| 中文分词/POS/NER | HanLP、LTP、spaCy、jieba（fallback） | 领域词表、上下文抑制、体裁词表 |
| 风格/语法 lint | Vale、textlint、LanguageTool | 中文技术文档规则、体裁契约、L3 判级 |
| 事实核查 | MiniCheck、FActScore、SelfCheckGPT、RAGAS、ProvenanceGuard | claim-evidence 台账、来源质量、跨节一致性 |
| 引用核验 | GROBID、anystyle、Crossref、OpenAlex、Semantic Scholar | 引用-claim 对齐、来源可信度评分 |
| 结构化输出 | pydantic、instructor、outlines | AuditReport schema、L3 提案 schema |
| Agent 编排 | LangGraph、Pydantic AI、DSPy | 审计状态机、角色契约、人工签核 |
| MCP | 官方 `mcp` Python SDK v2 / FastMCP 4 | 工具契约、异步任务、artifact store |
| 评测 | promptfoo、Inspect AI、DeepEval、RAGAS | 30/300 篇中文 benchmark、人类 rubric、校准 |
| 可观测性 | Langfuse、Arize Phoenix、OpenTelemetry | 审计留痕、规则/模型版本、人工覆盖 |
| 文档 diff/redline | `redlines`、`docxcompose`、`deepdiff` | 事实级 diff、claim 级变更单 |
| 风格向量 | sentence-transformers、BGE-M3、text2vec | 作者声纹、反同质化阈值 |

## 具体选型

### 1. 文档解析

- **默认高保真**：Docling（IBM，MIT）。适合 DOCX/PDF/PPTX、复杂表格、阅读顺序、扫描件；慢但准确。
- **快速/多格式**：MarkItDown（Microsoft，MIT）。适合 Office/HTML/EPUB/图片；快，表格和多栏 PDF 较弱。
- **结构化元素**：Unstructured（Apache-2.0）。适合 RAG 式 typed elements（Title/Table/ListItem）。
- **精细 DOCX**：python-docx + lxml，用于批注、修订、页眉页脚、脚注、合并单元格。
- **PDF 引用**：GROBID，用于参考文献/章节结构抽取。
- **OCR**：PaddleOCR / Surya（按许可证和中文效果选）。
- **Redline**：`redlines` + `docxcompose`，生成可审阅的修订稿。

路由策略：

```text
docx/md/html/txt -> Docling（高保真）或 MarkItDown（快速）；产品范围 D13
pdf 文本层       -> Docling（只读审计）；扫描件 -> Docling + OCR
批量 RAG         -> Unstructured
精细修订/批注    -> python-docx + lxml
```

Docling 本身能解析 PPTX/XLSX；这是工具能力，不是产品承诺。Doc-Harness 的
v0.2/v0.3 输入范围按 D13 排除 PPTX/XLSX。

许可证注意：Marker 是 GPL-3.0，PyMuPDF 是 AGPL-3.0；商业闭源部署需避开或法务确认。

### 2. 中文 NLP

- **HanLP**：分词、POS、NER、依存句法，中文技术文档效果稳。
- **LTP**：哈工大，分词/POS/NER/依存/语义角色。
- **spaCy**：英文/多语，中文模型可用；生态好。
- **jieba**：轻量 fallback，不追求句法。

自研只做：领域词表、术语一致性、上下文抑制、体裁词表。

### 3. 风格/语法 lint

- **Vale**（Go，MIT）：语法/上下文感知，YAML 规则，CI 友好，支持 Markdown/HTML/AsciiDoc。
- **textlint**（JS）：插件生态，适合中文/日文技术写作规则。
- **LanguageTool**：语法检查，多语言；中文支持有限，作为补充。

自研：中文技术文档规则、体裁必需件、L3 判级、路线图/计划审计。

### 4. 事实核查

- **MiniCheck**（EMNLP 2024）：小模型，GPT-4 级 grounding 判断，成本低；适合 claim-evidence 支持度。
- **FActScore**：原子事实 + 知识库验证；适合长文事实密度。
- **SelfCheckGPT**：无外部证据时，用多次采样一致性检测幻觉。
- **RAGAS Faithfulness**：RAG 场景的忠实度评估。
- **ProvenanceGuard**（2026）：MCP 场景的 source-aware factuality，区分“有证据”与“归因给错来源”。
- **FactSearch / ClaimDB**：agentic fact search、结构化数据事实核查；适合后续增强。

自研：claim 分解、fact ledger、来源质量、跨节矛盾、L3 提案。

### 5. 引用核验

- **GROBID**：PDF 参考文献/章节结构抽取。
- **anystyle**：参考文献解析。
- **Crossref / OpenAlex / Semantic Scholar API**：DOI、标题、作者、年份核验。
- 自研：引用-claim 对齐、来源可信度、引用洗白检测。

### 6. 结构化输出

- **pydantic**：数据模型/校验。
- **instructor** / **outlines**：让 LLM 输出严格 JSON。
- 自研：`AuditReport` schema、L3 提案 schema、change log schema。

### 7. Agent 编排

- **LangGraph**：状态机、检查点、人工中断，适合长文档多阶段审计。
- **Pydantic AI**：类型安全、结构化输出，轻量。
- **DSPy**：提示/评分器优化，适合后续调优。
- 自研：审计状态机、角色契约、人工签核、L3 提案。

### 8. MCP

- **官方 `mcp` Python SDK v2**（2026-07-28 规范）：`MCPServer`（原 FastMCP）、结构化输出、异步任务。
- **FastMCP 4.x**：独立框架，开发体验好；适合快速起服务。
- 自研：工具契约、artifact store、租户隔离、审计留痕。

### 9. 评测

- **promptfoo**：提示/模型对比、CI。
- **Inspect AI**（UK AISI）：严谨评测、日志、数据集。
- **DeepEval**：LLM 单测、幻觉/相关性指标。
- **RAGAS**：RAG 忠实度/相关性。
- 自研：中文技术文档 benchmark、rubric、人类盲评、误报/过度改写指标。

### 10. 可观测性

- **Langfuse** / **Arize Phoenix**：LLM trace、成本、评分。
- **OpenTelemetry**：通用 trace/metrics/logs。
- 自研：审计留痕、规则/模型版本、人工覆盖记录。

## 只在差异化能力上自研

1. **中文技术文档体裁契约**：技术方案、架构、白皮书、技术评审、申报书、标准。
2. **L1/L2/L3 判级与治理**：轻改/结构重构/实质重写，L3 提案 + steelman + 人工签核。
3. **事实/claim 台账**：span、ID、来源、否定/情态/条件、跨节一致性。
4. **论证审计**：claim-evidence、路线图可执行性、计划与诊断矛盾、空泛建议。
5. **报告契约**：`AuditReport` schema、L3 提案、change log、可追溯。
6. **Benchmark 与校准**：中文技术文档盲评、误报率、过度改写率。

## 不采用的“轮子”

- **商业 AIGC 检测器**（GPTZero、知网 AIGC、朱雀、Turnitin）：跨域/改写后不稳定，不能作为真值；只做诊断参考。
- **humanizer / undetectable AI 工具**：优化检测规避，不优化质量；与定位冲突。
- **通用“AI 味评分”API**：单一分数不可解释，容易误导。

## 风险与对策

| 风险 | 对策 |
|---|---|
| 依赖许可证（GPL/AGPL） | 选 MIT/Apache 优先；GPL/AGPL 只做可选插件，法务确认 |
| 上游 API 变动（MCP/FastMCP） | 锁版本；适配层隔离；官方 SDK 优先 |
| 解析质量不稳定 | Docling + MarkItDown 双路由；关键文档人工复核 |
| 模型成本/延迟 | MiniCheck 等小模型优先；LLM 只做高风险判断；异步任务 |
| 数据隐私 | 本地/私有化部署；不训练客户数据；PII 脱敏 |
| 依赖过重 | 核心引擎只依赖解析+规则+pydantic；LLM/评测/可观测性可选 |

## 结论

- **解析、NLP、lint、事实核查、引用、MCP、评测、可观测性**：复用社区轮子。
- **中文技术文档体裁、L1/L2/L3、事实台账、论证审计、报告契约、benchmark**：自研。
- 先做“薄引擎 + 厚规则 + 强评测”，不要先造解析器、Agent 框架或 MCP 协议。

## 相关决策

- Skill 生态（Humanizer-zh、cc-thinking-skills、ArchSight Cognition）的复用边界见
  [ADR-0011](0011-skill-ecosystem-boundary.md)。
