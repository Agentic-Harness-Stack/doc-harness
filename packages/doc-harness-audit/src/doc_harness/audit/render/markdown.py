"""Markdown renderer for AuditReport v0.1."""

from __future__ import annotations

from typing import Any


def _esc(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    doc = report["document"]
    verdict = report["verdict"]
    lines = [
        f"# 文档审计报告：{doc.get('title') or doc['path']}",
        "",
        f"- 报告 ID：`{report['report_id']}`",
        f"- 生成时间：{report.get('created_at', '')}",
        f"- 文档：`{doc['path']}`",
        f"- 体裁：`{doc['genre']}`；读者：{', '.join(doc.get('audience') or []) or '未指定'}；用途：`{doc.get('purpose')}`",
        f"- 字符数：{doc.get('chars', 0)}；SHA256：`{doc.get('sha256', '')[:16]}…`",
        "",
        "## 结论",
        "",
        f"**{verdict['status'].upper()}**：{verdict['summary']}",
        "",
        f"- 象限：{verdict.get('quadrant') or '未计算'}",
        f"- 需要 L3：{'是' if verdict.get('l3_required') else '否'}",
        f"- 需要人工签核：{'是' if verdict.get('human_signoff_required') else '否'}",
        "",
        "## 维度",
        "",
        "| 维度 | 状态 | 分数 | 问题数 | 说明 |",
        "|---|---|---:|---:|---|",
    ]
    for d in report["dimensions"]:
        lines.append(
            f"| {_esc(d['name'])} | {d['status']} | {'' if d.get('score') is None else d['score']} | {d.get('issue_count', 0)} | {_esc(d.get('summary', ''))} |"
        )

    lines += ["", "## 问题", ""]
    if not report["issues"]:
        lines.append("未发现 P0/P1 问题。")
    else:
        lines += [
            "| ID | 严重度 | 层级 | 维度 | 问题 | 原因 | 建议 | 需人工 |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for i in report["issues"]:
            lines.append(
                f"| {i['id']} | {i['severity']} | {i['layer']} | {i['dimension']} | {_esc(i['title'])} | {_esc(i['why'])} | {_esc(i['fix'])} | {'是' if i.get('needs_human') else '否'} |"
            )

    if report.get("l3_proposals"):
        lines += ["", "## L3 提案（需人工签核）", ""]
        for p in report["l3_proposals"]:
            lines += [
                f"### {p['id']} · {p['section']} · {p['action']}",
                "",
                f"- 关联问题：{p['issue_id']}",
                f"- 理由：{p['reason']}",
                f"- Steelman：{p['steelman']}",
                f"- 反方意见：{p.get('counterargument', '')}",
                f"- 提案：{p['proposal']}",
                f"- 需签核：{'是' if p.get('needs_signoff') else '否'}",
                "",
            ]

    if report.get("needs_human"):
        lines += ["", "## 需要人工确认", ""]
        for q in report["needs_human"]:
            lines.append(
                f"- **{q['id']}**（{'阻塞' if q.get('blocking') else '非阻塞'}）：{q['question']}  \n  原因：{q['why']}"
            )

    lines += ["", "## 限制", ""]
    for lim in report.get("limitations", []):
        lines.append(f"- {lim}")

    lines += [
        "",
        "---",
        "",
        "本报告是编辑与论证诊断，不是作者身份检测。L3 提案默认不执行，需作者/决策者签核。",
    ]
    return "\n".join(lines) + "\n"
