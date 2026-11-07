"""Signed apply records for a verified rewrite draft."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SignoffDecision = Literal["approved", "rejected"]
ApplyMode = Literal["copy", "in_place"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SignoffRecord(_Strict):
    signoff_id: str
    principal: str
    decision: SignoffDecision
    draft_sha256: str
    candidate_sha256: str = ""
    source_sha256: str = ""
    verification_sha256: str = ""
    scope: list[str] = Field(default_factory=list)
    signed_at: str = ""
    expires_at: str = ""
    rationale: str = ""
    algorithm: str = "hmac-sha256"
    key_id: str = "default"
    signature: str = ""


class ApplyRecord(_Strict):
    record_id: str
    source_path: str
    output_path: str
    source_sha256: str
    draft_sha256: str
    candidate_sha256: str = ""
    mode: ApplyMode
    applied_unit_ids: list[str] = Field(default_factory=list)
    signoff_id: str
    backup_path: str = ""
    applied_at: str = ""


class ApplyResult(_Strict):
    schema_version: str = "1.0.0"
    record: ApplyRecord
    source_byte_unchanged: bool
    output_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ApplyResult:
        return cls.model_validate(data)
