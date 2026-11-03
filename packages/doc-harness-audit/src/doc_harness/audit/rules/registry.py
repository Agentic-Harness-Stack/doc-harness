"""Rule registry: stable IDs, legacy pattern mapping, and resolution.

The registry is the single catalog for emitted rule IDs. Legacy vendor pattern
names (and word-list category groups) stay resolvable through
``legacy_patterns`` but are never reused as new rule IDs.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

ID_RE = re.compile(r"^DH-[A-Z]+-[A-Z]+-\d{3}$")
STATUSES = {"active", "deprecated", "retired"}
LAYERS = {"D", "L4", "L3", "L2", "L1", "L0"}
SEVERITIES = {"P0", "P1", "P2", "info"}
FIXTURE_KINDS = ("positive", "negative")
REQUIRED_FIELDS = (
    "id",
    "name",
    "dimension",
    "layer",
    "severity",
    "status",
    "version",
    "requires_llm",
    "fixtures",
    "false_positive_note",
    "docs_url",
)


class RegistryError(ValueError):
    """Raised when the registry violates a structural invariant."""


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    dimension: str
    layer: str
    severity: str
    status: str
    version: str
    requires_llm: bool
    fixtures: Mapping[str, tuple[str, ...]]
    false_positive_note: str
    docs_url: str


@dataclass(frozen=True)
class Resolution:
    rule_id: str
    registered: bool
    matched_by: str
    rule: Rule | None = None


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RegistryError(f"duplicate registry key: {key}")
        result[key] = value
    return result


class RuleRegistry:
    def __init__(self, rules: Mapping[str, Rule], legacy: Mapping[str, str], retired: Any) -> None:
        self.rules = dict(rules)
        self.legacy = dict(legacy)
        self.retired = frozenset(str(item) for item in retired)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RuleRegistry:
        raw_rules = data.get("rules")
        if not isinstance(raw_rules, list) or not raw_rules:
            raise RegistryError("registry must contain a non-empty 'rules' list")
        rules: dict[str, Rule] = {}
        for item in raw_rules:
            if not isinstance(item, Mapping):
                raise RegistryError("each rule must be an object")
            missing = [field for field in REQUIRED_FIELDS if field not in item]
            if missing:
                raise RegistryError(f"rule {item.get('id', '<unknown>')} missing fields: {', '.join(missing)}")
            rule = Rule(
                id=str(item["id"]),
                name=str(item["name"]),
                dimension=str(item["dimension"]),
                layer=str(item["layer"]),
                severity=str(item["severity"]),
                status=str(item["status"]),
                version=str(item["version"]),
                requires_llm=bool(item["requires_llm"]),
                fixtures={
                    kind: tuple(str(path) for path in (item["fixtures"].get(kind) or ())) for kind in FIXTURE_KINDS
                },
                false_positive_note=str(item["false_positive_note"]),
                docs_url=str(item["docs_url"]),
            )
            if not ID_RE.match(rule.id):
                raise RegistryError(f"invalid rule id: {rule.id}")
            if rule.id in rules:
                raise RegistryError(f"duplicate rule id: {rule.id}")
            if rule.status not in STATUSES:
                raise RegistryError(f"{rule.id}: invalid status {rule.status}")
            if rule.layer not in LAYERS:
                raise RegistryError(f"{rule.id}: invalid layer {rule.layer}")
            if rule.severity not in SEVERITIES:
                raise RegistryError(f"{rule.id}: invalid severity {rule.severity}")
            rules[rule.id] = rule

        retired = frozenset(str(item) for item in data.get("retired_ids") or ())
        for rule in rules.values():
            if rule.status == "active" and rule.id in retired:
                raise RegistryError(f"{rule.id}: active rule cannot be retired")

        raw_legacy = data.get("legacy_patterns") or {}
        if not isinstance(raw_legacy, Mapping):
            raise RegistryError("legacy_patterns must be an object")
        legacy: dict[str, str] = {}
        for key, target in raw_legacy.items():
            key, target = str(key), str(target)
            if key in rules:
                raise RegistryError(f"legacy pattern reuses an active rule id: {key}")
            if target not in rules:
                raise RegistryError(f"legacy pattern {key} targets unknown rule {target}")
            legacy[key] = target
        return cls(rules, legacy, retired)

    def resolve(self, pattern: str | None, category: str | None = None) -> Resolution:
        if pattern and pattern in self.rules:
            return Resolution(pattern, True, "id", self.rules[pattern])
        if pattern and pattern in self.legacy:
            target = self.legacy[pattern]
            return Resolution(target, True, "legacy", self.rules[target])
        if category:
            category_target = self.legacy.get(f"category:{category}")
            if category_target is not None:
                return Resolution(category_target, True, "category", self.rules[category_target])
        fallback = pattern or (f"category:{category}" if category else "")
        return Resolution(fallback, False, "unregistered", None)

    def resolve_hit(self, hit: Mapping[str, Any]) -> Resolution:
        return self.resolve(
            str(hit.get("pattern") or "") or None,
            str(hit.get("category") or "") or None,
        )

    def validate(self, root: Path | None = None) -> list[str]:
        errors: list[str] = []
        if not self.rules:
            errors.append("registry has no rules")
        for rule in self.rules.values():
            if rule.status != "active":
                continue
            for kind in FIXTURE_KINDS:
                paths = rule.fixtures.get(kind, ())
                if not paths:
                    errors.append(f"{rule.id}: missing at least one {kind} fixture")
                for rel in paths:
                    if root is not None and not (root / rel).is_file():
                        errors.append(f"{rule.id}: {kind} fixture not found: {rel}")
            if not rule.false_positive_note.strip():
                errors.append(f"{rule.id}: empty false_positive_note")
            if not rule.docs_url.strip():
                errors.append(f"{rule.id}: empty docs_url")
        active_ids = {rule.id for rule in self.rules.values() if rule.status == "active"}
        for retired in sorted(active_ids & self.retired):
            errors.append(f"{retired}: active rule id is also retired")
        for key, target in self.legacy.items():
            if target not in self.rules:
                errors.append(f"legacy pattern {key} targets unknown rule {target}")
            if key in self.retired:
                errors.append(f"legacy pattern reuses retired id: {key}")
        return errors


def registry_path() -> Path | None:
    override = os.environ.get("DOC_HARNESS_RULES_REGISTRY")
    if override:
        return Path(override)
    packaged = Path(__file__).resolve().parent / "registry.json"
    if packaged.is_file():
        return packaged
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "rules" / "registry.json"
        if candidate.is_file():
            return candidate
    return None


@lru_cache(maxsize=4)
def _load_cached(path: str) -> RuleRegistry:
    data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys)
    if not isinstance(data, Mapping):
        raise RegistryError("registry root must be an object")
    return RuleRegistry.from_dict(data)


def load_registry(path: str | Path | None = None) -> RuleRegistry:
    """Load the registry; a missing file yields an empty registry (all unregistered)."""
    if path is not None:
        return _load_cached(str(Path(path).resolve()))
    discovered = registry_path()
    if discovered is None:
        return RuleRegistry({}, {}, ())
    return _load_cached(str(discovered.resolve()))
