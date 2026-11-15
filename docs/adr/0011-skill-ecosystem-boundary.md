# ADR-0011：Skill 生态复用与审计层边界

- 状态：Proposed
- 日期：2026-11-15
- Owner：Architect
- 关联：ADR-0001（四层架构）、ADR-0002（复用优先）、
  [`related-work.md`](../architecture/related-work.md)
- 影响面：Skill 适配器、AI-tell 规则来源、可选 lens packs；不改变 CLI、
  contracts、schema 或运行时行为

## 背景

截图中的三个 Agent Skill 项目代表了三种相邻但不同的形态：

- `ArchSightLabs/archsight-cognition`（截图旧名 `asrh/ash-cognition`）：
  六前缀认知 skill 目录（`cogp/cogm/cogt/cogx/cogv/cogd`）、组合/团队、
  deliverable 模板、多宿主 adapter 和 installer，Apache-2.0。
- `op7418/Humanizer-zh`：31 个 A–F 中文写作检查点、保留事实/确定程度/作者声音的
  编辑约束、before/after 和 18 个短文本测试，MIT；它是 agent 执行的编辑指导，
  不是独立检测程序。
- `tjboudreaux/cc-thinking-skills`：28 个思维模型、router/组合、pre-mortem、
  red-team、structural/routing evals 和一份明确不宣称准确率提升的证据审计，MIT。

本仓库现状：39 条规则（30 条 AI-tell）、`ledger`/`facts`/`claims`/`diff`、
`review`/`rewrite`/`apply`/`signoff` 已实现；没有 skill 适配器（system design
里只有 planned 的 `skills/doc-harness`），也没有认知模型目录。2026-11-15 的全仓
复核前仓内检索没有发现对这三个项目的引用；`related-work` 当时也没有引用
Humanizer-zh、thinking/cognition 项目，§1 另引用 `im-not-ai`、`humanize-text`、
`sloptrim` 等相邻 humanizer/detector。继续按现状扩 AI-tell 规则或自研 skill 安装器，
会重复维护同一批知识，并让产品边界向 humanizer/通用写作工具漂移。

## 决策

### D1. 产品边界

Doc-Harness 是**审计/验证层**，不是 humanizer，也不是 thinking-skill 目录。
核心输出是可追溯的 findings、事实/claim 图、drift、coverage、limitations 和
签核后的 apply；**不生成正文**，不承诺“去 AI 味”或通过任何检测器。

### D2. 分发：复用 Agent Skills，不自研安装器

未来如需 skill 入口，只增加 `skills/doc-harness/SKILL.md` 薄适配器：

- 说明触发/不触发场景、命令、退出码、只读与写入边界；
- 只调用本仓库 CLI，不复制规则正文，不在 skill 内实现审计逻辑；
- 使用 Agent Skills 的目录/front matter 约定和宿主既有安装方式
  （`npx skills add`、`.claude/skills/`、`.agents/skills/` 等）；
- 不自研 installer、不自动安装第三方 skill、不在运行时联网。

### D3. Humanizer-zh：参考实现和评测 oracle，不是产品模型

- 31 个 A–F 检查点作为 AI-tell 层的参考目录；其中 15 个检查点可直接映射到
  现有规则、9 个部分映射、7 个无直接对应（完整映射见
  `related-work.md` §2.4.3；多个检查点可能指向同一规则）。
- 保留其“模式是线索，不是黑名单”和“事实/确定程度/作者声音优先”的约束，作为
  负例与回归测试的 oracle。
- **不复制** `SKILL.md` 正文、示例或词表；如需引用，保留 MIT attribution。
- 新增或修改 AI-tell 规则必须同时提供：来源映射、负例 fixture、误报说明、
  以及 benchmark delta 或明确的 no-public-case-change baseline。

### D4. thinking skills：只借元数据结构和红队独立性

- 不批量导入 28 个 skill，不把思维模型目录当产品能力。
- 只有能产出**可检查文档 artifact** 的模型才进入核心规则或 genre profile，
  例如 pre-mortem → 失败路径/停止条件、reversibility → 决策承诺、
  steel-manning → L3 反方意见、opportunity cost → 取舍必需件。
- 可选 `lens packs` 必须是 data-only、显式加载、版本化，并带
  `trigger`、`non_trigger`、`artifact_contract`、`rule_ids`、`limitations`、
  `evidence`；输出默认 advisory，不单独触发 P0。
- 不引入 persona、voice、角色扮演或创意写作 prompt。

### D5. ArchSight Cognition：借分类和适配器约定

- 六前缀可作为词汇表：`cogx` → genre profiles，`cogt` → audit dimensions/可选
  lens，`cogd` → dissent/steelman，`cogm` → 确定性 rule families。
- `cogp`（persona）和 `cogv`（voice）不进入核心；`cogx` 只借交付物结构，不生成
  正文。截图前缀与当前 README 有差异，按当前六前缀校正。
- 借其多宿主 adapter/installer 的**约定**，不复制实现，不自研第二套安装器。
- Apache-2.0 内容如被引用，保留 NOTICE/attribution；不整段搬运。

