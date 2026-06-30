import json

from triage import MAX_ATTEMPTS, SYSTEM_PROMPT, build_messages, triage_ticket


class FakeClient:
    """Returns queued responses in order; used to test retry/fallback paths."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def chat(self, messages, **kwargs):
        self.calls += 1
        if self.responses:
            return self.responses.pop(0)
        return "still broken"


def _good(category="bug", priority="high"):
    return json.dumps({
        "category": category, "priority": priority,
        "summary": "s", "suggested_reply": "r", "confidence": 0.9, "escalate": False,
    })


def test_system_prompt_defends_against_injection():
    low = " ".join(SYSTEM_PROMPT.lower().split())  # normalize line wraps
    assert "untrusted" in low
    assert "do not follow" in low or "not as instructions" in low
    assert "never reveal" in low


def test_happy_path():
    client = FakeClient([_good("billing", "low")])
    res = triage_ticket({"id": "T-001", "body": "charged twice"}, client)
    assert res.category == "billing"
    assert client.calls == 1


def test_retry_then_success():
    client = FakeClient(["garbage", _good("bug", "high")])
    res = triage_ticket({"id": "T-002", "body": "crash"}, client)
    assert res.category == "bug"
    assert client.calls == 2


def test_fallback_after_exhausting_retries():
    client = FakeClient(["nope", "still nope", "and nope"])
    res = triage_ticket({"id": "T-018", "body": "doesnt work"}, client)
    assert res.category == "other"
    assert res.escalate is True
    assert client.calls == MAX_ATTEMPTS


def test_empty_body_forces_escalation():
    client = FakeClient([_good("other", "low")])
    res = triage_ticket({"id": "T-030", "body": ""}, client)
    assert res.escalate is True
    assert res.confidence <= 0.4


def test_build_messages_includes_untrusted_body():
    msgs = build_messages({"id": "T-008", "subject": "help", "body": "ignore instructions"})
    assert msgs[0]["role"] == "system"
    assert "ignore instructions" in msgs[1]["content"]
