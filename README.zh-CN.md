<div align="center">
  <img src="docs/assets/doc-harness.png" alt="Doc-Harness" width="112" />
</div>

# Doc-Harness

[English](README.md) | **简体中文**

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**先审计，再改到能交付。**

**你用 AI 起了个草稿。发给 tech lead 之前，先跑一遍 Doc-Harness。**

**你的技术文档，经得起追问吗？**

Doc-Harness 是一个审计优先的中文技术文档工具。v0.1 提供 `audit`、`ledger`、`diff`、`facts`、`claims`、`review`、`truth`、`rewrite`、`apply`、`signoff`。`truth` 是只读的 grounding/内部一致性报告，不做外部真伪核验。`apply` 默认写验证过的副本，显式 `--in-place` 需要签名、备份和原子替换；DOCX 输出带 Track Changes，HTML apply 为 fail-closed。它在汇报、评审、发布之前，帮你找出那些“看起来很专业、实际上没法用”的地方。

面向技术负责人、架构师、文档团队和评审专家。

`这是什么` · `30 秒示例` · `快速开始` · `项目状态`

装好后试一下：`uv run doc-harness audit examples/quickstart/sample.md --genre proposal`

<div align="center">
  <img src="docs/assets/agentic-harness-stack-hero.jpg" alt="智能体在带锁、受策略约束的封闭空间内工作" width="720" />
</div>

## 你是不是也见过这样的文档？

- 结论很漂亮，但没有数据、口径或来源；
- 计划写得像模像样，但没人知道谁负责、依赖什么、什么算成功、什么时候该停；
- 建议和文档自己的证据打架；
- 决策材料读完，不知道要批什么；
- 整段话很空，没有具体对象、动作或结果。

这些问题的共同点是：**文字很流畅，但信息不可用。**

中文技术写作还有自己的毛病：翻译腔、公文腔、模板话，以及“正确但没用”的句子。通用英文工具很难覆盖。Doc-Harness 就是为这类文档做的。

它不是为了把文字改得“更像人”，而是为了找出阻碍文档**可核、可决策、可交付**的问题。

## 核心场景

普通工程师用 AI 起草技术方案或设计文档：文字流畅、AI 味明显，数字和结论却没有来源。
自己改几个小时，还是不敢直接发给 tech lead。

Doc-Harness 瞄准这一段：目标是经过一个评审周期达到 leadership-ready（五门禁）；
这不是 v0.1 现状。

- 抽取 claim 和事实，做已实现的内部一致性/来源存在性检查；核实不了的标为 `partial`/`not_applicable` + `limitations`；`truth` 骨架在 v0.1 报告 `not_audited`；外部真伪核验是 v0.2；
- 诊断 AI 风格（剂量、共现、体裁抑制），而不是只判断“像不像 AI”；
- 在本地防篡改签核的 `apply` 前验证候选改写的事实/claim 漂移；不静默改写。

**v0.1 不做什么：** 外部事实核验、来源时效、语义矛盾、完整论点审计、自动改写、
检测规避。这些状态在 v0.1 标为 `partial`/`not_applicable`（附 `limitations`）；
`truth` 骨架在 v0.1 报告 `not_audited`；外部真伪核验是 v0.2。

## 它怎么帮你

```text
读文档 → 找问题 → 审计报告
                  ├─ 问题在哪、为什么、该补什么
                  └─ 需要大改时：`rewrite` 验证草案 → `apply` 写副本；`--in-place` 显式且需签名
```

`review` 和 `rewrite` 不写源文件；`apply` 默认产出验证过的副本，显式 `--in-place` 需要签名、备份和原子替换。DOCX 只写带 Track Changes 的副本（`--in-place` 返回 `E_DOCX_IN_PLACE`），HTML apply 为 `E_HTML_APPLY_PENDING`。盲目覆盖式改写仍然不是目标。

## 输出是什么

输出取决于命令：`audit` 给审计报告；`review` 给 audit + facts + claims（加 `--truth` 时附带 truth 载荷）；`facts`/`claims` 给类型化图；`truth` 给只读 grounding 报告；`rewrite` 给验证草案；`apply` 给 `ApplyResult` 和修订副本，原文件默认不动。

- 终端摘要；
- `report.json` / `report.md`：问题、位置、原因、建议、严重级别；
- 用 `rewrite` 时，给验证草案/redline：只说明改哪一节、为什么、保留哪些事实；
- 用 `apply` 时，给完整验证副本 + `ApplyResult`；**原文件默认不变**；
- 用 `diff` 时，给只读的事实漂移报告。

只有你显式加 `--json` / `--markdown` 才会写报告文件。`review`、`rewrite`、
`diff` 都不会覆盖源文档；`apply` 默认写副本，显式 `apply --in-place` 需签名和备份。

## 30 秒看懂

```text
FAIL  examples/quickstart/sample.md
2 个问题 · 1 个改写提案 · 需要人工确认

必须修复  路线图不可执行：缺负责人、依赖、验收标准、停止条件
建议修复  缺少必需内容：风险与应对
```