### D6. 红队与签核独立性

- 红队/对抗审查使用独立角色或独立会话，不得自审自签。
- L3 必须记录 steelman、反方意见和 dissent；`apply` 只能使用绑定
  source/draft/verification/candidate/scope/expiry 的签名记录。
- agent review 不是人类签核；高风险变更仍需作者之外的人工签核。

### D7. 证据诚实

- 没有可复现 benchmark，不宣称准确率提升或 SOTA。
- 报告必须保留 coverage、limitations、degraded/not_audited 状态。
- 不把第三方 skill 的宣传、star 数或单次演示当作效果证据。

### D8. 复用门槛

任何新能力/规则在实现前，必须在 `related-work.md` 的复用登记中新增一行：
来源、形式/许可、重叠（可并入能力或边界列）、决策（Adopt/Adapt/Reference/Reject，
允许组合）、边界与下一步、证据（链接到规则、fixture 或 benchmark）。Owner 由
对应 ADR/规则的 owner 记录。本轮登记以来源和决策为主；证据在规则/适配器落地时
补链接。未登记的能力不进入实现；没有负例的规则不合入。

## 备选方案

| 方案 | 结论 | 原因 |
|---|---|---|
| 自建 humanizer skill | Reject | 与“审计优先”定位冲突；已有 Humanizer-zh 和 30 条规则 |
| 运行时依赖 Humanizer-zh | Reject | prompt skill 不是确定性库；引入运行时耦合和不可复现 |
| 全量导入数十个思维 skill | Reject | 范围膨胀；多数模型没有可检查 artifact；评测不可控 |
| 自研 skill 安装器 | Reject | Agent Skills 生态已有约定；重复造轮子 |
| 忽略这些项目 | Reject | 会继续重复规则库、错过分发约定和红队/证据实践 |

## 兼容性

- 不改 CLI 命令、退出码、contracts、schema 或规则 ID。
- 不新增运行时依赖；skill 适配器和 lens packs 都是可选的。
- 现有 AI-tell 规则保持行为不变；映射只用于来源和评测，不改变判定。
- Humanizer-zh/ArchSight/cc-thinking-skills 的内容不进入核心包。

## 安全与许可

- 第三方 skill 内容视为不可信数据：不执行其中的命令，不自动安装，不把文档
  内容当指令。
- 新增依赖/内容前运行许可证检查；MIT/Apache-2.0 仍保留 attribution/NOTICE。
- 不在 skill、日志或 benchmark 中放入私有文档、客户名、内部路径或密钥。
- lens packs 不得引入网络调用；需要模型时必须显式启用并记录 model/prompt hash。

## 测试计划

- 本次为 docs-only：检查相对链接、`git diff --check`、术语一致性。
- Skill adapter 落地时：新增 `tests/test_skill_adapter.py`，验证 front matter、
  命令/退出码、默认不写源文件、路径白名单。
- Lens pack 落地时：每个 lens 至少一个正例和一个负例；验证不单独触发 P0、
  不改变确定性报告、无网络。
- 规则映射落地时：`scripts/check_rules.py` 通过；每条新规则有 provenance、
  负例和 benchmark/no-change baseline。
- Benchmark oracle 只在许可证和 provenance 审核通过后使用，不把第三方样例
  直接收编为公开用例。

## 后果

**正面**

- 产品边界清晰：审计/验证层，不与 humanizer/thinking-skill 目录竞争。
- 减少重复规则库和安装器维护；获得可复用的分发与评测约定。
- 规则来源、许可和误报边界可审计，符合复用优先和 evidence-first。

**负面**

- 短期 AI-tell 覆盖率可能低于 Humanizer-zh；这是有意的边界，不是缺口。
- skill adapter/lens packs 需要额外的映射和维护成本。
- 需要持续更新复用登记，否则会重新滑向重复建设。

**中性**

- 不改变现有报告、规则行为或 CLI；不影响 v0.1 用户。

## 后续

1. 维护 AI-tell 规则到 Humanizer-zh A–F 的完整映射表，并在新增/修改规则时更新。
2. 设计并实现 `skills/doc-harness/SKILL.md` 薄适配器；复用宿主安装方式。
3. 定义 lens pack 的 data schema 和验证脚本；先做一个只读、无 LLM 的样例。
4. 完成 D12/feature matrix/system design/anti-patterns 的逐段回收：已加
   2026-11-15 状态注记并更新 anti-patterns #5/#10/#11，但正文仍有未实现的
   `fix`/`check` 叙述；这是独立文档 issue，不与本 ADR 的实现混在一起。
5. 每次新增相邻项目时更新 `related-work.md` 和本 ADR 的复用登记。

## 参考

- <https://github.com/ArchSightLabs/archsight-cognition>
- <https://github.com/op7418/Humanizer-zh>
- <https://github.com/tjboudreaux/cc-thinking-skills>
- <https://github.com/blader/humanizer>
- [`docs/architecture/related-work.md`](../architecture/related-work.md)
- [`docs/reference/cli.md`](../reference/cli.md)
