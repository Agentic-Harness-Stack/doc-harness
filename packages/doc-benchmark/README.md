# doc-benchmark（规划中）

Doc-Harness 的中文技术文档审计 benchmark。

目标：

- 30 篇 seed / 300 篇扩展，覆盖技术方案、架构、白皮书、CTO 汇报、申报书、总结、周报、纪要、邮件、PRD、标准。
- 每篇 4 版：原文、AI 改写、技能改写、专家修订。
- 人类盲评 + 基线对照（通用 LLM 改写、人类编辑、Vale/textlint）。
- 指标：事实保真、必需件、具体度、判断质量、误报率、过度改写率、读者任务。

v0.1 的 10 篇 seed 暂放在 `packages/doc-audit/benchmark/manifest.json`，Sprint 1 迁移到本包。
