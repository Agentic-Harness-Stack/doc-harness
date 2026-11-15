# ADR-0012：Style Layer 边界——技术文档诊断与安全编辑，不是 humanization

- 状态：Proposed
- 日期：2026-11-15
- Owner：Architect
- 关联：[`style-layer.md`](../architecture/style-layer.md)、
  [issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)、
  [issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)、
  [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)、
  [ADR-0011](0011-skill-ecosystem-boundary.md)、[ADR-0002](0002-reuse-first.md)
- 影响面：style 维度、AI-tell 规则来源、可选语义匹配器、编辑/验证契约；
  不改变现有 CLI、schema 或运行时行为

## 背景

Doc-Harness 已有 30 条 AI-tell 规则，Humanizer-zh 有 31 个通用散文检查点；两者的
问题空间高度重叠。继续增加通用规则会产生三个问题：

1. 技术文档有大量合法写法（方法章节被动语态、标准名词化、API 字段重复、
   合规模板），通用规则会误报。
2. 单一“AI 味分数”不可解释、不可审计，也无法支撑 CI 或签核。
3. prompt-only humanizer 不可复现，不能保证事实/承诺不丢，无法进入评审流程。

但“去 AI 味”又是技术文档用户明确、强烈的痛点。项目需要在不滑向通用 humanizer
或检测规避的前提下，把 style 做成一等审计维度。核心场景是：工程师用 AI 起草，
tech lead 因明显的 AI 味而怀疑结论；style 层要让初稿在风格上达到
leadership-ready，同时不触碰事实与承诺。

## 决策

### D1. Style 是一等审计维度，不是产品定位

Doc-Harness 的定位仍是技术文档的信任层；style 是其中一个审计维度。
对外不使用“humanizer”“去 AI 味工具”“过检测器”等定位。

### D2. 技术文档专用分类与抑制

- taxonomy 版本化，按 genre 区分。
- 明确合法技术写法：被动语态、名词化、模板章节、API 字段、合规套话、安全警告。
- 每条抑制必须可见，并记录原因。
- 通用词表不能直接决定严重度。

### D3. Span 级证据，不做黑箱总分

每个 `StyleFinding` 包含 span、pattern_id、category、severity、confidence、
evidence、suppression_reason。聚合指标可以报 density/percentile，但不能替代
证据，也不能单独构成 P0。

### D4. AI-tell 不单独触发 P0

- 单条 AI-tell 最高 P2。
- 文档级 style gate 可在剂量/共现/genre 超阈值时为 P1/warn。
- 任何 P0 仍需确定性事实/论证证据。
- 这与 anti-patterns #1 的 AI-tell 分级一致；P1/warn 门槛需在 anti-patterns #1/#2 更新后生效。

### D5. 只读诊断 + 可选最小编辑

- `style` 只读：findings + 可选最小编辑计划，不写源文件。
- `rewrite` 可消费 style candidate；`apply` 保持签名、副本优先、显式原地写入。
- 每个编辑绑定 finding；保护数字/日期/单位/否定/承诺；验证事实/claim drift、
  过度改写、可读性 delta。
- 不做全量自动改写；不提供 “humanize” 命令。

### D6. Humanizer-zh 是参考与 oracle，不是依赖

- 31 个 A–F 检查点用于映射和评测，不复制正文/示例。
- 不运行时依赖 Humanizer-zh；不在 skill 内实现审计逻辑。
- 新增/修改 AI-tell 规则必须有来源映射、负例、误报说明、benchmark delta 或
  no-public-case-change baseline。

### D7. Benchmark-first

- 与 `docs/benchmarks/methodology.md` 一致：30 篇 dev + 300 篇冻结（10 genre × 30，
  per-genre n≥30），人评 span/编辑/保留约束；style 重点 genre 由 `StyleProfile`
  配置，不另建 genre 或场景切分。
- 基线包括 Humanizer-zh、通用 LLM 改写、rules-only、hybrid。
- 指标：span F1、误报/篇、编辑接受率、过度改写、事实/承诺 drift、盲评偏好、
  time-to-fix。
