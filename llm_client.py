"""Thin, provider-agnostic LLM client over an OpenAI-compatible endpoint.

Reads connection details from the environment so the exact same code runs against
a local Ollama model, a hosted provider, or the evaluator's deterministic mock --
only LLM_BASE_URL / LLM_MODEL / LLM_API_KEY change. No SDK dependency: we keep the
surface tiny and explicit (stdlib urllib) which is easy to reason about and test.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    """Raised when the LLM endpoint is unreachable or returns an error status."""


class LLMClient:
    def __init__(self, base_url=None, model=None, api_key=None, timeout=60):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")).rstrip("/")
        self.model = model or os.environ.get("LLM_MODEL", "llama3.2:3b")
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "ollama")
        self.timeout = timeout

    def chat(self, messages, temperature: float = 0.0, seed: int = 42) -> str:
        """Return the assistant message content for a chat-completions request."""
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "seed": seed,
            # Ask for JSON; we still validate defensively because models lie.
            "response_format": {"type": "json_object"},
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"Unexpected LLM response shape: {data!r}") from exc