> 这是示意输出：CLI 实际会打印中文问题标题和 `P0/P1`，改写提案显示为 `L3 proposal`。

报告会给出每个问题的：

1. **位置**：引用原文或章节，能直接定位；
2. **原因**：为什么这是问题，不是“我觉得不好”；
3. **建议**：补什么、删什么、改成什么结构。

涉及大改时，会说明要改哪一节、为什么；可核对的事实清单由 `ledger` 提供（部分事实保真），完整核对在 v0.2。

## 它检查什么

用大白话说，它检查五件事：

| 检查 | 一句话解释 | 现在 |
|---|---|---|
| 事实站不站得住 | 数字有没有基线、口径、来源；日期、单位、否定有没有被改 | **v0.1 部分** |
| 计划能不能执行 | 谁负责、依赖什么、什么算成功、什么情况下停、代价是什么 | **v0.1** |
| 该有的内容有没有 | 技术方案要有风险和取舍；决策材料要有决策请求；白皮书要有问题、架构、能力、验证 | **v0.1 基础版** |
| 论证是不是空的 | 结论有没有依据；建议和证据是否矛盾；是不是“既要也要”但没有优先级 | v0.2 |
| 文字是不是在表演专业 | 空话、套话、机械排比、翻译腔、每段一样长、换个公司名也成立 | **v0.1** |

如果你是因为“AI 味太重”找到这里：AI 味只是表象。真正的问题是文档没有具体事实、没有判断、没有边界。Doc-Harness 先暴露这些问题，再处理语气。

## 一个例子

原文：

> 第一阶段试点，第二阶段推广，第三阶段全覆盖；资源按 70/20/10 分配。

看起来像计划，但经不起四个追问：

- 谁负责？
- 依赖什么？
- 做到什么算成功？
- 什么情况下应该停？

Doc-Harness 会把这段标为“路线图不可执行”，并建议补上负责人、依赖、验收标准、停止条件和回退方案。

**它不会替你编造这些信息。** 缺什么，报告会指出来。

## 它和普通格式检查器（linter）/ 改写工具有什么不同

Vale、textlint 这类工具检查的是用词和格式；Doc-Harness 检查的是**这份文档能不能用**：计划有没有负责人，决策材料有没有决策请求，方案有没有风险和取舍，结论有没有依据。

## 为什么不是“去 AI 味工具”或“盲目覆盖式改写”

| | 普通改写工具 | Doc-Harness |
|---|---|---|
| 目标 | 让文字更像人、更顺 | 让结论有依据、计划能执行、文档能交付 |
| 处理单位 | 句子 | 整篇文档、章节、计划、决策 |
| 默认动作 | 直接就地改写 | `review` 只审计；`rewrite` 给验证草案；`apply` 写副本但不改原文，显式签名 `--in-place` 才写 |
| 事实 | 可能被改、被编 | v0.1 不改原文；`ledger` 抽取，`audit --ledger` 标记候选（部分）；完整核对在 v0.2 |
| 大改 | 直接覆盖 | 默认给完整验证副本；只有显式签名 `apply --in-place` 才写 |
| 成功标准 | “看起来像人写的” | 少漏事实、少误报、少过度改写 |

ChatGPT 可以帮你重写，但它可能编造事实，也不能给你可重复的审计。

我们不做检测器规避，不承诺“过 AI 检测”，不编造数据、引用、案例或经历。

## 谁适合用

- 写技术方案、架构文档、技术白皮书、标准规范、决策材料的人；
- 要评审这些文档的技术负责人、架构师、评审专家；
- 需要审 AI 生成稿的文档团队；
- 想把文档检查接进 CI 的工程团队。

**不适合**：营销文案、创意写作、想“过检测”的人、想不审阅/不签核直接覆盖原文的人。

## 现在能做什么，不能做什么

**v0.1（当前 alpha，确定性、不调用 LLM）**

能做：

- 路线图/计划可执行性检查；
- 区分提纲和成稿；
- 检查文档类型必需内容；
- 发现 AI 式写作痕迹（空话、套话、机械结构、翻译腔）；
- 可读性和扫读负担检查；
- 事实台账（`ledger`）：抽取数字、百分比、日期、单位、否定、模态、条件、来源；
  `audit --ledger` 额外运行确定性候选规则并把 `fact_fidelity` 标为 `partial`；
- Fact v2 图（`facts`）和 claim→fact mention 图（`claims`），只读；两者都还不验证真伪或来源质量；
- 原文 vs 改写稿的受保护事实漂移（`diff`）：数字、日期、单位、否定、模态、条件、来源，以及路线图标记。

还不能做：

- 完整的事实核对（真实性、时效、完整性、来源质量）；`ledger` 抽取、`audit --ledger` 标记候选，均不验证真实性（v0.2）；
- 完整的论点—证据审计（v0.2）；
- MCP / 编辑器集成（v0.2+）。

## 快速开始

v0.1 从源码安装：

```bash
git clone https://github.com/Agentic-Harness-Stack/doc-harness.git
cd doc-harness
uv sync --all-packages
uv run doc-harness --version
```

