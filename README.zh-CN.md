# Doc-Harness

[English](README.md) | **简体中文**

[![CI](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/Agentic-Harness-Stack/doc-harness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)

**先审计，后改写。**

面向**中文技术文档**的审计优先工具链：技术方案、架构设计、技术白皮书、技术评审、标准规范、技术决策与交付材料。

面向架构师、技术负责人、文档团队、评审专家、标准与合规团队；不面向检测规避、一键改写或营销文案。

AI 让文档更流畅，但不让文档更可信。Doc-Harness 审计真正重要的东西：

- 事实是否可追溯？
- claim 是否有证据？
- 计划是否可执行（负责人、依赖、gate、停止条件）？
- 文档是否符合体裁契约？
- 文字是具体，还是只是流畅？

默认**不改写原文**。它输出类型化审计报告；需要动大手术时，输出 **L3 提案**，由作者或评审签核。

```text
FAIL  examples/quickstart/sample.md
2 issues · 1 L3 proposal · signoff required

P0  argument   不可执行的计划/路线图   缺负责人/依赖/停止条件
P1  genre      体裁必需件可能缺失：风险/应对
```

## 为什么做这个

大多数“AI 写作”工具优化风格：换词、去 AI 味、追检测器分数。这不是最难的问题。

最难的是：一份技术文档可以很流畅、格式很漂亮，但仍然不可用：

- 数字没有基线、口径和来源；
- 路线图没有负责人、依赖、gate、停止条件；
- 建议与文档自己的证据矛盾；
- “决策材料”没有决策请求；
- 一整节换掉公司名仍然成立。

Doc-Harness 针对的是这一层。

## 审计维度

| 维度 | v0.1 | 计划中 |
|---|---|---|
| 事实与证据 | **未实现**；`fact_fidelity` 为 `not_applicable` | claim 台账、来源路由、MiniCheck/ProvenanceGuard（v0.2） |
| 论证与决策 | 路线图可执行性、提纲/计划味 | claim-evidence 图、跨节矛盾、steelman |
| 体裁与读者任务 | 必需件、提纲识别 | 可配置体裁包、读者任务测试 |
| AI 时代写作质量 | 词法/句式/结构/认知信号，带上下文抑制 | 校准与公开 benchmark |
| 可读性 | 句长/段长节奏、扫读负担 | 版面感知 |
| 报告契约 | 类型化 JSON Schema / Pydantic | SARIF、change log、MCP |

v0.1 是**确定性**、**诊断式**的：不调用 LLM，不自动改写源文件。

## 安装（v0.1，从源码）

```bash
git clone https://github.com/Agentic-Harness-Stack/doc-harness.git
cd doc-harness
uv sync --all-packages
uv run doc-harness --version
```

PyPI 包在 v0.2 事实台账落地后发布。

## 30 秒快速开始

```bash
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
```

输出 JSON / Markdown 报告：

```bash
uv run doc-harness audit examples/quickstart/sample.md \
  --genre proposal --audience 技术负责人 --purpose decide \
  --json /tmp/report.json --markdown /tmp/report.md
```

## CLI

```text
doc-harness audit <file> [--genre] [--audience] [--purpose] [--mode]
                          [--json PATH] [--markdown PATH] [--validate]
doc-harness --version
```

退出码：

| 码 | 含义 |
|---:|---|
| 0 | pass / warn |
| 1 | fail（P0 或维度失败） |
| 2 | 输入错误 |
| 4 | 内部错误 |
| 5 | 需要阻塞性人工签核 |

`diff`、`ledger` 在 **v0.2.0-beta**；MCP 和完整审计层在 **v0.2.0**。

## 架构

```text
.md / .docx / .txt
        │ ingest
        ▼
确定性规则  ──┐
              ├──► AuditReport（Pydantic / JSON Schema）
可选 LLM judge ┘          │
                          ├── L1 / L2 / L3 判级
                          ├── 只出报告和提案
                          └── L3 必须人工签核

CLI · MCP · CI/SARIF · 编辑器集成
```

- **Engine 确定性优先**：LLM judge 是可选项，不是真值来源。
- **审计与改写分离**：审计员不改源文件。
- **L3 是提案**：带 steelman、反方意见和签核要求。
- **报告类型化**：每个问题带 span、evidence、severity、confidence、rule ID。

设计细节见 [`docs/architecture/system-design.zh-CN.md`](docs/architecture/system-design.zh-CN.md)（中文摘要）和 [`docs/architecture/system-design.md`](docs/architecture/system-design.md)（完整版）、[`docs/adr/0001-four-layer.md`](docs/adr/0001-four-layer.md)、[`docs/architecture/related-work.md`](docs/architecture/related-work.md)。

## 为什么不是 humanizer

| | Humanizer | Doc-Harness |
|---|---|---|
| 目标 | 像人写、过检测 | 让 claim 可核、决策可执行 |
| 单位 | 句子 | claim / 节 / 全文 |
| 输出 | 改写后的正文 | 报告 + 提案，源文件不动 |
| 证据 | 无 | span + 规则 + 来源 |
| 指标 | 检测器分数 | 事实漏检、误报、过度改写 |
| 风险 | 编造具体 | L3 签核、审计/改写分离 |

不提供检测规避、假引用、假经历、假数据。

## 设计原则

1. **事实不可变**：数字、日期、单位、来源、否定、风险受保护。
2. **坏论证要改，不要润色**：无证据 claim、不可执行计划进入 L3。
3. **体裁是契约**：标准、白皮书、架构文档不能为“像人”删必需件。
4. **默认只报告，不覆盖**：输出报告和提案。
5. **不做检测表演**：审计文档，不优化作者身份检测器。

## 状态

- `v0.1.0-alpha`：确定性审计、类型化报告、路线图/L3 检测、合成 smoke suite。
- **v0.2.0-beta**（计划）：`diff`、ledger-lite、路线图+一个 argument rule、CLI JSON/HTML、10 例；无 runtime/MCP/claim graph。
- **v0.2.0**（计划）：claim graph、MiniCheck、体裁 profiles、LLM 论证/L3、MCP、30 例。
- **v0.3.0**（计划）：300 例 frozen test、编辑器集成、领域包、企业私有化。
- 路线图见 [`ROADMAP.md`](ROADMAP.md)。

## Benchmark

`benchmark/public/manifest.json` 是合成 smoke suite，不是质量 benchmark。

```bash
uv run python benchmark/run.py
```

10 例 beta benchmark 在 v0.2.0-beta；30 例 dev 在 v0.2.0；300 例 frozen 在 v0.3.0。人类评分、precision/recall、误报率、过度改写率齐备后才做质量声明；在此之前不宣称“业界最强”。

## 相关工作

复用并学习 Vale、textlint、Docling、MarkItDown、MiniCheck 和 MCP 生态；不是任何 humanizer 的 fork。见 [`docs/architecture/related-work.md`](docs/architecture/related-work.md)。

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。流程：[工作约定](docs/process/WORKING-AGREEMENTS.md)、[评审清单](docs/process/REVIEW.md)、[Agent 团队](docs/process/AGENT-TEAM.md)。规则 PR 必须带最小 fixture、期望 span、误报说明和回归测试。

## 安全

见 [`SECURITY.md`](SECURITY.md)。文档是不可信输入；不要在公开 issue 粘贴涉密材料。

## License

代码 Apache-2.0；文档与合成示例 CC-BY-4.0。见 [`LICENSE`](LICENSE)、[`LICENSE-docs`](LICENSE-docs)、[`NOTICE`](NOTICE)。
