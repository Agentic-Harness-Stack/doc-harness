# Style Layer：技术文档 AI 风格诊断与安全编辑

> Status: Proposed. Owner: Architect. Date: 2026-11-15.
>
> 关联：[issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)、
> [issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)、
> [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)（生态边界）。

## 1. 目标与边界

把 Doc-Harness 的 **style 审计维度**做到技术文档领域的领先水平；达标前不宣称
best-in-class/SOTA。style 是审计/验证层的一等维度，不是产品定位；Doc-Harness
仍然是技术文档的信任层。

这里的目标不是通用 humanizer，也不是检测规避，而是：

- 在技术文档上更高的 span 级 precision/recall；
- 更少误伤合法技术写法；
- 每条发现都有证据，每个编辑都可验证；
- 改写不丢事实、不丢承诺、不过度编辑；
- 用公开 benchmark 和 leaderboard 证明，而不是靠宣传。

边界与 ADR-0011 一致：Doc-Harness 是审计/验证层；Humanizer-zh 是参考和评测
oracle，不是产品模型。不做 “undetectable AI”，不承诺通过任何 AI 检测器。

### 核心场景与 leadership-ready 验收

一个普通工程师用 AI 起草技术文档，交给 tech lead 评审。tech lead 一眼看出
明显的 AI 味，就不再信任后面的结论——触发不信任的往往不是个别措辞，而是
“这段话没有承担任何判断”。工程师于是花数小时手工改写。Doc-Harness 的目标
是让初稿直接达到 leadership-ready。这里的 leadership-ready 仅指风格上达到可提交
状态，不声明事实、claim 或决策正确。

style 层的职责是移除 AI slop，同时不压平合法的技术风格，也不改动事实与承诺：
诊断优先，编辑可选且最小。它不是 humanization，也不做检测规避。

验收标准：style pass 之后，tech lead 不再停在“这看起来像 AI 写的”，剩下的
问题都是实质性的——数据是否有依据、取舍是否成立、决策是否明确。

验收指标（目标阈值见 §7；达标前只作为目标，不宣称）：

- 相对最强基线 span F1 +≥5 分，置信区间不重叠；
- 误报 ≤0.15/篇；编辑接受率 ≥80%；过度改写 ≤5%；
- 受保护事实/承诺 drift = 0；
- 编辑后不引入新的 AI-tell；
- 盲评读者偏好 ≥60%（问卷项：是否愿意把稿子发给 tech lead）；
- time-to-fix 降低 ≥30%。

## 2. 为什么现有 30 条规则不够

- Humanizer-zh 有 31 个通用散文检查点；其中 15 个可直接映射到我们的 30 条
  AI-tell 规则、9 个部分映射、7 个无直接对应（逐项见 `related-work.md` §2.4.3）。
  继续堆规则只会更像低配版。
- 技术文档有大量“看起来像 AI、其实合法”的写法：方法章节的被动语态、标准里的
  名词化、API 文档的字段重复、合规文档的模板套话、runbook 的步骤列表。
- 通用规则直接套用会造成误报和过度改写；技术文档作者对这两点最敏感。
- 单一“AI 味分数”不可解释、不可审计、容易被 game；prompt 改写不可复现，也无法
  保证事实和承诺不丢。

真正的差异点是**技术文档专用 precision**，不是更多通用模式。

## 3. 技术文档 AI 风格分类

分类必须版本化、genre-aware，并明确哪些是合法技术写法：

| 类别 | 典型信号 | 需要抑制的合法写法 |
|---|---|---|
| Lexical | AI 高频词、宣传性形容词、空泛抽象词 | 领域术语、标准用语 |
| Syntactic | 否定式对比、强凑三段、破折号滥用、“随着……发展”、名词化链、被字句堆叠 | 方法章节的被动语态、标准中的名词化 |
| Structural | 万能开头/结尾、“挑战与机遇”、空泛路线图、过度 signposting、段落长度整齐 | 必需章节、标准模板、runbook 步骤 |
| Rhetorical | 伪深度、普遍化断言、借权威、模糊归因、“值得注意的是” | 法律/合规保留语、引用标准 |
| Meta/chat residue | “作为一个 AI”“本文将”“让我们深入探讨”、草稿残留 | 引用文本、changelog 条目 |
| Technical false positives | API 字段重复、表格驱动文档、合规套话、安全警告 | 按 genre/profile 抑制或降级 |

