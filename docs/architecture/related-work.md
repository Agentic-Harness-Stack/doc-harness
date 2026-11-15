# Related Work：我们站在谁的肩膀上

本文回答三个问题：

1. 现有项目是什么形态：skill、CLI、MCP，还是 agent？
2. 哪些可以复用，哪些只能借设计，哪些不能碰？
3. Doc-Harness 的差异化和边界在哪里？

> 数据截至 2026-11-15。2026-11-02 做过一次全景扫描；2026-11-15 对截图中的
> ArchSight Cognition、Humanizer-zh、cc-thinking-skills 做了定向复核。star 数会变化，
> 仅用于判断赛道热度，不作为质量结论。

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

### 2.4 定向复核：截图中的三个 Agent Skill 项目（2026-11-15）

**复核方法。** 全仓检索 `ash-cognition`、`Humanizer-zh`、`cc-thinking-skills`、
`thinking-skills`、`red-team`、`认知增强` 等关键词；读取三个仓库的 README、
`SKILL.md`、LICENSE 和目录结构；对照当前 CLI（`docs/reference/cli.md`）与 39 条
规则注册表（其中 30 条是 AI-tell）。没有复制代码或正文。

#### 2.4.1 先给结论

| 问题 | 结论 | 证据 |
|---|---|---|
| 是否仔细参考过这三个项目？ | **没有** | 复核前三个项目名在本仓库零命中；`related-work` 没有引用 Humanizer-zh、thinking/cognition 项目；§1 另引用 `im-not-ai`、`humanize-text` 等相邻 humanizer |
| 是否重复造轮子？ | **整体没有；AI-tell 规则层和 skill 分发层有局部重复** | 事实/claim/drift/apply 治理三个项目都没有；但 Humanizer-zh 的 31 个检查点中，15 个可直接对应到现有规则、9 个部分对应、7 个无直接对应 |
| 是否充分借鉴？ | **不够** | 没有复用 Agent Skills 的分发约定；没有把 Humanizer-zh 作为规则来源/评测 oracle；没有把 thinking models 映射为可检查的文档产物 |
| 设计结论 | **做审计/验证层，不做 humanizer 或 thinking-skill 目录** | 见 [ADR-0011](../adr/0011-skill-ecosystem-boundary.md) |

#### 2.4.2 三个项目是什么

