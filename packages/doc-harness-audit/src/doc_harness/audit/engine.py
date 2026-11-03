"""Document Audit Engine v0.1.

Single-document audit: reuses the `tech-deai` deterministic scanner and turns
its findings into a stable `AuditReport` contract.

This is intentionally deterministic. LLM judges (claim-evidence, steelman,
reader task) are Sprint 1; the report schema already has fields for them.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from doc_harness.contracts import (
    AuditReport,
    Coverage,
    CoverageItem,
    Dimension,
    DocumentInfo,
    EngineInfo,
    Evidence,
    Issue,
    L3Proposal,
    NeedsHuman,
    Policy,
    RunInfo,
    Span,
    Verdict,
    validate_report,
)
from doc_harness.contracts.common import DimensionId, DimensionStatus, Layer, Purpose, Severity, Status

from .ingest import BlockMap, build_block_map, extract, quote_hash
from .ledger import build_ledger, evaluate_ledger_rules
from .rules import analyze
from .rules.registry import load_registry

SEVERITY_TO_STATUS = {"P0": "fail", "P1": "warn", "P2": "warn", "info": "pass"}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _title(blocks: list[dict], fallback: str) -> str:
    for b in blocks:
        if b.get("type") == "heading":
            return b.get("text", "").strip() or fallback
    return fallback


def _dimension_status(score: float | None, *, fail_below: float = 45, warn_below: float = 65) -> str:
    if score is None:
        return "not_applicable"
    if score < fail_below:
        return "fail"
    if score < warn_below:
        return "warn"
    return "pass"


def _hit_to_issue(hit: dict, index: int, block_map: BlockMap | None = None) -> Issue:
    name = hit.get("name", "未命名问题")
    is_roadmap = name == "不可执行的计划/路线图"
    dimension: DimensionId
    severity: Severity
    if is_roadmap:
        dimension, severity = "argument", "P0"
    else:
        # AI-tell hits are diagnostic in v0.1; only the roadmap/plan issue is P0.
        dimension, severity = "ai_tells", "P2"
    raw_layer = hit.get("layer", "L2")
    if raw_layer == "translationese":
        raw_layer = "L2"
    layer: Layer = raw_layer if raw_layer in {"D", "L4", "L3", "L2", "L1", "L0"} else "L2"
    context = hit.get("context", "")
    why = hit.get("reason") or f"{name}：{context}"
    fix = hit.get("advice") or "回到上下文，判断是否承载真实信息；不承载就删除或改写。"
    resolution = load_registry().resolve_hit(hit)
    tags = [hit.get("category", ""), layer]
    if not resolution.registered:
        tags.append("unregistered")
    start = int(hit.get("start", 0))
    end = int(hit.get("end", 0))
    quote = block_map.scan_text[start:end] if block_map is not None else context[:300]
    anchor = block_map.locate(start, end) if block_map is not None else None
    if anchor is not None:
        span = Span(
            start=anchor.start,
            end=anchor.end,
            text=quote,
            section=anchor.section_path[-1] if anchor.section_path else hit.get("section", ""),
            paragraph=None,
            block_id=anchor.block_id,
            block_offset_start=anchor.block_offset_start,
            block_offset_end=anchor.block_offset_end,
            quote_hash=quote_hash(quote),
            section_path=list(anchor.section_path),
            table_cell=anchor.table_cell,
            span_quality="exact",
        )
    else:
        span = Span(
            start=0,
            end=0,
            text=quote,
            section=hit.get("section", ""),
            quote_hash=quote_hash(quote),
            section_path=[hit.get("section", "")] if hit.get("section") else [],
            span_quality="degraded",
        )
    return Issue(
        id=f"ISS-{index:03d}",
        dimension=dimension,
        severity=severity,
        layer=layer,
        title=name,
        why=why,
        fix=fix,
        needs_human=is_roadmap,
        confidence=0.85 if hit.get("severity") == "strong" else 0.65,
        span=span,
        evidence=[Evidence(type="rule", ref=resolution.rule_id, text=context[:300])],
        rule_id=resolution.rule_id,
        tags=tags,
        fingerprint=hashlib.sha256(f"{resolution.rule_id}|{name}|{context}".encode()).hexdigest()[:16],
        status="open",
    )


def audit(
    path: str | Path,
    genre: str = "auto",
    audience: list[str] | None = None,
    purpose: Purpose = "unknown",
    mode: str = "standard",
    ledger: bool = False,
) -> dict[str, Any]:
    """Audit one document and return a schema-valid report dict.

    With `ledger=True`, run ledger-lite and mark fact fidelity as partial. This
    is still a deterministic extraction pass, not a truth or source-quality audit.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    text, blocks = extract(path)
    block_map = build_block_map(text, blocks)
    scan = analyze(path, genre=genre)
    quality = scan["summary"]["quality_scores"]
    template_risk = scan["summary"]["template_risk"]
    outline_mode = bool(scan["blocks"].get("outline_mode"))
    missing = list(scan["metrics"].get("genre_missing_elements") or [])

    issues: list[Issue] = []
    l3_proposals: list[L3Proposal] = []
    needs_human: list[NeedsHuman] = []
    seen: set[tuple[str, str]] = set()

    effective_hits = [h for h in scan.get("pattern_hits", []) if h.get("severity") in {"strong", "medium"}]
    for hit in effective_hits:
        key = (hit.get("name", ""), hit.get("context", "")[:80])
        if key in seen:
            continue
        seen.add(key)
        issue = _hit_to_issue(hit, len(issues) + 1, block_map)
        issues.append(issue)
        if issue.title == "不可执行的计划/路线图":
            l3_proposals.append(
                L3Proposal(
                    id=f"L3-{len(l3_proposals) + 1:03d}",
                    issue_id=issue.id,
                    section=str(hit.get("section") or "计划/路线图"),
                    action="restructure",
                    reason=issue.why,
                    steelman=(
                        "原文试图用阶段化时间表给出投入顺序，优点是覆盖面广、易读；"
                        "但缺少负责人、前置依赖、基线和停止条件，且可能与文档自己的诊断矛盾。"
                    ),
                    counterargument="如果时间表只是内部讨论稿、不用于派活，缺 owner/gate 可以暂缓；但作为技术决策材料，必须可执行。",
                    proposal=(
                        "改为门控路线图：每道门写负责人（角色，待确认）、前置依赖、"
                        "通过标准、停止/回退条件；先解决原文识别的约束；资源比例降级为"
                        "待验证假设。"
                    ),
                    facts_to_preserve=[],
                    needs_signoff=True,
                )
            )
        if len(issues) >= 60:
            break

    if outline_mode:
        outline_rule = load_registry().resolve("outline_mode")
        outline_tags = ["outline", "genre"]
        if not outline_rule.registered:
            outline_tags.append("unregistered")
        issues.append(
            Issue(
                id=f"ISS-{len(issues) + 1:03d}",
                dimension="genre",
                severity="P0",
                layer="D",
                title="这是提纲/工作稿，不是成稿",
                why=f"检测到 {scan['blocks'].get('notes', 0)} 条编写注记/待补标记，正文成稿度不足。",
                fix="先做成稿度诊断和待补事实清单，再按分节扩写；不要按成稿做语言层去味。",
                needs_human=True,
                confidence=0.9,
                rule_id=outline_rule.rule_id,
                tags=outline_tags,
                span=Span(
                    start=0,
                    end=min(120, len(text)),
                    text=text[:120],
                    section="outline",
                    quote_hash=hashlib.sha256(text[:120].encode("utf-8")).hexdigest()[:16],
                    section_path=["outline"],
                    span_quality="degraded",
                ),
                evidence=[Evidence(type="human", ref=outline_rule.rule_id, text="outline or working draft")],
                fingerprint=hashlib.sha256(f"{outline_rule.rule_id}|outline".encode()).hexdigest()[:16],
                status="open",
            )
        )
        needs_human.append(
            NeedsHuman(
                id="Q-OUTLINE",
                question="这份文档是提纲/工作稿，是否先扩写再审计？",
                why="提纲/半稿不按成稿评分；语言层去味会掩盖缺失的事实和论证。",
                blocking=True,
            )
        )

    for m in missing:
        genre_rule = load_registry().resolve("genre_required_element")
        genre_tags = ["genre", "required_element"]
        if not genre_rule.registered:
            genre_tags.append("unregistered")
        issues.append(
            Issue(
                id=f"ISS-{len(issues) + 1:03d}",
                dimension="genre",
                severity="P1",
                layer="D",
                title=f"体裁必需件可能缺失：{m}",
                why=f"体裁 {scan['meta']['genre']} 的必需件“{m}”未检出。",
                fix="按体裁契约补齐；如果是分节稿，确认该必需件是否由其他章节承担。",
                needs_human=False,
                confidence=0.6,
                rule_id=genre_rule.rule_id,
                tags=genre_tags,
                fingerprint=hashlib.sha256(f"{genre_rule.rule_id}|{m}".encode()).hexdigest()[:16],
                status="open",
            )
        )

    if any(i.title == "不可执行的计划/路线图" for i in issues):
        needs_human.append(
            NeedsHuman(
                id="Q-L3-ROADMAP",
                question="路线图缺少负责人/依赖/停止条件，是否接受 L3 重写提案？",
                why="L3 会删除/替换整节，涉及投入顺序和责任分配，必须由作者或决策者签核。",
                blocking=True,
            )
        )

    ledger_limitations: list[str] = []
    fact_ledger = build_ledger(path, text=text, blocks=blocks) if ledger else None
    if fact_ledger is not None:
        for hit in evaluate_ledger_rules(fact_ledger, text=text):
            refs = [str(item) for item in hit.get("evidence") or [hit.get("fact_id", "")]]
            ledger_tags = ["ledger", "fact_fidelity"]
            if not hit.get("rule_registered", True):
                ledger_tags.append("unregistered")
            issues.append(
                Issue(
                    id=f"ISS-{len(issues) + 1:03d}",
                    dimension="fact_fidelity",
                    severity=cast(Severity, hit["severity"]),
                    layer="L2",
                    title=str(hit.get("title") or "事实层规则命中"),
                    why=str(hit["why"]),
                    fix=str(hit["fix"]),
                    needs_human=bool(hit.get("needs_human", False)),
                    confidence=0.8,
                    span=hit["span"],
                    evidence=[Evidence(type="rule", ref=str(hit["rule_id"]), text=ref) for ref in refs],
                    rule_id=str(hit["rule_id"]),
                    tags=ledger_tags,
                    fingerprint=hashlib.sha256(f"{hit['rule_id']}|{hit.get('fact_id', '')}".encode()).hexdigest()[:16],
                    status="open",
                )
            )
        ledger_limitations = [
            "Ledger-lite extracts explicit mentions and marks fact_fidelity as partial; "
            "it does not verify truth, source quality, or rewrite drift.",
            f"Ledger scope: {len(fact_ledger.facts)} facts, counts {fact_ledger.counts}; "
            "deterministic NUM/DATE/UNIT/NEG/SRC/SPAN candidates only, never P0.",
            "Ledger findings are heuristic candidates for human review; they do not prove a fact is false.",
        ]

    dims = [
        Dimension(
            id="fact_fidelity",
            name="事实与证据",
            status=cast(DimensionStatus, "partial" if ledger else "not_applicable"),
            score=None,
            summary=(
                f"ledger-lite 已抽取 {len(fact_ledger.facts)} 条明确事实，运行六类确定性规则；不判断真伪。"
                if fact_ledger is not None
                else "单文档审计未提供原文对照；改写前后请运行 check_fidelity/verify_fidelity。"
            ),
            issue_count=sum(1 for i in issues if i.dimension == "fact_fidelity"),
        ),
        Dimension(
            id="argument",
            name="论证与决策",
            status=cast(
                DimensionStatus,
                "fail"
                if any(i.dimension == "argument" and i.severity == "P0" for i in issues)
                else _dimension_status(quality.get("论证主线"), fail_below=45, warn_below=65),
            ),
            score=quality.get("论证主线"),
            summary="检查 claim-evidence、跨节矛盾、建议可执行性；L3 需人工签核。",
            issue_count=sum(1 for i in issues if i.dimension == "argument"),
        ),
        Dimension(
            id="genre",
            name="体裁与读者任务",
            status=cast(
                DimensionStatus,
                "needs_human" if outline_mode else _dimension_status(quality.get("体裁适配")),
            ),
            score=quality.get("体裁适配"),
            summary="检查必需件、结构自由度、读者任务。",
            issue_count=sum(1 for i in issues if i.dimension == "genre"),
        ),
        Dimension(
            id="ai_tells",
            name="AI 痕迹",
            status=cast(
                DimensionStatus,
                "pass" if template_risk <= 30 else "warn" if template_risk <= 55 else "fail",
            ),
            score=round(100 - template_risk, 1),
            summary="词法/句式/结构/认知/翻译腔/路线图模板；只统计 effective 命中。",
            issue_count=sum(1 for i in issues if i.dimension == "ai_tells"),
        ),
        Dimension(
            id="readability",
            name="可读性",
            status=cast(DimensionStatus, _dimension_status(quality.get("可读性"))),
            score=quality.get("可读性"),
            summary="句长/段长节奏、长句比例、扫读负担。",
            issue_count=0,
        ),
        Dimension(
            id="information_architecture",
            name="信息架构",
            status=cast(DimensionStatus, _dimension_status(quality.get("结构节奏"))),
            score=quality.get("结构节奏"),
            summary="详略、章节功能、标题路标、列表/表格可读性。",
            issue_count=0,
        ),
    ]

    status: Status
    if outline_mode:
        status = "needs_human"
        summary = "这不是成稿：提纲/工作稿占比高，先补事实和论证，再做语言层去味。"
        human_signoff = True
    elif any(i.severity == "P0" for i in issues) or any(d.status == "fail" for d in dims):
        status = "fail"
        summary = "存在 P0 实质性问题或维度失败（如不可执行计划/与证据矛盾），需要 L3 提案和人工签核。"
        human_signoff = True
    elif any(i.severity == "P1" for i in issues) or any(d.status == "warn" for d in dims):
        status = "warn"
        summary = "存在 P1/P2 问题或维度预警；建议定向修改，不一定要全文重写。"
        human_signoff = False
    elif sum(1 for i in issues if i.severity == "P2") >= 30:
        status = "warn"
        summary = "存在大量 P2 诊断项（≥30）；不一定影响事实/论证，但建议抽样清理，避免噪声掩盖重点。"
        human_signoff = False
    else:
        status = "pass"
        summary = "未发现 P0/P1 实质性问题；仍需人工复核语义保真和体裁必需件。"
        human_signoff = False

    quadrant = scan["summary"].get("quadrant")
    if any(i.severity == "P0" for i in issues):
        quadrant = "内容待核 / 存在 P0"
    if outline_mode:
        quadrant = "提纲 / 未成稿"

    report_id = str(uuid.uuid4())
    issue_truncated = len(effective_hits) > 60
    coverage = Coverage(
        items=[
            CoverageItem(
                dimension="fact_fidelity",
                status="partial" if ledger else "not_applicable",
                scope=(
                    f"ledger-lite: explicit facts only ({len(fact_ledger.facts)} extracted); no truth/source verification"
                    if fact_ledger is not None
                    else "single-document"
                ),
                reason="deterministic rules only; truth/source quality not verified" if ledger else "",
            ),
            CoverageItem(dimension="argument", status="partial", scope="roadmap/outline only"),
            CoverageItem(dimension="genre", status="partial", scope="required elements"),
            CoverageItem(dimension="ai_tells", status="audited", scope="deterministic scan"),
            CoverageItem(dimension="readability", status="partial", scope="scores only"),
            CoverageItem(dimension="information_architecture", status="partial", scope="scores only"),
        ],
        truncated=issue_truncated,
        scope="deterministic v0.1; issue list truncated at 60" if issue_truncated else "deterministic v0.1",
    )
    report = AuditReport(
        report_id=report_id,
        created_at=datetime.now(UTC).isoformat(),
        document=DocumentInfo(
            path=str(path),
            title=_title(blocks, path.stem),
            genre=scan["meta"]["genre"],
            audience=audience or [],
            purpose=purpose,
            sha256=_sha256(text),
            chars=scan["meta"]["chars"],
            language="zh-CN",
        ),
        engine=EngineInfo(mode=mode),
        verdict=Verdict(
            status=status,
            summary=summary,
            confidence=0.7,
            quadrant=quadrant,
            l3_required=bool(l3_proposals),
            human_signoff_required=human_signoff,
        ),
        dimensions=dims,
        issues=issues,
        l3_proposals=l3_proposals,
        needs_human=needs_human,
        coverage=coverage,
        policy=Policy(fail_on=["P0"]),
        run=RunInfo(
            run_id=report_id,
            engine_version=EngineInfo().version,
            ruleset_version=EngineInfo().ruleset_version,
            input_sha256=_sha256(text),
            deterministic_class="D0",
        ),
        limitations=[
            *scan.get("caveats", []),
            *ledger_limitations,
            "Sprint 0 只做确定性扫描；claim-evidence、steelman、读者任务尚未接入 LLM judge。",
            (
                "ledger-lite 只抽取文档明确写出的内容，不判断真伪、来源质量或改写漂移。"
                if ledger
                else "单文档模式不做事实保真；请在改写前后提供原文/改写稿对。"
            ),
        ],
    ).to_dict()
    validate_report(report)
    return report


def write_report(report: dict[str, Any], out_json: str | Path | None = None, out_md: str | Path | None = None) -> None:
    import json

    from .render.markdown import render_markdown

    if out_json:
        Path(out_json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if out_md:
        Path(out_md).write_text(render_markdown(report), encoding="utf-8")
