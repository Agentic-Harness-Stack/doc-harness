"""Path discovery for local development.

The v0.1 engine reuses the `tech-deai` rule package, which currently lives
outside this repository. These helpers keep the engine usable from any working
directory and make the dependency explicit until it is vendored.
"""

from __future__ import annotations

import os
from pathlib import Path


def find_tech_deai_scripts() -> Path:
    env = os.environ.get("TECH_DEAI_SCRIPTS")
    if env:
        p = Path(env).expanduser().resolve()
        if (p / "scan_ai_tells.py").exists():
            return p
        raise FileNotFoundError(f"TECH_DEAI_SCRIPTS 不包含 scan_ai_tells.py: {p}")
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "tech-deai" / "scripts"
        if (candidate / "scan_ai_tells.py").exists():
            return candidate
    raise FileNotFoundError(
        "找不到 tech-deai/scripts；请设置 TECH_DEAI_SCRIPTS 环境变量，"
        "或把 tech-deai 放在本仓库上级目录。"
    )


def find_workspace_root() -> Path:
    env = os.environ.get("DAE_WORKSPACE")
    if env:
        return Path(env).expanduser().resolve()
    for parent in Path(__file__).resolve().parents:
        if (parent / "AI在操作系统领域研发提效的能力分析.md").exists():
            return parent
        if (parent / "tech-deai" / "scripts").exists():
            return parent
    return Path.cwd()
