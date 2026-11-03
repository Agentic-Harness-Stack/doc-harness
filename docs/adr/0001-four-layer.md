# ADR-001：文档审计引擎的架构选择

> Partially superseded by [`docs/architecture/system-design.md`](../architecture/system-design.md).
> v0.1 implements the engine and a thin CLI; runtime/MCP/editor integration layers are planned.

- 状态：Accepted for v0.1
- 日期：2026-11-02

## 背景

现有 `tech-deai` 已经证明“去 AI 味”不能只靠词表，需要 D/L4/L3/L2/L1 分层、事实台账、体裁契约和 L3 实质重写。但它仍是一个 Skill + 脚本集合：

- 规则散落在 references 和 scripts；
- 评分是启发式，未经过人类盲评校准；
- Pipeline 不强制 L3/论证审计；
- 没有标准报告契约，无法被 Word/飞书/CI/其他 Agent 稳定调用。

用户目标是做一个面向技术文档和技术决策场景的专业文档审计引擎。需要决定：继续做 Skill，还是做 Agent，还是包一层 MCP。

## 决策

采用**四层架构**，而不是三选一：

```text
1. Audit Engine（确定性规则 + LLM 审计 + 事实/证据库 + Benchmark）
2. Audit Agent（Orchestrator + 角色 + 状态机 + 人工签核 + 变更单）
3. MCP Server（tools / resources / prompts / async jobs / artifact store）
4. Skill / CLI / Plugins（操作手册、CLI、Word/飞书/Confluence/CI）
```

### 1. Engine 是核心

Engine 负责可复现的审计能力：

- **确定性层**：文档解析、数字/单位/日期/区间、否定/情态/条件、来源/风险、术语一致性、体裁必需件、路线图/计划结构。
- **LLM 判断层**：claim-evidence、跨节矛盾、steelman、L3 提案、读者任务、风格/可读性。
- **事实/证据层**：fact ledger、claim graph、source registry、domain packs。
- **报告层**：统一 `AuditReport` schema，所有结论带 span/evidence/confidence。

Engine 必须模型无关：确定性规则不依赖 LLM；LLM 判断可替换模型/供应商；报告记录模型与规则版本。

### 2. Agent 负责编排，不负责“真理”

Agent 负责：

- 长文档分节；
- 多角色审计（事实、论证、体裁、风格、读者）；
- 状态机与产物（fact ledger、audit report、L3 proposal、change log）；
- 人工签核与回退；
- 失败重试与成本控制。

Agent 不能单方面删除作者核心判断；L3 必须是提案，并有 steelman、反方意见、待确认项。

### 3. MCP 是接口，不是壁垒

MCP 暴露：

- `audit_document`、`build_fact_ledger`、`check_fidelity`、`audit_argument`、`check_genre_compliance`、`diagnose_ai_tells`；
- `rewrite_document`（返回完整修订内容 + diff；默认不写，写需 `allow_write=true`，L2/L3 另需签核）；
- resources：rubrics、genre profiles、domain lexicons、benchmark cases；
- prompts：审计报告模板、L3 提案模板。

MCP 默认只读；写操作必须显式调用 `rewrite_document` 并带 `allow_write=true`，L2/L3 另需签核 apply。

### 4. Skill 是操作手册

Skill 保留：

- 快速诊断流程；
- 角色提示；
- 体裁契约；
- 常见失败模式；
- 与 Engine/MCP 的调用约定。

Skill 不再承载全部规则，避免 17 个 references 把上下文撑爆。

## 备选方案与拒绝理由

### 方案 A：继续做纯 Skill

拒绝：无法强制流程、无法标准输出、无法被其他系统调用；规则越多，上下文越不可执行。

### 方案 B：直接做 MCP，把现有 Skill 包成工具

拒绝：会把未经验证的评分、未约束的 L3、未修的 Pipeline 缺陷规模化；MCP 只是接口，不解决审计质量问题。

### 方案 C：做一个通用 humanizer API

拒绝：没有壁垒，质量参差，伦理/合规风险高；与“专业文档审计”定位冲突。

## 关键设计原则

1. **事实保真 ≠ 论证保真**：事实不能编；坏论证必须改/删；空建议必须重写。
2. **审计与改写分离**：审计员不改写；改写者不自审；保真审计可否决。
3. **L3 默认不落地**：涉及核心结论/风险/合规/战略的 `rewrite` 只输出提案/redline；`fix` 可输出完整修订副本但原文件不变；只有显式 `fix --in-place` 才写，且 L3 必须人类签核。
4. **结构化输出**：每个问题带 span、evidence、severity、confidence、needs_human、rule_id。
5. **可复现**：规则版本、模型版本、报告版本、人工覆盖全部留痕。
6. **先窄后深**：v0.1 只做 3 类文档、5 个维度、10 篇 seed；不追求全覆盖。
7. **Benchmark 先行**：没有人类盲评和误报/过度改写数据，不对外宣称“业界最强”。

## 后果

### 正面

- 能力可复用、可集成、可评测；
- 规则与 LLM 解耦，便于替换模型和私有化；
- L3 有治理，降低误删作者判断的风险；
- 报告可被 Word/飞书/CI/其他 Agent 消费。

### 负面/风险

- 工程复杂度高于 Skill；
- 需要维护规则、模型、benchmark 三套版本；
- L3 人工签核会增加流程成本；
- 需要真实文档和专家评分，启动成本高；
- 专业用户对误报极敏感，早期必须克制。

## 后续

- Sprint 0：实现 `AuditReport` 模型、CLI、规则适配层，跑通 10 篇 seed。
- Sprint 1：事实台账、论证审计、体裁合规、L3 提案。
- Sprint 2：30 篇盲评、MCP MVP。
- Sprint 3：领域包与插件。
