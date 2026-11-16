# 技术文档卓越战略（Technical Documentation Excellence Strategy）

> Status: Proposed. Owner: Architect. Date: 2026-11-15.
>
> 关联：[issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)（战略）、
> [issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)（风格层）、
> [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)（生态边界）、
> [system-design.md](system-design.md)、[ROADMAP.md](../../ROADMAP.md)。

## 1. 目标

让 Doc-Harness 成为**决策级技术文档**领域最优秀的项目。

“最优秀”不是功能最多、star 最多或“写得更像人”，而是：

- 事实有依据，结论可追溯；
- 计划能执行，决策有反方；
- 体裁必需件完整，读者任务明确；
- AI 风格被诊断，但不误伤合法技术写作；
- 改写不丢事实，写入可签核、可回滚；
- 效果可被公开、可复现的 benchmark 证明。

## 2. 范围：什么算“技术文档”

**核心范围：** 技术方案、架构设计、ADR、标准/规范、事故复盘、安全/合规文档、
发布/回滚计划。

**扩展范围：** API 文档、runbook、release notes、运维手册。它们结构更强、事实密度
更高，适合在核心 genre 稳定后扩展。

**非范围：** 营销文案、创意写作、学术论文、幻灯片、通用聊天改写。它们会稀释
审计标准，并把产品拉回通用写作工具。

## 3. 用户与任务

**主要用户：** staff/principal engineer、架构师、tech lead、文档评审人、
平台/安全/合规团队。

**Job to be done：** 在技术文档被批准或发布之前，证明它：

1. 事实、数字、来源、否定、条件没有被编造或改写；
2. claim 有证据，结论与正文不矛盾；
3. 路线图/决策可执行，有 owner、依赖、验收、停止条件；
4. 体裁必需件和读者任务完整；
5. AI 套话被识别，但合法技术写法不被误伤；
6. 改写不引入事实漂移，写入有签核和审计轨迹。

这是一个低频、高风险、评审密集的场景。价值不在“起草更快”，而在“交付更可信”。

### 3.1 核心场景：从 AI 草稿到 leadership-ready

**人物：** 普通工程师或技术骨干，用 AI 起草技术方案/设计文档，需要在评审前交给 tech lead。

**当前失败：** 草稿有明显的 AI 腔（套话、机械排比、翻译腔），结论和数字缺少依据；
工程师花数小时重写，仍然不敢直接发给 tech lead，因为无法证明关键事实没被编造、
结论有支撑、计划能执行。

**目标结果：** 经过一个评审周期，文档达到 leadership-ready：

- 没有明显的 AI slop，合法技术写法未被误伤；
- 关键 claim、数字、来源可核对，或显式标为假设（不假装已验证）；
- 结论有证据支撑，建议与正文证据不矛盾；
- 风险、备选方案、决策请求显式存在；
- 路线图可执行：owner、依赖、验收、停止/回退条件齐全；
- 体裁必需件完整，读者任务明确；
- 文档内部无矛盾。

**产品承诺：** 诊断（diagnose）、核实可核的部分（verify what is checkable）、
最小修复（minimally repair），并产出可签核的报告；不是生成一份“更像人写、但同样
没有依据”的文档。

**Golden path：**

1. `review` 草稿，得到 audit / fact / claim / drift 发现；truth 判定和 style edit
   plan 是 v0.2 能力，v0.1 有 truth 骨架、抽取、来源存在性和漂移验证；
2. 逐条查看 evidence、span、严重度和建议；
3. 人工或外部 AI 修订（Doc-Harness 不静默改写）；
4. `rewrite` 验证候选稿的受保护事实与 claim 漂移；
5. 签名 `apply` 写入副本，原文件不动；
6. 把报告附到评审记录，作为确定性检查与未核实项的证据；它不是事实证明。

> v0.1 已交付：`audit`/`ledger`/`facts`/`claims`/`diff`/`review`/`rewrite`/`apply`/
> `signoff`。尚未交付：外部真伪核验、语义矛盾、claim-evidence 支持判断、style
> edit plan、lead packet。leadership-ready 是目标状态，不是 v0.1 现状。

