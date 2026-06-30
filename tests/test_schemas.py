import json

import pytest

from schemas import TriageResult, extract_json, parse_triage


def test_normalizes_casing_and_spaces():
    r = parse_triage(json.dumps({
        "category": "Bug", "priority": "High",
        "summary": "x", "suggested_reply": "y", "confidence": 0.9, "escalate": False,
    }))
    assert r.category == "bug"
    assert r.priority == "high"


def test_feature_request_with_space():
    r = TriageResult(category="Feature Request", priority="low",
                     summary="s", suggested_reply="r", confidence=0.5, escalate=False)
    assert r.category == "feature_request"


def test_extract_json_from_code_fence():
    raw = "```json\n{\"category\":\"billing\",\"priority\":\"low\"}\n```"
    assert extract_json(raw)["category"] == "billing"


def test_extract_json_with_surrounding_prose():
    raw = "Sure! Here you go: {\"category\":\"other\",\"priority\":\"low\"} hope that helps"
    assert extract_json(raw)["priority"] == "low"


def test_invalid_category_raises():
    with pytest.raises(ValueError):
        parse_triage(json.dumps({
            "category": "nonsense", "priority": "low",
            "summary": "s", "suggested_reply": "r", "confidence": 0.5, "escalate": False,
        }))


def test_confidence_out_of_range_raises():
    with pytest.raises(ValueError):
        parse_triage(json.dumps({
            "category": "bug", "priority": "low",
            "summary": "s", "suggested_reply": "r", "confidence": 9, "escalate": False,
        }))