| 项目 | 形态 | 核心资产 | 与 Doc-Harness 的重叠 | 许可 | 决策 |
|---|---|---|---|---|---|
| [`ArchSightLabs/archsight-cognition`](https://github.com/ArchSightLabs/archsight-cognition)（截图写作 `asrh/ash-cognition`） | Skill catalog + 多宿主 adapter + installer + 验证脚本 | 六前缀分类（`cogp/cogm/cogt/cogx/cogv/cogd`）、去人物中心的方法、组合/团队、deliverable 模板 | 低：认知/生成层；中：skill 包装、组合、适配器 | Apache-2.0 | 借分类、组合、adapter 约定；不引入 persona/voice；不复制内容 |
| [`op7418/Humanizer-zh`](https://github.com/op7418/Humanizer-zh) | Skill（由 agent 执行的编辑指导，不是独立检测程序） | 31 个 A–F 中文检查点、保留事实/确定程度/作者声音的优先级、before/after 与保留边界、18 个短文本测试 | **高：AI-tell 词法/句式/结构** | MIT | 作为规则来源和评测 oracle；不采用 humanizer 定位；不复制 `SKILL.md` 正文/示例 |
| [`tjboudreaux/cc-thinking-skills`](https://github.com/tjboudreaux/cc-thinking-skills) | Skill catalog + router + structural/routing evals | 28 个思维模型、`thinking-model-router`/组合、pre-mortem、red-team、证据审计（明确不宣称准确率提升） | 中：论证/风险/L3 概念；低：实现 | MIT | 选择性映射为可检查的文档 artifact；不批量导入 28 个 skill |

> 截图里的 `asrh/ash-cognition` 在当前 GitHub 上对应
> `ArchSightLabs/archsight-cognition`（概念、六前缀和 README 描述一致）；若两者
> 并非同一仓库，引用时以当前仓库为准并再核对。截图前缀与当前 README 有差异
> （当前为 `cogp/cogm/cogt/cogx/cogv/cogd`），避免引用失效的旧名。Humanizer-zh
> 的截图标注为 21.0k stars，2026-11-15 页面显示约 22.9k；数量只说明生态热度。

#### 2.4.3 重叠到底在哪里

| 层 | Humanizer-zh | cc-thinking-skills | ArchSight Cognition | Doc-Harness |
|---|---|---|---|---|
| AI-tell 词法/句式/结构 | 31 检查点 | 无 | `cogt-write` 部分覆盖 | 30 条规则 |
| 论证/决策/风险 | 无 | 28 个模型，概念层 | `cogt`/`cogd`/`cogx` | 路线图规则 + L3（面窄） |
| 事实/claim/保真 | 保真/情态/声音约束（无台账/图） | 无 | 无 | `ledger`/`facts`/`claims`/`diff`/`rewrite` 验证 |
| Skill 分发/多宿主安装 | 强 | 强 | 强 | **未实现** |
| 认知模型目录/路由 | 无 | 强 | 强 | 不做（边界外） |
| 签核/写入治理 | 文件写入边界（无签核） | 无 | 部分（review 指引，无签核） | `signoff` + `apply` |

表中“无”指没有台账/claim 图或签核工件；Humanizer-zh 的保真/情态/声音约束与文件写入边界仍作为 ADR-0011 的评测 oracle 和负向测试来源。

**AI-tell 规则不是代码抄袭，但确实是知识库重复建设。** `tech-deai` 是项目自有
原型（见 vendored NOTICE），Humanizer-zh 是 MIT 的 prompt skill；从 NOTICE 和
提交历史看，没有证据表明复制了 Humanizer-zh 的正文或代码。问题在于：同一批
中文写作模式被维护了两份，术语、误报边界和评测口径会漂移。下面是完整映射
（按规则标题做工程映射，不是语义等价；部分 = 只覆盖一个侧面；A1…F31 是本仓库
按上游节字母 + 条目序号合成的标签；上游 `SKILL.md` 以 A.–F. 六节分组、条目连续
编号 1–31（A 1–5、B 6–11 … F 26–31））：

| Humanizer-zh 检查点 | Doc-Harness 规则 | 映射强度 |
|---|---|---|
| A1 不是 X，而是 Y | `DH-AI-SYN-001` 否定式对比 | 直接 |
| A2 单句收尾与戏剧性碎片 | `DH-AI-SYN-004` 句尾伪深度 / `DH-AI-STRUCT-001` 正确废话 | 部分 |
| A3 格言与伪深度 | `DH-AI-STRUCT-006` 本质化断言 | 直接 |
| A4 起跑式铺垫 | `DH-AI-META-002` 节前预告式元叙述 | 直接 |
| A5 与假想敌辩论 | `DH-AI-META-003` 自证式元叙述 | 部分 |
| B6 强凑三段式 | `DH-AI-SYN-011` 空泛三段式/四字排比 | 直接 |
| B7 句式开头复读 | 无语篇重复规则 | 无直接 |
| B8 破折号当万能连接 | `DH-AI-SYN-005` 破折号插入 | 直接 |
| B9 限定词堆叠 | 无直接规则；`ledger` 只保证事实情态不被改写 | 无直接 |
| B10 生造复合词与连接号 | `DH-AI-TRANS-001` 翻译腔 | 部分 |
| B11 被动与缺主语 | `DH-AI-SYN-008` 被字句堆叠 | 部分 |
| C12 AI 高频词 | `DH-AI-LEX-002` / `DH-AI-LEX-003` 硬套话、软性抽象词 | 直接 |
| C13 意义拔高 | `DH-AI-STRUCT-002` 过度拔高 | 直接 |
| C14 模糊关联 | `DH-AI-SRC-001` 模糊归因 | 部分 |
| C15 句尾补充式拔高 | `DH-AI-SYN-004` 句尾伪深度 | 直接 |
| C16 宣传语 | `DH-AI-LEX-001` 宣传语/极致化表达 | 直接 |
| C17 借权威 | `DH-AI-SRC-001` 模糊归因 | 直接 |
| C18 回避“是／有” | `DH-AI-TRANS-001` 翻译腔 / `DH-AI-SYN-007` 名词化 | 部分 |
| D19 粗体当装饰 | 无规则；格式层 | 无直接 |
| D20 装饰性标题 | 无规则；格式层 | 无直接 |
| D21 引号与中文标点 | 无规则；格式层 | 无直接 |
| E22 客服腔 | 无直接规则；问候/客套语不在现有规则内 | 无直接 |
| E23 知识边界免责与猜测填充 | 无规则；由 `facts`/`claims` 的证据边界处理 | 无直接 |
| E24 首句复读标题 | `DH-AI-META-002` 节前预告式元叙述 | 部分 |
| E25 谈论上一稿 | `DH-AI-META-003` 自证式元叙述 | 部分 |
| F26 层叠的“的” | `DH-AI-SYN-006` 的字链/紧密偏正嵌套 | 直接 |
| F27 “进行＋动词” | `DH-AI-SYN-007` 名词化 | 直接 |
| F28 被字句堆叠 | `DH-AI-SYN-008` 被字句堆叠 | 直接 |
| F29 四字词排比 | `DH-AI-SYN-011` 空泛三段式/四字排比 | 直接 |
| F30 “随着……发展” | `DH-AI-STRUCT-007` “随着……发展”铺垫 | 直接 |
| F31 套话收尾 | `DH-AI-STRUCT-004` 空泛支撑句 | 部分 |

15/31 直接、9/31 部分、7/31 无直接或属于格式/语篇层；这些检查点共指向
19 条不同规则，剩余 11 条 AI-tell 规则不由 Humanizer-zh 覆盖。A2 与 C15 共用
`DH-AI-SYN-004`：C15 是句尾补充式拔高，直接；A2 还包含戏剧性碎片，故为部分。
Doc-Harness 不应为了“覆盖”把格式层和语篇层扩成规则堆；需要时交给风格层
adapter，并保留 Humanizer-zh 的“模式是线索，不是黑名单”原则。

**分发层是另一个明确的轮子。** 三个项目都提供 Agent Skill 目录、宿主目录、
`npx skills add` 或插件市场安装；Doc-Harness 目前只有 CLI。再自研一套安装器
没有收益，应复用 Agent Skills 格式，把 `SKILL.md` 做成 CLI 的薄适配器。

**认知模型层不应重建。** cc-thinking-skills 和 ArchSight 已经把数十个模型/视角
做成可调用 skill。Doc-Harness 的价值不是“模型更多”，而是把少量模型变成
**可检查的文档产物**：路线图是否有 owner/依赖/验收/停止条件，决策材料是否
给出可逆性判断，L3 是否记录 steelman/反方意见。没有 artifact 的模型不进入
核心规则。

#### 2.4.4 复用登记（Reuse register）

| ID | 能力 | 来源 | 形式/许可 | 决策 | 边界与下一步 |
|---|---|---|---|---|---|
| R-01 | Agent Skills 目录与安装 | 三个项目 + Agent Skills 生态 | `SKILL.md` 目录，MIT/Apache-2.0 | **Adopt** | 未来只加 `skills/doc-harness/SKILL.md` 薄适配器；不自研 installer |
| R-02 | 31 个中文 AI 写作检查点 | Humanizer-zh | Prompt skill，MIT | **Adapt/Reference** | 维护映射表（见 §2.4.3）；不复制正文；新增规则先查重 |
| R-03 | 保留事实/确定程度/作者声音的优先级 | Humanizer-zh | 编辑约束 | **Adopt** | 作为负例和回归测试的 oracle；不作为产品定位 |
| R-04 | before/after + “保留”边界 | Humanizer-zh | 教学样例 | **Reference** | 只借结构；样例需自写或确认许可 |
| R-05 | 模型路由/组合 | cc-thinking-skills | Skill + router，MIT | **Reference** | 未来可选 lens packs；核心不依赖 |
| R-06 | pre-mortem / reversibility / steelman / opportunity cost / theory of constraints | cc-thinking-skills | 思维模型 | **Adapt** | 只映射为可检查 artifact；无 artifact 不建规则 |
| R-07 | 红队独立性 | cc-thinking-skills + 本仓库治理 | 角色/流程 | **Adopt** | 独立会话；不得自审自签；L3 记录 dissent |
| R-08 | 证据审计的诚实姿态 | cc-thinking-skills | 评测报告 | **Adopt** | 没有 benchmark 不宣称准确率提升；报告 limitations |
| R-09 | 前缀分类、组合、adapter | ArchSight Cognition | Skill catalog，Apache-2.0 | **Reference** | 借词汇和适配器约定；不引入 persona/voice |
| R-10 | deliverable 模板 | ArchSight Cognition | `cogx-*` | **Adapt** | 映射为 genre profiles（proposal/decision memo/standard） |
| R-11 | persona/voice/创意生成 | ArchSight Cognition | Prompt skill | **Reject** | 与审计层定位冲突 |
| R-12 | 数十个 skill 批量导入 | 两个 catalog | Prompt skill | **Reject** | 范围膨胀、评测不可控、与现有规则重叠 |
| R-13 | humanizer 定位/检测规避 | Humanizer 家族 | 产品定位 | **Reject** | 违反 anti-pattern #2；不承诺过检测器 |
| R-14 | 运行时依赖 prompt skill | 三个项目 | Prompt-only | **Reject** | 核心保持确定性；不把 LLM 输出当真值 |

#### 2.4.5 选择性映射：思维模型 → 可检查的文档 artifact

| 模型 | 可检查 artifact | Doc-Harness 落点 | 决策 |
|---|---|---|---|
| pre-mortem | 失败路径、预防措施、停止/回滚条件 | 路线图规则 + 风险/回滚必需件 | 已有，补强 |
| reversibility | 可逆/不可逆判断、承诺成本 | 决策备忘录 genre profile | 计划 |
| steel-manning | 最强反方论证、反方证据 | `L3Proposal.steelman/counterargument` | 已有契约，补验证 |
| opportunity cost | 被放弃选项、机会成本 | 方案对比/取舍必需件 | 计划 |
| theory of constraints | 瓶颈、依赖、吞吐约束 | 路线图依赖/瓶颈检查 | 计划 |
| red-team | 攻击路径、可复现发现 | Adversarial Critic 角色 + 独立 review | 计划（L3/签核已有，角色待接） |
| circle of competence | 证据边界、需要人工判断的点 | `needs_human` + `limitations` | 已有原则 |
| scientific method | 假设、判别性证据、结论强度 | claim/evidence 图 | v0.1 图，推理待接 |

不进入核心的模型：TRIZ、OODA、first-principles、JTBD、effectuation 等。它们要么
缺少可检查的文档 artifact，要么属于工程/产品/运行时决策，不是文档审计。

#### 2.4.6 选择性映射：ArchSight 分类 → Doc-Harness 层

| ArchSight | 含义 | Doc-Harness 对应 | 决策 |
|---|---|---|---|
| `cogx-*` | 生成型 deliverable | genre profiles（proposal、decision memo、standard） | 借结构，不生成正文 |
| `cogt-*` | 思维/审查工具 | audit dimensions、可选 lens packs | 借视角，不建 persona |
| `cogd-*` | 结构化分歧 | steelman、counterargument、dissent 记录 | 借治理 |
| `cogm-*` | 去人物中心的方法 | 确定性 rule families | 借组织方式 |
| `cogp-*` | persona/学科视角 | 无 | **Reject** |
| `cogv-*` | 风格化口吻 | 无 | **Reject** |

#### 2.4.7 不该借的

- **humanizer 定位**：不承诺“去 AI 味”、不承诺过 GPTZero/知网 AIGC/朱雀/Turnitin。
- **检测规避**：不做 undetectable AI；AI-tell 只是诊断，不是 P0 依据。
- **persona/voice/创意写作**：不是技术文档审计的核心；会把产品拉回通用写作工具。
- **数十个 skill 全量导入**：范围失控，且大多数模型没有可检查的文档 artifact。
- **运行时依赖 prompt skill**：核心必须保持确定性、可复现、无网络。
- **复制第三方正文/示例**：Humanizer-zh 是 MIT、ArchSight 是 Apache-2.0，仍需
  attribution 和 NOTICE；不能把别人的 `SKILL.md` 直接搬进本仓库。

#### 2.4.8 这次设计完善落到了哪里

- 新增 [ADR-0011](../adr/0011-skill-ecosystem-boundary.md)：Skill 生态复用与审计层边界。
- 规则门槛：新增 AI-tell 规则必须写清 Humanizer-zh/tech-deai 的来源映射、负例、
  误报说明和 benchmark delta（或明确的 no-public-case-change baseline）。
- Skill 适配器：未来只做 `skills/doc-harness/SKILL.md` 薄封装，复用 Agent Skills
  安装方式；不自研安装器。
- Lens packs：未来可选、显式、版本化；只输出 advisory，不单独触发 P0。
- 文档回收：`fix`/`check` 是未实现的计划稿，当前 CLI 以
  `review`/`rewrite`/`apply`/`signoff` 为准；D12、feature matrix、system design
  的同步是独立文档 issue，不与本次生态复核混在一起。

## 3. 竞品空白

| 能力 | Humanizer | Linter | LLM output audit | 中文领域审校 | Doc-Harness |
|---|---|---|---|---|---|
| 中文技术文档 | 弱 | 弱 | 弱 | 医学/学术/公文 | **核心** |
| 事实/来源审计 | 无 | 无 | 有（英文通用） | 部分 | **v0.1 台账/图；真值核验 v0.2** |
| 论证/路线图审计 | 无 | 无 | 部分 | 无 | **核心** |
| 体裁必需件 | 无 | 无 | 无 | 有（领域） | **核心** |
| L3 治理 | 无 | 无 | 无 | 无 | **核心** |
| MCP | 部分 | 有 | 有 | 无 | **计划中** |
| 中文 benchmark | 无 | 无 | 无 | 领域内 | **计划中** |

结论：**没有项目同时覆盖“中文技术文档 + 事实/论证/体裁 + L3 + MCP + benchmark”。** 这个位置是空的。

## 4. 我们的边界

### 不做

- 不做通用 humanizer；不承诺过 GPTZero/知网 AIGC/朱雀/Turnitin。
- 不默认覆盖原文；`review` 只读，`rewrite` 只验证外部候选并给出 plan/draft/drift，
  `apply` 默认写副本，只有显式签核的 `apply --in-place` 才写源文件，L3 需人工签核。
- 不编造事实、数字、来源、案例、经历。
- 不复制 CC BY-NC-SA 内容；不把 GPL/AGPL 代码放进核心。

### 做

- 中文技术文档的体裁契约、事实台账、论证审计、L3 治理。
- 复用 Vale/textlint 做风格层，复用 MiniCheck 做事实层，复用 Docling 做解析层。
- 用 MCP/CLI/Skill 三种形态分发，但核心是审计引擎。
- 用公开 benchmark 证明“更少误报、更少过度改写、更高事实保真”。

## 5. 一句话

**站在巨人肩上，但不站在他们的影子里。**  
现有项目要么是 skill，要么是 linter，要么是生成层或玩具级 agent；Doc-Harness 的位置是“有类型契约、事实/claim 图、drift 与签核 apply 的中文技术文档审计/验证层”。
