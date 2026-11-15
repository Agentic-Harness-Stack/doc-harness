# Doc-Harness 系统方案设计（中文摘要）

> 完整设计见 [System Design](system-design.md)。本文是中文摘要，不替代完整文档。
> 设计决策与待解决问题见 [Design decisions](system-design-decisions.md)。
>
> **2026-11-15 实现状态注记：** 当前 v0.1 CLI 为
> `audit/ledger/diff/facts/claims/review/rewrite/apply/signoff`；下文中的
> `fix`/`check` 是 D12 计划稿，不是当前命令。`rewrite` 验证外部候选，
> `apply` 默认写副本，只有显式签核的 `--in-place` 才写源文件。以
> [CLI reference](../reference/cli.md) 为准。

## 1. 定位

Doc-Harness 是面向**中文技术文档**的审计优先工具链：技术方案、架构设计、白皮书、技术评审、标准规范、技术决策与交付材料。

它设计为审计五类问题：

1. 事实与证据（v0.2）：数字、日期、单位、来源、否定、风险。
2. 论证与决策（v0.1 部分；v0.2 完整）：claim-evidence、路线图可执行性、跨节矛盾、空泛建议。
3. 体裁与读者任务（v0.1 部分）：必需件、结构自由度、决策请求、可执行性。
4. AI 时代写作质量（v0.1 诊断）：词法、句式、结构、认知、翻译腔，带上下文抑制。
5. 可读性与信息架构（v0.1 评分；v0.2 findings）：节奏、扫读、章节路标。

v0.1 实现确定性子集：路线图/计划、提纲与体裁必需件、AI 痕迹、可读性/信息架构评分；事实台账、claim graph、LLM 论证审计、改写/保真 diff 属于 v0.2。

文档范围（D13）：DOCX / Markdown / TXT / HTML 可写；PDF 仅只读审计，且 v0.1 **尚未实现**（计划 v0.2），CLI 返回 `E_FORMAT_READ_ONLY`（退出码 2）；**不做 PPTX/XLSX**，其他扩展名返回 `E_UNSUPPORTED_FORMAT`（退出码 2），不静默跳过。完整矩阵见 [Input format matrix](../reference/formats.md)。

输出类型化 `AuditReport`；需要改写时按命令给出不同产物。默认值由命令决定（D12）：`review`/CI `check` 只审计；`rewrite` 只给提案/redline；`fix` 给完整修订副本 + diff + 变更摘要 + 事实漂移报告；`diff` 只读。只有显式 `fix --in-place` 才写源文件（Markdown/TXT；HTML 应用返回 `E_HTML_APPLY_PENDING`），且需确认、备份和 L2/L3 签核；DOCX 只写副本（Track Changes），`fix --in-place` 返回 `E_DOCX_IN_PLACE`。

各命令默认值：

| 命令 / 入口 | 默认产物 | 是否写源文件 | 签核 |
|---|---|---|---|
| `review`、CI `check` | 审计结果 | 否 | 无 |
| `rewrite` | 提案/redline（变更集，不是完整文档） | 否 | 无 |
| `fix`（作者面向） | 完整修订副本 + diff + 变更摘要 + 事实漂移报告 | 否，原文件不变 | L3 变更会标记，publish 前必须签核 |
| `fix --in-place` | 显式应用（Markdown/TXT；HTML 应用返回 `E_HTML_APPLY_PENDING`） | 是；需确认 + 备份；DOCX 拒绝并返回 `E_DOCX_IN_PLACE` | L2/L3 需签核；DOCX 只写副本 + Track Changes |
| `diff` | 事实漂移报告 | 否 | 无 |
| MCP `rewrite_document` | 完整修订内容 + diff | 仅 `allow_write=true` | L2/L3 另需签核 apply |

**不是** humanizer，不做检测规避，不做盲目覆盖式全文改写，不编造事实。`rewrite` 与 `fix` 是两个命令、两种意图，不互相替代。

## 2. 四层架构

```text
1. Engine        确定性契约 + 规则 + 报告
2. Agent Runtime 状态机 + 角色 + 类型化交接 + 人工签核（v0.2）
3. MCP Server    只读工具 + 提案工具（v0.2）
4. CLI / Skill   薄接口，不承载业务逻辑
```

## 3. 包结构

| 包 | 职责 | 状态 |
|---|---|---|
| `doc-harness-contracts` | Pydantic 契约、schema、错误 | v0.1 |
| `doc-harness-audit` | 引擎、CLI、ingest、确定性规则、渲染 | v0.1 |
| `doc-harness-runtime` | 编排器、角色、状态、预算 | v0.2 |
| `doc-harness-mcp` | MCP tools/resources/prompts | v0.2 |
| `doc-harness-benchmark` | 30/300 篇评测、人类评分 | v0.2 |
| `.github/actions/doc-harness` | GitHub Action / SARIF（仅 CI） | v0.2 |
| `doc-harness-integrations` | VS Code、Word/飞书 | v0.3 |