#### Leadership-ready 判定

| Gate | 判定问题 | 可检查证据 |
|---|---|---|
| Truth | 关键数字、日期、来源、否定、条件是否可核对？ | 每个受保护事实有 span；未核实项显式标为假设；受保护事实漂移为 0（truth 判定 v0.2；v0.1 有 truth 骨架、抽取、来源存在性和漂移验证） |
| Argument | 结论是否有证据支撑，反方与取舍是否呈现？ | claim 有 evidence link；无 claim-正文矛盾；风险/备选/决策请求存在 |
| Execution | 计划能否被不同的人按同一标准执行？ | owner、依赖、验收标准、停止/回退条件齐全 |
| Style | 是否仍有明显 AI slop，且未误伤合法技术写法？ | AI-tell 发现附带剂量/共现/genre 抑制；误报在预算内 |
| Hygiene | 体裁必需件、术语、交叉引用、内部一致性是否完整？ | genre profile 必需件齐全；无未解释缩写；无内部矛盾 |

**Outcome metrics：**

- time-to-leadership-ready：从拿到 AI 草稿到通过上述五门的时间；
- % of AI drafts passing after one cycle：一个评审周期内通过五门的 AI 草稿比例；
- unsupported claims caught per doc：每篇文档被拦截的无依据 claim/数字数；
- reviewer / tech-lead acceptance：评审一次通过率与返工次数；
- “would you send this to your tech lead?” 问卷：作者发送意愿的前后对比；
- false positives：每篇误报数（目标 ≤0.15/篇）；
- over-editing：不必要改写比例（目标 ≤5%）；
- fact drift：apply 引入的受保护事实变化（目标 0）。

以上指标与第 5 节 scorecard 的 benchmark gate 绑定；未达标前只作为设计目标，不作为对外声明。

## 4. 定位与楔子

**定位：技术文档的信任层。**

> Doc-Harness 做确定性审计、证据化发现、可复现报告和签核 apply；
> 它不静默改写，不承诺通过 AI 检测器。

**楔子：赢评审/批准时刻，而不是起草时刻。**

- Humanizer-zh、cc-thinking-skills、ArchSight 优化起草：风格、思考、结构、生成。
- Doc-Harness 优化交付门禁：事实、claim、论证、体裁、drift、签核。
- 不与它们比风格覆盖或思维模型数量；把它们作为互补层复用。
- 生态边界见 [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)
  与 ADR-0011。

## 5. “最优秀”的 scorecard

在公开 benchmark 达标前，不使用“最强”“SOTA”“业界第一”等表述。

| 维度 | 指标 | 目标门槛 |
|---|---|---|
| 信任 | P0 recall / precision | ≥0.90 / ≥0.85 |
| 信任 | 每个 P0 有确定性 evidence + span | 100% |
| 信任 | 受保护事实被 apply 改变 | 0 |
| 覆盖 | 版本化 genre profile | ≥10 |
| 覆盖 | 事实/claim/论证/体裁/风格/可读性 | 全部落地 |
| 可用 | 首次有用报告 | <5 分钟 |
| 可用 | CI/PR、MCP、Agent Skill、编辑器 | v0.2 至少 CI + Skill + MCP |
| 安全 | 静默改写 | 永不 |
| 安全 | 未签核 L2/L3 apply | 阻断 |
| 证据 | 公开冻结 benchmark | 300 篇 + 人评 + Wilson CI |
| 证据 | 误报 | ≤0.15/篇 |
| 证据 | 过度改写 | ≤5% |
| 风格 | 相对最强基线 span F1 | +≥5 分，CI 不重叠 |
| 风格 | 编辑接受率 / 事实漂移 | ≥80% / 0 |
| 生态 | 重复的风格/思维目录 | 0 |
| 可持续 | 新规则贡献时间 | ≤30 分钟 |

这些是**目标**，不是 v0.1 现状。任何对外“最优秀”声明都必须附 benchmark 链接和
版本、规则集、模型、coverage、limitations。

