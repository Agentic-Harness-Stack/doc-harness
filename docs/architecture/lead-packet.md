# Repair Plan and Lead Packet

> Status: Proposed. Owner: Architect. Date: 2026-11-16.
>
> 关联：[excellence-strategy.md](excellence-strategy.md)、[style-layer.md](style-layer.md)、
> [ADR-0011](../adr/0011-skill-ecosystem-boundary.md)、
> [ADR-0012](../adr/0012-style-layer-boundary.md)、
> [issue #151](https://github.com/Agentic-Harness-Stack/doc-harness/issues/151)。

## 1. 问题

Doc-Harness 现在能给出 audit、facts、claims、truth 和 rewrite drift，但工程师仍然
要花几小时把发现变成修改，tech lead 也没有一页纸能判断“这篇文档能不能信”。只诊断
不修复，核心 gap 只补了一半；只给报告不给交接物，tech lead 仍要重新读全文。

目标：让一次 `review`/`truth` 的结果直接变成两份东西：

1. **FixPlan**：给作者的、最小化、可验证的修改建议；
2. **LeadPacket**：给 tech lead 的、一页纸的交接与未决问题清单。

两者都是**只读产物**，不是自动批准，也不是自动改写。

## 2. FixPlan

FixPlan 把每个 finding 映射为最小编辑建议：

- `finding_id`、`rule_id`、`check_id`、severity；
- `original_span`、`proposed_text`（可选，作者可拒绝）；
- `rationale`：为什么改、改哪一类问题；
- `preserve`：必须保留的事实/数字/日期/单位/否定/承诺/claim；
- `expected_delta`：可读性、AI-style density、claim 覆盖等预期变化；
- `verification`：应用后必须重新跑 `rewrite`/`diff`/`truth`；
- `status`：`proposed | accepted | rejected | applied`。

硬规则：

- 只读输出；不自动 `apply`。
- 每个编辑必须绑定 finding；禁止“顺手润色全文”。
- 不得改变受保护事实；候选稿变化必须通过 `rewrite` 验证。
- 无法给出安全建议时，输出 `needs_human` 和原因，而不是猜。
- 不引入新的 AI-tell；style edit 必须重新跑 style 检查。

## 3. LeadPacket

LeadPacket 是给 tech lead 的交接页，不是全文摘要：

| Section | 内容 |
|---|---|
| Verdict | `leadership-ready` / `review` / `blocked` / `not_audited`，以及 gates 状态 |
| Blockers | P0/P1、未解决的 signoff、未验证的受保护事实 |
| Unverified | 未核实 claim/数字/来源、假设、`not_audited` coverage |
| Open decisions | 需要 tech lead 决策的问题、选项、取舍 |
| Changes | 候选稿相对原文的受保护事实/claim drift、过度改写 |
| Evidence | report ID、规则/模型版本、coverage、limitations、artifact links |
| Signoff | 本地签核记录、信任级别、有效期；明确“不是身份认证” |
| Next | 作者下一步、需要谁批准、什么条件下可重跑 |

信任级别：

- `self-asserted`：仅本地运行，无签核；
- `local-signoff`：有 HMAC 签核记录，但 principal 是自报的；
- `human-approved`：作者之外的人批准（未来）。

LeadPacket 不得把 `not_audited` 写成通过，不得隐藏 unverified，不得用“已审计”
替代“已证明为真”。

## 4. 数据与契约

输入：

- `AuditReport`：规则发现、severity、span、L2/L3；
- `TruthReport`：T1–T8、coverage、claim_grounding、limitations；
- `RewriteVerification`：fact/claim drift、blocked、over-editing；
- `DiffReport`：受保护事实变化；
- `SignoffRecord`：scope、expiry、principal（自报）；
- `FixPlan`：建议性编辑。

输出：

- `FixPlan`（JSON/Markdown）；
- `LeadPacket`（JSON/Markdown）；
- 两者都带 `report_id`、`created_at`、`source_sha256`、`ruleset_version`、
  `coverage`、`limitations`。

## 5. CLI / API

只读优先：

```bash
doc-harness review draft.md --truth --lead-packet packet.md
doc-harness truth draft.md --json truth.json
doc-harness rewrite draft.md --candidate revised.md --json rewrite.json
doc-harness lead-packet draft.md \
  --review review.json --truth truth.json --rewrite rewrite.json \
  --out packet.md
```

规则：

- `lead-packet` 只读，不写源文件；
- 没有 truth/rewrite 输入时，packet 必须标 `not_audited`，不能推断；
- `--fail-on` 只影响退出码，不改变 packet 内容；
- HTML/CI 报告是后续适配器，不是核心契约。

## 6. 验收

- [ ] `LeadPacket` / `FixPlan` contracts 有 JSON roundtrip 和 Markdown renderer。
- [ ] `lead-packet` 从现有 report 生成，不新增 truth/claim 判断。
- [ ] 每个 packet item 链接到 finding/claim/fact/span/report。
- [ ] `not_audited`/`unverified` 在 packet 中可见，不能被渲染成 pass。
- [ ] FixPlan 不写源文件；应用后必须重新验证。
- [ ] 一个 synthetic AI draft 的端到端 demo：review/truth -> fix plan -> candidate ->
      rewrite -> packet。
- [ ] 不引入 LLM/network；不改变现有 CLI 默认行为。

## 7. 实施顺序

1. `LeadPacket` contract + renderer（只读、从现有 reports 生成）。
2. `lead-packet` command + tests；无 truth 输入时标 `not_audited`。
3. `FixPlan` contract + 最小编辑建议（先支持 T1/T2/T3/T4/T6/T8 findings）。
4. 应用后重新验证：`rewrite`/`diff`/`truth` 结果写回 packet。
5. PR comment / Confluence / Feishu 适配器（后置，不做核心依赖）。

## 8. 非目标

- 不做自动改写或自动批准。
- 不做“AI 味分数”单一指标。
- 不把 packet 做成营销摘要或全文翻译。
- 不替代人类评审；`human-approved` 需要作者之外的人。
- 不把未审计项隐藏为通过。

## 9. 风险

| 风险 | 对策 |
|---|---|
| packet 让未核实内容看起来更权威 | unverified/limitations 固定区块；禁止 pass 措辞 |
| FixPlan 变成全文润色 | 每个 edit 绑定 finding；最小编辑；verifier |
| signoff 被误当身份认证 | 明确 principal 自报、scope/expiry；human-approved 单独标记 |
| report 组合不一致 | 记录 source sha/report IDs；不一致时 refused |
| 过度依赖 LLM 建议 | 规则优先；建议必须可验证、可拒绝 |