“AI 味”是文档相对于 genre、读者任务和作者基线的属性，不是通用词表命中。

## 4. 超越路径：六个可度量差异点

1. **技术文档专用 precision**：genre profile + 上下文抑制，减少对合法技术写法的误报。
2. **Span 级证据**：block_id、quote_hash、匹配证据、类别、严重度、置信度、抑制原因。
3. **上下文感知**：剂量、共现、章节角色、genre 基线、作者基线、引用/代码/表格保护。
4. **最小编辑 + 保真验证**：每个编辑绑定 finding；保护数字/日期/单位/否定/承诺；
   验证事实漂移、claim 漂移、过度改写、可读性变化。
5. **公开 benchmark + leaderboard**：300 篇中文技术文档、10 个 genre（见
   `docs/benchmarks/case-design.md`）、人工标注；基线包括 Humanizer-zh、通用 LLM
   改写、纯规则、混合。
6. **工作流集成**：CI style gate、编辑器 quick fix、MCP/Skill；把 time-to-fix 作为
   产品指标，而不只是检测 F1。

不竞争：模式数量、star 数、“过检测器”、全量自动改写。

## 5. 检测流水线

```text
parse blocks/spans
  -> deterministic rule matchers
  -> context features (section role, genre, author baseline, quoted/code/table)
  -> suppression (legitimate technical style, templates, legal boilerplate)
  -> optional calibrated semantic matcher (only where it adds precision)
  -> StyleFinding (span, category, severity, confidence, evidence, suppression reason)
  -> aggregate profile (density per 1k chars, category mix, genre percentile)
```

规则：

- 确定性优先；基线不需要 LLM。
- 可选语义匹配器必须校准、版本化、缓存，并在证据不足时 abstain。
- AI-tell 永远不能单独触发 P0；文档级 style gate 可以是 P1/warn。
- 每条抑制都可见：“引用文本”“genre 允许被动语态”“作者基线使用该结构”。
- 不做单一黑箱“AI 分数”；报告维度和证据。

## 6. 编辑与保真验证

- `style` 只读：输出 findings + 可选最小编辑计划，不写源文件。
- `rewrite` 可消费 style candidate；`apply` 仍然签名、副本优先、显式原地写入。
- 每个编辑携带：finding ID、原 span、建议 span、理由、需保留的事实/claim、
  预期可读性 delta。
- 验证：
  - 受保护数字/日期/单位/否定不变；
  - claim/承诺 drift；
  - 过度改写率；
  - 语义保留；
  - 可读性/扫读性 delta；
  - 不引入新的 AI-tell 信号。
- 不做全量自动改写；不做 detector evasion；不提供 “humanize” 命令。
- 编辑接受率由人工评审衡量，不假设。
- style edit plan 随报告交付；应用后必须重新跑 `rewrite`/`diff`，
  没有重新验证的修复不能标为 leadership-ready。

## 7. Benchmark 与 leaderboard

公开 benchmark：

- 与 `docs/benchmarks/methodology.md` 一致：30 篇 dev + 300 篇冻结测试
  （10 genre × 30，per-genre n≥30），冻结集不用于调参。
- style 维度在上述 10 个 genre 上评估，不另建 genre 或场景切分；重点 genre 由
  `StyleProfile` 配置（如 proposal、architecture、standard），不改变 benchmark 口径。
- 人工标注：类别、严重度、可接受编辑、保留约束。
- 私有 hard cases 只作补充证据，不替换冻结集。
- 基线：Humanizer-zh prompt、通用 LLM 改写、Doc-Harness rules-only、hybrid。
- 指标：span precision/recall/F1、文档级误报率、编辑接受率、过度改写率、
  受保护事实/承诺 drift、盲评读者偏好、time-to-fix、分 genre/分 category。
- 公开方法、rubric、标注一致性（Krippendorff's α≥0.6）和结果；leaderboard 让结论可证伪。

“最强”门槛（目标，不是现状）：

