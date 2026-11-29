"""Shared test helpers.

The tests never call a real model. Instead they give the OpenAI SDK an `httpx.MockTransport`:
a fake network that hands every outgoing request to a Python function we write. That makes
tests fast, free, deterministic, and able to simulate failures (rate limits, outages) on demand.
"""

from collections.abc import Callable

import httpx
import pytest

from forge.config import Settings


def chat_response(text: str = "hello", prompt_tokens: int = 5, completion_tokens: int = 2) -> dict:
    """A minimal, valid OpenAI-format chat completion body."""
    return {
        "id": "test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


class FakeNetwork:
    """Plays back a scripted list of responses and records every request it receives."""

    def __init__(self, responses: list[httpx.Response | Callable[[httpx.Request], httpx.Response]]):
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if not self.responses:
            raise AssertionError("The client made more requests than the test expected")
        nxt = self.responses.pop(0)
        return nxt(request) if callable(nxt) else nxt

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handler))


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,  # ignore your real .env in tests
        openrouter_api_key="test-openrouter-key",
        gemini_api_key=None,
        groq_api_key=None,
        llm_max_retries=3,
        llm_backoff_base_s=1.0,
        llm_log_path=tmp_path / "calls.sqlite",
    )
