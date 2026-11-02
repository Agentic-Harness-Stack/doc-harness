from __future__ import annotations

from pathlib import Path

from scripts.check_privacy import public_release_findings
from scripts.check_schema_compat import walk
from scripts.perf_gate import TARGET_CHARS, build_document


def errors(old: dict, new: dict) -> list[str]:
    found: list[str] = []
    walk(old, new, "#", found)
    return found


def test_schema_compat_detects_property_removal():
    old = {"properties": {"a": {"type": "string"}, "b": {"type": "string"}}}
    assert any("properties/b" in error for error in errors(old, {"properties": {"a": {"type": "string"}}}))


def test_schema_compat_detects_property_retype_and_ref_change():
    old = {"properties": {"a": {"$ref": "#/$defs/A"}}}
    assert errors(old, {"properties": {"a": {"$ref": "#/$defs/B"}}})
    assert errors({"properties": {"a": {"type": "string"}}}, {"properties": {"a": {"type": "integer"}}})


def test_schema_compat_detects_array_item_ref_change_and_inline_item_removal():
    old = {"properties": {"items": {"type": "array", "items": {"$ref": "#/$defs/A"}}}}
    new = {"properties": {"items": {"type": "array", "items": {"$ref": "#/$defs/B"}}}}
    assert errors(old, new)

    old_inline = {"properties": {"items": {"type": "array", "items": {"properties": {"x": {"type": "string"}}}}}}
    new_inline = {"properties": {"items": {"type": "array", "items": {"properties": {}}}}}
    assert any("items/properties/x" in error for error in errors(old_inline, new_inline))


def test_schema_compat_detects_enum_narrowing_and_new_required():
    assert errors({"enum": ["a", "b"]}, {"enum": ["a"]})
    assert any("newly required" in error for error in errors({"required": ["a"]}, {"required": ["a", "b"]}))


def test_schema_compat_detects_defs_removal_and_variant_change():
    assert errors({"$defs": {"A": {"type": "object"}}}, {"$defs": {}})
    assert errors({"anyOf": [{"type": "string"}]}, {"anyOf": [{"type": "string"}, {"type": "integer"}]})


def test_public_license_gate_reads_notice(tmp_path: Path):
    notice = tmp_path / "packages/doc-harness-audit/src/doc_harness/audit/_vendor/tech_deai/NOTICE.md"
    notice.parent.mkdir(parents=True)
    notice.write_text("license-pending\n", encoding="utf-8")
    assert public_release_findings(tmp_path)

    notice.write_text("Apache-2.0\n", encoding="utf-8")
    assert public_release_findings(tmp_path) == []


def test_perf_fixture_reaches_target_size():
    document = build_document()
    assert len(document) >= TARGET_CHARS
    assert "## 第1节" in document