## 6. 七层能力

### 6.1 Truth：grounding 与内部一致性

这里的“基本真伪判断”是一个可审计的 **grounding & internal consistency** 检查，
不是外部事实核验：检查文档是否给出可定位来源、是否自相矛盾、数字/日期/单位/范围
是否自洽、claim 是否有证据。它不证明来源本身正确、最新或能推出该 claim；没有发现
也不等于文档为真。

确定性检查（v0.2.0-beta：T1–T4/T6/T8；T5/T7 属 v0.2.0）：

| ID | 检查 | 默认严重度 |
|---|---|---|
| T1 | 同一 metric/entity/时间/条件下出现实质不同的数值 | P2；scope 完全相等且两个 span 精确时 P1 |
| T2 | 单位/范围/百分比不合理（`5–3`、覆盖率 120%、单位冲突） | P1；歧义时 P2 |
| T3 | 日期非法或顺序冲突（`2026-02-30`、结束早于开始） | P1/P2 |
| T4 | 决策相关 claim 无可定位来源，或只有模糊归因 | P1/P2；提取不足时 abstain |
| T5 | claim 与文档自身证据矛盾（方向、极性、跨节） | P1，必须有两个精确 span；否则 P2 |
| T6 | 绝对化/普遍化 claim 无支持（所有/从不/100%/唯一） | P2；决策相关且定量时 P1 |
| T7 | 路线图承诺与依赖/状态证据冲突 | P1，必须有两个精确 span；否则 P2 |
| T8 | 候选改写丢失否定/条件/情态/来源/claim-evidence | 否定翻转且两个 span 精确时 P0；其余 P1/P2 |

T5/T7 需要 claim 图与跨节证据，按 PLAN 属 v0.2.0，不列入 beta。

硬规则：

- 事实台账：span、来源、freshness、confidence；claim 图记录 claim→fact mention，
  不假装语义 NLI。
- 来源适配器：仓库、标准、内部知识库、Web（显式启用）；v0.2.0-beta 不做外部检索。
- 未验证的受保护事实不能 pass；`not_audited` 不能变成 `pass`。
- P0 需要确定性证据 + 精确 span；LLM 不能单独产生 P0。
- 报告必须输出 `coverage`、`limitations`、`abstained`，并对“没有发现”明确说明
  不等于“文档为真”。

v0.2.0-beta 用 10 案 truth pilot 验证，不做 precision/recall 声明；v0.2.0 再接
来源适配器、claim-evidence 支持和跨节矛盾，LLM 只做证据绑定、校准、可 abstain 的
补充判断。

### 6.2 Argument

- claim-evidence 支持、路线图可执行性、计划-诊断矛盾、空泛建议、缺失决策请求。
- steelman、counterargument、dissent、rollback。
- LLM judge 必须 evidence-bound、校准、可 abstain；LLM 不能单独产生 P0。

### 6.3 Genre

- 版本化 profile：先覆盖 proposal、architecture、ADR、standard、incident review、
  security/compliance、release/rollback 7 个重点，v0.2.0 扩到 ≥10 个（与 scorecard 一致）。
- 必需件、章节契约、读者任务、决策请求、waiver 策略。
- 引擎不包含 genre 字面量；profile 是数据。

### 6.4 Style

- AI-tell 是 P2 诊断，必须有剂量/共现/genre 抑制和误报预算。
- 技术文档专用分类：合法被动语态、标准名词化、API 字段重复、合规模板要抑制。
- Humanizer-zh 是参考和评测 oracle，不是产品模型；不复制正文，不做检测规避。
- 完整设计见 [issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)。

### 6.5 Apply

- 候选验证：受保护事实 drift、claim drift、证据变化。
- 默认写副本；原地写入必须显式、签核、备份、原子替换。
- 报告 ID、规则/模型版本、coverage、limitations、签核轨迹。
- 不静默改写；未签核 L3 不 apply。

#### 6.5.1 Repair artifact 与 lead packet

