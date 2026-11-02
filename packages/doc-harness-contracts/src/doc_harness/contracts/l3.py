"""L3 proposal contract."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class L3Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    issue_id: str
    section: str
    action: Literal["delete", "replace", "restructure", "mark_needs_author"]
    reason: str
    steelman: str
    proposal: str
    counterargument: str = ""
    facts_to_preserve: list[str] = Field(default_factory=list)
    needs_signoff: bool = True
    signoff_by: str | None = None