## 4. 核心流程

### v0.1（已实现）

```text
文档 → ingest → 确定性规则 → AuditReport（JSON/Markdown）→ 退出码
```

无 LLM、无网络、不改写源文件。`fact_fidelity=not_applicable`；v0.1 **不阻断** `pass`，v0.2 的 `not_audited` 才硬阻断（见 #4）。

### v0.2（计划）

```text
ingest → profile → ledger → diagnose → argue → genre → propose → verify → report
```

- 事实台账/claim graph；
- MiniCheck/ProvenanceGuard 适配；
- 论证审计、L3 提案、人工签核；
- 命令级改写默认值（D12）：`review`/`check` 只审计；`rewrite` 只出提案/redline；`fix` 出完整修订副本 + diff + 变更摘要 + 事实漂移报告，原文件不变；`diff` 只读；只有显式 `fix --in-place`（Markdown/TXT；HTML 应用返回 `E_HTML_APPLY_PENDING`）才写源文件，L2/L3 需签核；DOCX 用 Track Changes 且只写副本，`--in-place` 返回 `E_DOCX_IN_PLACE`，原文件哈希不变；
- MCP 只读工具 + `rewrite_document`（返回完整修订内容 + diff，默认不写源文件）；
- 30 篇 dev benchmark + 人类评分。

## 5. 关键契约

- `AuditReport`：verdict、dimensions、issues、L3 proposals、needs_human、limitations。
- v0.2 增加：coverage、policy、run、block-aware span、issue lifecycle。
- `FactLedger`：事实、来源、span、状态；`ClaimGraph`：claim-evidence 关系。
- `L3Proposal`：steelman、反方意见、facts-to-preserve、sign-off。
- `ChangeLog`：issue → proposal → sign-off → diff。

## 6. Agent Runtime

9 阶段状态机；每个阶段有类型化输入输出、预算、超时、失败模式、降级路径。

角色：Profile、Ingest、Ledger、Diagnostician、Argument Auditor、Genre Auditor、Style Auditor、Adversarial Critic、Fidelity Auditor、Reader Advocate、Report Writer。

硬约束：

- v0.2 起 P0 必须有 evidence + span；v0.1 的 outline P0 尚未强制（#4）；
- `not_audited` 不能判 pass；
- L3 必须人工签核；
- 审计与 apply 分离：默认值按命令区分（D12）——`review`/`check` 只审计，`rewrite` 只提案，`fix` 出完整修订副本但不改原文件，`diff` 只读；只有显式 `fix --in-place`（Markdown/TXT；HTML 应用返回 `E_HTML_APPLY_PENDING`）写源文件，L2/L3 必须签核；DOCX 只写副本并拒绝 `--in-place`；
- agent review 不是人类签核；
- 高风险变更需要作者之外两名人类，其中至少一名外部专家。

## 7. 安全与隐私

- 文档是不可信输入：zip bomb、XXE、宏、路径穿越、提示注入。
- 本地优先；默认不上传、不联网。
- 私有语料不入库、不进 CI、不上传 artifact。
- 代码 Apache-2.0；文档 CC-BY-4.0；`tech-deai` 规则已由项目所有者授权改为 Apache-2.0，公开前须通过 license gate。
- MCP 默认只读；路径白名单、大小限制、超时；只有显式 `allow_write=true` 且签核 apply 才写源文件。

## 8. 评测与路线图

- v0.1：确定性审计、类型化报告、路线图/L3、合成 smoke。
- v0.2：事实台账、claim graph、论证审计、命令级改写默认值（`review`/`check`、`rewrite`、`fix`、`fix --in-place`（DOCX 除外；HTML 应用 fail-closed）、`diff`）、MCP、GitHub Action/SARIF、30 篇 benchmark。
- v0.3：Word/飞书/编辑器集成、领域包、企业私有化；DOCX Track Changes 应用已在 v0.2（只写副本，拒绝 `--in-place`）。

Benchmark 门槛：Sprint 3 中期 P0 recall ≥0.85、precision ≥0.80；最终目标 P0 recall ≥0.90、precision ≥0.85、必需件 ≥0.90、误报 ≤0.15/篇、过度改写 ≤5%、读者任务 +20%。这些是目标，不是 v0.1 现状。

在这些门槛达到前，不宣称“业界最强”或 SOTA。

## 9. 当前状态

- v0.1 已可运行：CLI、package/gate tests、1 个合成 public smoke、CI gate；私有 seed 仅内部使用，不入库。
- 未实现：事实审计、LLM 论证审计、MCP、命令级改写默认值（`review`/`rewrite`/`fix`/`fix --in-place`）、30/300 篇公开 benchmark。
- 公开前须通过 `scripts/check_licenses.py`；`benchmark/private` 始终不入库。

完整设计、组件图、时序图、数据契约、风险与开放问题见 [system-design.md](system-design.md)。