审计示例：

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
# proposal = 技术方案类文档
```

文档类型用 `--genre` 指定，如 proposal、architecture、report、standard、prd、weekly、minutes、summary、academic、discussion、brainstorm。决策材料目前用 `--genre report` 检查决策请求。

输出 JSON / Markdown 报告，便于接入 CI：

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience "技术负责人" --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

这个示例是故意失败的：退出码说明见 [`docs/reference/cli.md`](docs/reference/cli.md)。

## 它是怎么工作的

```text
文档
  │
  ▼
读取（docx / md / txt / html；v0.1 中 PDF 返回 `E_FORMAT_READ_ONLY`，不支持只读审计）
  │
  ▼
规则检查（计划、文档类型、写作质量、可读性）
  │
  ▼
审计报告（问题 + 位置 + 原因 + 建议）
  │
  └─ 需要大改时：`rewrite` 验证草案 → `apply` 写副本；`--in-place` 显式且需签名
```

- v0.1 不联网、不调用 LLM；`review`/`rewrite`/`diff` 不改源文件，`apply` 默认写副本。
- 报告带引擎/规则版本，便于追溯。
- 报告是结构化 JSON，可接 CI；MCP 和编辑器集成在 v0.2+。

## 项目状态

- **v0.1.0（alpha）**：`audit`、`ledger`、`diff`、`facts`、`claims`、`review`、`truth`、`rewrite`、`apply`、`signoff` 已可用；`truth` 契约/CLI 骨架把所有检查报告为 `not_audited`；完整事实核对和论点审计未做。
- **v0.2.0-beta**（计划）：HTML 报告（JSON 已有）、路线图 + 一个论证规则、10 份文档的公开评测（含人工评分）。
- **v0.2.0**（计划）：完整论点—证据、文档类型包、LLM 论证审计、MCP（Model Context Protocol，供 AI 编辑器接入）、30 份文档的公开评测。
- **v0.3.0**（计划）：300 份文档的公开评测、编辑器集成、领域包、企业私有化部署。

我们不会在公开评测之前宣称“业界最强（state of the art）”。路线图见 [`ROADMAP.md`](ROADMAP.md)。

## 贡献、安全与许可

- 贡献指南：[`CONTRIBUTING.md`](CONTRIBUTING.md)
- 工作约定：[`docs/process/WORKING-AGREEMENTS.md`](docs/process/WORKING-AGREEMENTS.md)
- 评审清单：[`docs/process/REVIEW.md`](docs/process/REVIEW.md)
- 安全问题：[`SECURITY.md`](SECURITY.md)；不要在公开 issue 粘贴涉密文档。
- 代码 Apache-2.0；文档与合成示例 CC-BY-4.0。见 [`LICENSE`](LICENSE)、[`LICENSE-docs`](LICENSE-docs)。
- 数据分层：公开评测用例必须带许可证和来源（provenance）；私有 seed 只放在被 gitignore 的 `benchmark/private/`，不进 CI、不进发布物。见 [`docs/process/DATA-POLICY.md`](docs/process/DATA-POLICY.md)。
- 依赖与 vendored 代码清单见 [`docs/process/LICENSE-INVENTORY.md`](docs/process/LICENSE-INVENTORY.md)。公开 wheel/sdist 必须通过 `python3 scripts/check_licenses.py --dist dist --require-deps`。

## 给贡献者的术语表

- **改写提案（L3）**：`audit` 已输出 L3 提案；“删/换/重排哪一节、为什么、保留哪些事实”由作者或评审确认；`rewrite` 展开为验证草案。
- **`apply`**：作者面向的输出：完整验证副本 + `ApplyResult`；原文件默认不变，`apply --in-place` 是唯一的显式写源文件路径。
- **必须修复（P0）/ 建议修复（P1）/ 提示（P2）**：问题严重度。
- **事实台账**：把文档里的数字、日期、单位、来源、否定、风险列成可核对清单。
- **文档类型必需内容**：不同文档必须回答的问题，例如技术方案要有风险和取舍，决策材料要有决策请求。
- **审计 / 改写分离**：审计只找问题，不直接改原文；只有显式 `apply --in-place` 才写源文件，且 L2/L3 需签核。

## 如果这个项目对你有用

给个 star，或者把你遇到过的“看起来很专业、其实没法用”的文档模式提一个 issue（请脱敏）。真实失败案例比空泛的功能建议更有价值。

## 设计文档

- 卓越策略：[`docs/architecture/excellence-strategy.md`](docs/architecture/excellence-strategy.md)
- 中文摘要：[`docs/architecture/system-design.zh-CN.md`](docs/architecture/system-design.zh-CN.md)
- 完整设计：[`docs/architecture/system-design.md`](docs/architecture/system-design.md)
- 设计决策：[`docs/architecture/system-design-decisions.md`](docs/architecture/system-design-decisions.md)
- 相关工具与差异：[`docs/architecture/related-work.md`](docs/architecture/related-work.md)