- 冻结集不用于调参；公开方法、rubric、Krippendorff's α 和结果。
- 300 篇冻结集和公开 leaderboard 达标前，不宣称“最强/SOTA”。

### D8. 语义匹配器必须克制

- 规则优先；只有能提升 precision 时才引入模型。
- 模型必须校准、版本化、缓存，并在证据不足时 abstain。
- 模型输出不能单独构成 P0；必须绑定证据/span。

## 备选方案

| 方案 | 结论 | 原因 |
|---|---|---|
| 继续增加通用 AI-tell 规则 | Reject | 边际收益低，误报上升，无法解决技术文档特殊性 |
| 自建通用 humanizer | Reject | 与审计层定位冲突，且已有 Humanizer-zh |
| 运行时依赖 Humanizer-zh | Reject | prompt skill 不可复现，无法保证事实/承诺 |
| 单一 AI 分数 + 全量改写 | Reject | 不可解释、不可审计、过度改写、易被 game |
| 做 detector evasion | Reject | 违反 anti-patterns，且不可持续 |
| Style 作为一等审计维度 + 安全编辑 | Adopt | 可度量、可解释、可集成，且有明确差异化 |

## 兼容性

- 本 ADR 不改变现有 CLI、schema、规则 ID 或运行时行为。
- 后续新增 `style` 维度/命令需要 schema v2 变更和独立 RFC。
- 现有 30 条 AI-tell 规则保持行为不变；分类/抑制/映射先作为设计和评测工作。
- 不新增运行时依赖；语义匹配器是可选组件。

## 安全与许可

- 文档内容是不可信输入：不执行文档内命令，不自动安装 skill，不联网除非显式启用。
- benchmark 使用公开/授权/合成文本；私有文档不进入公开集。
- 不复制 Humanizer-zh 正文/示例；MIT attribution 保留。
- 模型调用记录 model/prompt hash；日志不含私有文档、客户名、内部路径或密钥。

## 测试计划

- 设计阶段：相对链接、表格、`git diff --check`、术语一致性。
- S1：现有 30 规则 + span + 抑制的 fixtures；不新增规则。
- S2：30 篇 dev benchmark + 基线；公开方法；Krippendorff's α≥0.6。
- S3：style edit plan + verifier；每个编辑有正例/负例；fact drift 0；过度改写可测。
- S4：语义匹配器对照 rules-only；只在 precision 提升时启用；abstain 测试。
- S5：300 篇冻结集 + leaderboard；统计显著性和分 genre 报告。
- 任何规则 PR：fixture + expected span/severity + FP negative + benchmark delta。

## 后果

**正面**

- 把“去 AI 味”做成可度量、可审计的能力，而不是营销口号。
- 技术文档专用 precision 形成差异化，避免与 Humanizer-zh 同质化。
- 最小编辑 + 保真验证降低事实/承诺丢失风险。
- 公开 benchmark/leaderboard 让“最强”可证伪。

**负面**

- 短期覆盖可能低于通用 humanizer；这是有意的 precision 取舍。
- 需要标注、人评和基线维护成本。
- 语义匹配器增加复杂度和成本；必须克制使用。

**中性**

- 不改变现有 CLI/报告；style 维度后续按 RFC 落地。

## 后续

1. 将 `style-layer.md` 和本 ADR 纳入设计评审；状态改为 Accepted 后再实现。
2. 设计 schema v2 的 `StyleFinding`/`StyleProfile`/`StyleEditPlan`/`StyleVerification`。
3. 建立 30 篇 dev benchmark 和 Humanizer-zh/LLM/rules-only 基线。
4. 实现只读 `style` 报告；不新增规则，先证明 precision/误报。
5. 实现最小编辑 + verifier；`apply` 保持签名和副本优先。
6. 300 篇冻结集和公开 leaderboard 达标后，才使用“最强”表述。

## 参考

- [`style-layer.md`](../architecture/style-layer.md)
- [Issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)
- [Issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)
- [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)
- <https://github.com/op7418/Humanizer-zh>