设计细节见 [lead-packet.md](lead-packet.md)。

只诊断不修复，工程师仍然要花几小时改稿；这是核心场景缺失的一半。v0.2 需要一个
**建议性、最小化、可验证**的修复产物：

- `FixPlan`：每条 finding 对应最小编辑（原文、建议、理由、需保留的事实/承诺、
  预期可读性 delta），只读输出，不自动 apply。
- `style edit plan`：style 维度的最小编辑计划；规则优先，不引入新 AI-tell。
- `LeadPacket`：给 tech lead 的一页纸，包含 verdict、blockers、未核实 claim/数字、
  待决策问题、改动摘要、受保护事实收据、signoff 信任级别和 limitations。
- 修复后必须重新跑 `rewrite`/`diff`，把漂移和覆盖率写回 packet；没有重新验证的
  修复不能标为 leadership-ready。
- 仍然不静默改写：`apply` 需要显式签核；packet 是评审材料，不是自动批准。

### 6.6 Distribution

- CLI + GitHub Action/SARIF + MCP + 薄 Agent Skills adapter + 编辑器/Word/Feishu。
- 复用 Agent Skills 安装方式；不自研 installer。
- 本地优先；默认不联网；路径白名单和大小限制。

### 6.7 Evaluation

- 30 dev / 300 frozen；public/private 分离；人评 rubric；盲评；κ≥0.6。
- 分 genre、分 category 指标；Wilson CI；误报/过度改写报告。
- 冻结集不用于训练或阈值调优。
- 300 篇冻结集达标前，不宣称 SOTA。

## 7. 架构

保持四层，增加数据/评测平面：

```text
Engine        deterministic contracts, rules, ledger, facts, claims, diff
Runtime       calibrated judges, argument audit, L3 proposals, orchestration
MCP           read-only tools + proposal tools; no write by default
Interfaces    CLI, CI, Skill, editor/Word/Feishu
Data/Eval     benchmark, private hard cases, rubric, calibration, release evidence
```

v0.2.0 前需要设计的组件：

1. Fact source adapter interface：source registry、fetch/cache、provenance、freshness、conflict。
2. Claim graph v2：claim 类型、evidence link、contradiction、跨章节边。
3. Genre profile registry v2：必需件、章节契约、waiver。
4. Calibration harness：judge 模型族分离、κ、abstention。
5. Apply/signoff trust model：source/draft/verification/candidate/scope/expiry。
6. Integration adapters：GitHub Action/SARIF、MCP、Skill、编辑器。

## 8. 路线图与硬门槛

| 阶段 | 范围 | 退出条件 |
|---|---|---|
| v0.1 现在 | 确定性审计、ledger/facts/claims/diff、review/rewrite/apply/signoff、39 规则、326 测试、1 smoke + 6 pilot（smoke 不计入 pilot 分母） | 当前基线 |
| v0.2.0-beta | diff/ledger-lite、roadmap + 一个 argument rule、CLI JSON/HTML、10 案 benchmark（T5/T7、fix plan、lead packet 属 v0.2.0） | 可复现 beta 切片；无 claim 图/LLM/MCP |
| v0.2.0 | claim graph、MiniCheck/ProvenanceGuard、10 genre、LLM argument/L3、MCP、GitHub Action/SARIF、T5/T7、fix plan（只读）、lead packet、30 dev | P0 ≥0.85/≥0.80；零未签核 L2/L3；MCP 安全 |
| v0.3.0 | 300 冻结集、domain packs、编辑器/Word/Feishu、企业、多文档一致性 | P0 ≥0.90/≥0.85；误报 ≤0.15/篇；过度改写 ≤5%；才可谈“最强” |

## 9. 壁垒

- **数据/评测壁垒：** 公开中文技术文档 benchmark + 私有难例 + 人评 rubric。
- **领域壁垒：** genre 契约、规则注册表、误报语料、分 genre 基线。
- **信任壁垒：** evidence/span、签核 apply、审计轨迹、可复现报告。
- **工作流壁垒：** CI/PR、编辑器、MCP、Skill；报告进入评审记录。
- **生态壁垒：** 与风格/思维 skill 互补；它们优化起草，Doc-Harness 验证交付。
- **治理壁垒：** 开放契约、规则贡献路径、许可证/provenance、独立评审。

