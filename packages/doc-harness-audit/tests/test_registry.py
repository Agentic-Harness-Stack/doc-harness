from __future__ import annotations

from pathlib import Path

import pytest
from doc_harness.audit import audit
from doc_harness.audit.engine import _hit_to_issue
from doc_harness.audit.rules import analyze
from doc_harness.audit.rules.registry import ID_RE, RegistryError, RuleRegistry, load_registry

ROOT = Path(__file__).resolve().parents[3]
RULE_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "rules"


@pytest.fixture(scope="module")
def registry() -> RuleRegistry:
    return load_registry()


def test_registry_is_valid(registry: RuleRegistry):
    assert registry.rules
    assert registry.validate(ROOT) == []
    assert all(ID_RE.match(rule.id) for rule in registry.rules.values())
    assert len({rule.id for rule in registry.rules.values()}) == len(registry.rules)


def test_known_pattern_resolves_to_stable_id(registry: RuleRegistry):
    assert registry.resolve("negation_contrast").rule_id == "DH-AI-SYN-001"
    assert registry.resolve("negation_contrast").registered is True
    assert registry.resolve("roadmap_template").rule_id == "DH-ARG-ROAD-001"


def test_word_list_category_falls_back(registry: RuleRegistry):
    assert registry.resolve("赋能", "banned").rule_id == "DH-AI-LEX-002"
    assert registry.resolve("据悉", "vague_attribution").rule_id == "DH-AI-SRC-001"


def test_unknown_pattern_falls_back_unregistered(registry: RuleRegistry):
    resolution = registry.resolve("brand_new_pattern")
    assert resolution.rule_id == "brand_new_pattern"
    assert resolution.registered is False
    assert resolution.matched_by == "unregistered"


def test_engine_marks_unknown_hits_unregistered():
    issue = _hit_to_issue(
        {
            "pattern": "brand_new_pattern",
            "name": "新规则",
            "layer": "L2",
            "severity": "medium",
            "context": "上下文",
            "start": 0,
            "end": 3,
        },
        1,
    )
    assert issue.rule_id == "brand_new_pattern"
    assert "unregistered" in issue.tags


def test_engine_resolves_known_hits():
    issue = _hit_to_issue(
        {
            "pattern": "negation_contrast",
            "name": "否定式对比",
            "layer": "L2",
            "severity": "strong",
            "context": "不是甲，而是乙。",
            "start": 0,
            "end": 9,
        },
        1,
    )
    assert issue.rule_id == "DH-AI-SYN-001"
    assert "unregistered" not in issue.tags


def test_duplicate_ids_and_legacy_targets_are_rejected():
    with pytest.raises(RegistryError, match="duplicate rule id"):
        RuleRegistry.from_dict(
            {
                "rules": [
                    {
                        "id": "DH-AI-SYN-001",
                        "name": "a",
                        "dimension": "ai_tells",
                        "layer": "L2",
                        "severity": "P2",
                        "status": "active",
                        "version": "1.0.0",
                        "requires_llm": False,
                        "fixtures": {"positive": ["a"], "negative": ["b"]},
                        "false_positive_note": "n",
                        "docs_url": "u",
                    },
                    {
                        "id": "DH-AI-SYN-001",
                        "name": "b",
                        "dimension": "ai_tells",
                        "layer": "L2",
                        "severity": "P2",
                        "status": "active",
                        "version": "1.0.0",
                        "requires_llm": False,
                        "fixtures": {"positive": ["a"], "negative": ["b"]},
                        "false_positive_note": "n",
                        "docs_url": "u",
                    },
                ]
            }
        )
    with pytest.raises(RegistryError, match="targets unknown rule"):
        RuleRegistry.from_dict(
            {
                "rules": [
                    {
                        "id": "DH-AI-SYN-001",
                        "name": "a",
                        "dimension": "ai_tells",
                        "layer": "L2",
                        "severity": "P2",
                        "status": "active",
                        "version": "1.0.0",
                        "requires_llm": False,
                        "fixtures": {"positive": ["a"], "negative": ["b"]},
                        "false_positive_note": "n",
                        "docs_url": "u",
                    }
                ],
                "legacy_patterns": {"old": "DH-AI-SYN-999"},
            }
        )


@pytest.mark.parametrize("rule_id", sorted(rule.id for rule in load_registry().rules.values()))
def test_rule_fixtures_exist_and_scan_rules_trigger(rule_id: str):
    rule = load_registry().rules[rule_id]
    for kind in ("positive", "negative"):
        assert rule.fixtures[kind], (rule_id, kind)
        for rel in rule.fixtures[kind]:
            assert (ROOT / rel).is_file(), rel

    if rule.dimension == "fact_fidelity" or not rule.fixtures["positive"][0].startswith(
        "packages/doc-harness-audit/tests/fixtures/rules/"
    ):
        return
    positive = RULE_FIXTURES / f"{rule_id.lower()}-pos.md"
    negative = RULE_FIXTURES / f"{rule_id.lower()}-neg.md"
    if rule.dimension == "genre":
        positive_ids = {issue["rule_id"] for issue in audit(positive)["issues"]}
        negative_ids = {issue["rule_id"] for issue in audit(negative)["issues"]}
    else:
        positive_ids = {load_registry().resolve_hit(hit).rule_id for hit in analyze(positive)["pattern_hits"]}
        negative_ids = {load_registry().resolve_hit(hit).rule_id for hit in analyze(negative)["pattern_hits"]}
    assert rule_id in positive_ids
    assert rule_id not in negative_ids
