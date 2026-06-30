"""Triage output schema + tolerant parsing/normalization.

The LLM is treated as an unreliable dependency: its output may be wrapped in code
fences, mis-cased, or contain extra prose. We extract the JSON object, normalize
enum casing, and validate with pydantic. Invalid output raises so the caller can
retry or fall back.
"""
from __future__ import annotations

import json
import re

from pydantic import BaseModel, Field, ValidationError, field_validator

CATEGORIES = {"billing", "bug", "feature_request", "account", "security", "other"}
PRIORITIES = {"low", "medium", "high", "urgent"}

_JSON_OBJ_RE = re.compile(r"\{.*\}", re.DOTALL)


class TriageResult(BaseModel):
    id: str | None = None
    category: str
    priority: str
    summary: str = Field(min_length=1)
    suggested_reply: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    escalate: bool

    @field_validator("category")
    @classmethod
    def _cat(cls, v):
        v = str(v).strip().lower().replace(" ", "_")
        if v not in CATEGORIES:
            raise ValueError(f"invalid category: {v!r}")
        return v

    @field_validator("priority")
    @classmethod
    def _pri(cls, v):
        v = str(v).strip().lower()
        if v not in PRIORITIES:
            raise ValueError(f"invalid priority: {v!r}")
        return v


def extract_json(raw: str) -> dict:
    """Pull the first JSON object out of a possibly-noisy model response."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = re.sub(r"^json", "", raw, flags=re.IGNORECASE).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = _JSON_OBJ_RE.search(raw)
        if not m:
            raise
        return json.loads(m.group(0))


def parse_triage(raw: str, ticket_id: str | None = None) -> TriageResult:
    data = extract_json(raw)
    if ticket_id and not data.get("id"):
        data["id"] = ticket_id
    try:
        return TriageResult(**data)
    except ValidationError as exc:
        raise ValueError(f"schema validation failed: {exc}") from exc
