#!/usr/bin/env python3
"""Guard against pathological audit latency on a ~50k-character document."""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

from doc_harness.audit import audit

BUDGET_SECONDS = float(os.environ.get("PERF_BUDGET_SECONDS", "10"))
TARGET_CHARS = 50_000

SECTION = """
## 第{n}节 容量与验证

当前集群有 {n} 个节点，单节点吞吐为 {throughput} 请求/秒，基线为 {baseline}。本节记录容量评估、压测结果和回退条件。前置依赖是监控改造，负责人为平台组，通过标准是连续三天错误率低于 0.1%。风险是扩容期间容量不足，需要在夜间分批切换。验证方法是对比切流前后的 P95 延迟和错误率，保留原始监控数据。若指标恶化超过 20%，停止切流并回退到旧集群。
"""


def build_document() -> str:
    parts = ["# 容量治理方案", "", "## 背景", "", "本方案用于验证审计器在长文档上的稳定性。", ""]
    index = 0
    while sum(len(part) for part in parts) < TARGET_CHARS:
        index += 1
        parts.append(
            SECTION.format(
                n=index,
                throughput=1000 + index * 7,
                baseline=900 + index * 5,
            )
        )
    return "".join(parts)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "perf-50k.md"
        path.write_text(build_document(), encoding="utf-8")
        chars = len(path.read_text(encoding="utf-8"))
        started = time.perf_counter()
        audit(path, genre="proposal")
        elapsed = time.perf_counter() - started

    print(f"audit {chars} chars in {elapsed:.2f}s (budget {BUDGET_SECONDS:.1f}s)")
    return 0 if elapsed <= BUDGET_SECONDS else 1


if __name__ == "__main__":
    raise SystemExit(main())
