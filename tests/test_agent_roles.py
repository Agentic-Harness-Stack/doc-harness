from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".kilo" / "agent"

REQUIRED = {
    "repo-guardian.md",
    "implementer.md",
    "review-fixer.md",
    "qa-verifier.md",
    "code-reviewer.md",
    "architect.md",
    "issue-triager.md",
    "truth-integrator.md",
}


def test_agent_roles_are_self_contained() -> None:
    names = {path.name for path in AGENTS.glob("*.md")}
    assert names >= REQUIRED
    for path in AGENTS.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---\n"), path
        assert "description:" in text, path
        assert "permission:" in text, path
        assert "zeren" not in text.lower(), path


def test_local_command_and_policy_exist() -> None:
    assert (ROOT / ".kilo" / "command" / "guardian.md").is_file()
    assert (ROOT / "AGENTS.md").is_file()
    assert (ROOT / "docs" / "process" / "UNIFIED-AGENT-WORKFLOW.md").is_file()