### 9.1 高星项目增长回路

高星是结果，不是目标。回路是：真实痛点 → 可见证据 → 低摩擦试用 → 可分享报告 → 社区共建。

- **30 秒 demo：** 合成 AI 草稿 + `review` 前后对比报告；离线可复现，不依赖 API key。
- **一行入口：** quickstart、`pip`/`uv` 安装、GitHub Action / pre-commit、MCP、
  薄 Agent Skill；复用既有安装方式，不自研 installer。
- **可信度素材：** 公开 benchmark / leaderboard 和可分享报告；每份报告带版本、
  coverage、limitations，不用“最强”话术。
- **中文优先：** 先做中文技术文档差异化，再补英文；进入 Feishu/Confluence/Word
  等用户真正写文档的地方。
- **社区共建：** genre profile 与规则接受社区贡献，路径 ≤30 分钟（模板 + fixture +
  registry 校验）。
- **诚实边界：** 公开 limitations；永不承诺通过 AI 检测器。
- **不直接追 star：** 优化 time-to-first-useful-report 与报告分享率；star 跟随
  “painful gap + visible proof”。

## 10. 非目标

- 不做通用 humanizer、检测规避、“undetectable AI”。
- 不做思维模型目录、persona/voice、创意写作。
- 不做全量自动改写；不做未签核 apply。
- 不扩 PPTX/XLSX 或营销/学术范围。
- 不自研 skill installer；不运行时依赖 prompt-only skill。
- 不参与功能数/star 数竞争。
- 300 篇冻结集达标前，不宣称“最优秀”。

## 11. 风险

| 风险 | 对策 |
|---|---|
| 滑回 humanizer/thinking 工具 | ADR-0011 + 明确 non-goals |
| 误报侵蚀信任 | evidence/span、误报预算、人工仲裁 |
| LLM 不确定性 | 确定性证据优先、校准、abstain |
| benchmark 过拟合 | 冻结集、私有难例、测试集不训练 |
| 采用摩擦 | Skill/MCP/CI、<5 分钟首报 |
| 隐私 | 本地优先、不上传、私有 benchmark 排除 |
| 文档漂移 | 决策传播、状态注记、docs CI |
| 过早宣称“最强” | scorecard gate + release checklist |

## 12. 设计决策

1. “最优秀”由 scorecard 定义，不由功能数或 star 定义。
2. 先做决策级技术文档，再扩 API/runbook/release notes；不扩营销/创意。
3. 赢评审/批准时刻，不与起草工具正面竞争。
4. benchmark-first：没有公开 300 篇冻结集，不宣称最强。
5. 风格层是一等审计维度，但仍是“诊断 + 安全编辑”，不是 humanizer。
6. 生态互补：复用 Humanizer-zh/thinking skills，不重复造目录。
7. 领域壁垒来自技术文档专用 precision，不是更多通用规则。
8. 多文档一致性是 v0.3 的差异化方向：proposal ↔ ADR ↔ runbook ↔ release notes。

## 13. 验收

- [ ] 本文通过设计评审，状态改为 Accepted。
- [ ] `ROADMAP.md` 和 `docs/process/PLAN.md` 引用本战略和 scorecard。
- [ ] style layer 设计落在 `docs/architecture/style-layer.md`，并有 ADR-0012。
- [ ] benchmark 设计引用 30/300、public/private、人评和冻结集。
- [ ] 所有“最优秀/SOTA”表述都有 benchmark 门槛和链接。
- [ ] 不引入代码/schema 变更；实现按 pillar 拆 issue。

## 14. 参考

- [Issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)
- [Issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)
- [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)
- [System design](system-design.md)
- [Roadmap](../../ROADMAP.md)
- [Execution plan](../process/PLAN.md)