- 相对最强基线 span F1 +≥5 分，置信区间不重叠；
- 误报 ≤0.15/篇；
- 编辑接受率 ≥80%；
- 过度改写 ≤5%；
- 受保护事实/承诺 drift = 0；
- 编辑后不引入新的 AI-tell = 0；
- 盲评读者偏好 ≥60%；
- time-to-fix 降低 ≥30%（style 专项指标；不替代 methodology 的 reader-task 指标）。

300 篇冻结集和公开 leaderboard 达标前，不宣称“业界最强/SOTA”。

## 8. 架构与契约

- `style` 成为 `AuditReport` 的一等审计维度。
- 新增 typed contracts（schema v2 follow-up）：
  - `StyleFinding`：span、pattern_id、category、severity、confidence、evidence、
    suppression_reason。
  - `StyleProfile`：genre、阈值、基线、抑制规则。
  - `StyleEditPlan`：finding_id、original、proposed、preserve、expected_delta。
  - `StyleVerification`：fact_drift、claim_drift、over_editing、readability_delta。
  - `StyleBenchmark`：case、labels、baseline、metrics。
- CLI（规划，需 schema v2 与独立 RFC；当前 CLI 不变）：`doc-harness style <doc>` 只读；`audit --style` 集成 findings；`rewrite` 可消费
  candidate；`apply` 保持签名。
- 配置：per-genre 阈值、waiver、误报预算。
- 集成：CI style gate（warn/fail）、编辑器 quick fix、MCP tool、Skill adapter。
- 引擎不包含 genre 字面量；profile 是数据。

## 9. 路线图

| 阶段 | 范围 | 退出条件 |
|---|---|---|
| S1 | Style report v0.1：现有 30 规则、span、抑制、category mix | 确定性；不新增规则 |
| S2 | Benchmark v0.1：30 篇 dev、人工标注、基线（Humanizer-zh、通用 LLM、rules-only） | 可复现；公开方法 |
| S3 | Style edit plan + verifier；不自动 apply | fact drift 0；过度改写可测 |
| S4 | 校准语义匹配器，覆盖规则无法确定检测的模式 | 相对 rules-only 提升 precision |
| S5 | 300 篇冻结集 + 公开 leaderboard | 达到“最强”门槛 |

## 10. 风险与非目标

| 风险 | 对策 |
|---|---|
| 主观性/标注分歧 | rubric、Krippendorff's α≥0.6、adjudication、分类示例 |
| 合法技术写法被误报 | genre profile、上下文抑制、误报预算 |
| 过度改写 | 最小编辑、接受率、verifier |
| 事实/承诺丢失 | 受保护 span、diff、签名 apply |
| benchmark 过拟合 | 冻结集、私有难例、测试集不调参 |
| 滑向检测规避 | 明确 non-goal；不承诺过检测器 |
| LLM 成本/不确定性 | rules-first；只在能提升 precision 时用模型 |

非目标：

- 不做通用 humanizer、undetectable AI、检测规避。
- 不做全量自动改写。
- 不做单一黑箱 AI 分数。
- 不复制 Humanizer-zh 正文；只做参考/benchmark。
- AI-tell 不单独触发 P0。
- 不扩营销/创意写作。

## 11. 验收

- [ ] 本文通过设计评审，状态改为 Accepted。
- [ ] 新增 Proposed ADR-0012：Style layer 边界（诊断 + 安全编辑，不是 humanization）。
- [ ] 更新 anti-patterns #1/#2：文档级 style gate 可为 P1/warn，AI-tell 不单独 P0；
      不做 humanizer 定位。
- [ ] 更新 ADR 索引和 README/ROADMAP 链接。
- [ ] 引用 #147 卓越战略和 #146 生态边界。
- [ ] 不引入代码/schema 变更；实现按 S1–S5 拆 issue。

## 12. 参考

- [Issue #148](https://github.com/Agentic-Harness-Stack/doc-harness/issues/148)
- [Issue #147](https://github.com/Agentic-Harness-Stack/doc-harness/issues/147)
- [PR #146](https://github.com/Agentic-Harness-Stack/doc-harness/pull/146)
- [Anti-patterns](anti-patterns.md)
- <https://github.com/op7418/Humanizer-zh>
