"""The specification for LLMClient. Your Day 1 task is to make every test here pass.

Read each test as a requirement: its name says what must be true, its body shows exactly how.
Remove the `pytestmark = pytest.mark.skip(...)` line below when you start, then run:

    uv run pytest tests/test_llm_client.py -x

`-x` stops at the first failure, so you can work through them one at a time.
"""

import json

import httpx
import pytest

from forge.llm.calllog import CallLog
from forge.llm.client import LLMClient
from forge.llm.types import LLMError, LLMRetryExhaustedError, ProviderNotConfiguredError
from tests.conftest import FakeNetwork, chat_response

MESSAGES = [{"role": "user", "content": "Say hello"}]


def make_client(settings, network: FakeNetwork, sleeps: list[float] | None = None) -> LLMClient:
    recorded = sleeps if sleeps is not None else []
    return LLMClient(
        settings,
        http_client=network.client(),
        sleep=recorded.append,  # record backoff delays instead of really sleeping
    )


# --- 1. The happy path -----------------------------------------------------------------------


def test_returns_text_and_token_usage(settings):
    net = FakeNetwork([httpx.Response(200, json=chat_response("hi there", 12, 3))])
    result = make_client(settings, net).complete(MESSAGES, "ollama/qwen2.5:3b")

    assert result.text == "hi there"
    assert result.input_tokens == 12
    assert result.output_tokens == 3
    assert result.finish_reason == "stop"
    assert result.provider == "ollama"
    assert result.model == "qwen2.5:3b"
    assert result.attempts == 1
    assert result.latency_ms >= 0


def test_routes_each_provider_to_its_base_url(settings):
    net = FakeNetwork(
        [httpx.Response(200, json=chat_response()), httpx.Response(200, json=chat_response())]
    )
    client = make_client(settings, net)
    client.complete(MESSAGES, "ollama/qwen2.5:3b")
    client.complete(MESSAGES, "openrouter/meta-llama/llama-3.3-70b-instruct:free")

    ollama_req, openrouter_req = net.requests
    assert str(ollama_req.url) == "http://localhost:11434/v1/chat/completions"
    assert str(openrouter_req.url) == "https://openrouter.ai/api/v1/chat/completions"
    # The provider prefix is stripped; the provider sees only its own model name.
    assert json.loads(openrouter_req.content)["model"] == "meta-llama/llama-3.3-70b-instruct:free"
    assert openrouter_req.headers["authorization"] == "Bearer test-openrouter-key"


def test_passes_sampling_parameters_only_when_given(settings):
    net = FakeNetwork(
        [httpx.Response(200, json=chat_response()), httpx.Response(200, json=chat_response())]
    )
    client = make_client(settings, net)
    client.complete(MESSAGES, "ollama/qwen2.5:3b", temperature=0.2, max_tokens=50)
    client.complete(MESSAGES, "ollama/qwen2.5:3b")

    with_params, without_params = (json.loads(r.content) for r in net.requests)
    assert with_params["temperature"] == 0.2
    assert with_params["max_tokens"] == 50
    assert "temperature" not in without_params  # let the provider use its own default
    assert "max_tokens" not in without_params


@pytest.mark.skip(reason="Day 2: remove this line, then add `response_format` to complete()")
def test_passes_response_format_only_when_given(settings):
    """Day 2. Structured output: pass the caller's response_format through unchanged."""
    net = FakeNetwork(
        [httpx.Response(200, json=chat_response()), httpx.Response(200, json=chat_response())]
    )
    client = make_client(settings, net)
    client.complete(MESSAGES, "ollama/qwen2.5:3b", response_format={"type": "json_object"})
    client.complete(MESSAGES, "ollama/qwen2.5:3b")

    with_format, without_format = (json.loads(r.content) for r in net.requests)
    assert with_format["response_format"] == {"type": "json_object"}
    assert "response_format" not in without_format


# --- 2. Configuration errors fail fast -------------------------------------------------------


def test_missing_api_key_fails_before_any_request(settings):
    net = FakeNetwork([])
    with pytest.raises(ProviderNotConfiguredError):
        make_client(settings, net).complete(MESSAGES, "gemini/gemini-2.5-flash")
    assert net.requests == []


def test_unknown_provider_is_an_error(settings):
    with pytest.raises(LLMError):
        make_client(settings, FakeNetwork([])).complete(MESSAGES, "nope/some-model")


# --- 3. Retries: transient failures are retried with exponential backoff ----------------------


def test_retries_rate_limit_then_succeeds(settings):
    sleeps: list[float] = []
    net = FakeNetwork(
        [
            httpx.Response(429, json={"error": {"message": "slow down"}}),
            httpx.Response(503, json={"error": {"message": "overloaded"}}),
            httpx.Response(200, json=chat_response("finally")),
        ]
    )
    result = make_client(settings, net, sleeps).complete(MESSAGES, "ollama/qwen2.5:3b")

    assert result.text == "finally"
    assert result.attempts == 3
    assert len(net.requests) == 3
    # Exponential backoff: base * 2**(attempt - 1) -> 1s, then 2s.
    assert len(sleeps) == 2
    assert 1.0 <= sleeps[0] <= 1.25
    assert 2.0 <= sleeps[1] <= 2.5


def test_gives_up_after_max_retries(settings):
    sleeps: list[float] = []
    net = FakeNetwork([httpx.Response(429, json={"error": {"message": "no"}})] * 4)
    with pytest.raises(LLMRetryExhaustedError):
        make_client(settings, net, sleeps).complete(MESSAGES, "ollama/qwen2.5:3b")

    assert len(net.requests) == 4  # 1 try + 3 retries
    assert len(sleeps) == 3
    assert 1.0 <= sleeps[0] <= 1.25
    assert 2.0 <= sleeps[1] <= 2.5
    assert 4.0 <= sleeps[2] <= 5.0


def test_does_not_retry_client_errors(settings):
    """A 400 means our request is wrong; sending it again cannot help."""
    net = FakeNetwork([httpx.Response(400, json={"error": {"message": "bad model"}})])
    with pytest.raises(LLMError) as exc:
        make_client(settings, net).complete(MESSAGES, "ollama/qwen2.5:3b")

    assert not isinstance(exc.value, LLMRetryExhaustedError)
    assert len(net.requests) == 1


def test_retries_connection_errors(settings):
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    net = FakeNetwork([refuse, httpx.Response(200, json=chat_response())])
    result = make_client(settings, net).complete(MESSAGES, "ollama/qwen2.5:3b")
    assert result.attempts == 2


# --- 4. Every call is logged, successful or not ----------------------------------------------


def test_logs_successful_and_failed_calls(settings):
    net = FakeNetwork(
        [
            httpx.Response(200, json=chat_response("ok", 7, 4)),
            httpx.Response(400, json={"error": {"message": "bad"}}),
        ]
    )
    client = make_client(settings, net)
    client.complete(MESSAGES, "ollama/qwen2.5:3b")
    with pytest.raises(LLMError):
        client.complete(MESSAGES, "ollama/qwen2.5:3b")

    failed, succeeded = CallLog(settings.llm_log_path).recent(limit=2)  # newest first
    assert succeeded["ok"] is True
    assert succeeded["input_tokens"] == 7
    assert succeeded["output_tokens"] == 4
    assert succeeded["provider"] == "ollama"
    assert succeeded["model"] == "qwen2.5:3b"
    assert failed["ok"] is False
    assert failed["error"]


# --- 5. Day 1 follow-ups -----------------------------------------------------------------------


def test_missing_usage_counts_as_zero_tokens(settings):
    """Some providers omit `usage`; that must not turn a good reply into an error."""
    body = chat_response("hi")
    del body["usage"]
    net = FakeNetwork([httpx.Response(200, json=body)])
    result = make_client(settings, net).complete(MESSAGES, "ollama/qwen2.5:3b")
    assert result.text == "hi"
    assert (result.input_tokens, result.output_tokens) == (0, 0)


def test_exhausted_error_keeps_the_root_cause(settings):
    net = FakeNetwork([httpx.Response(503, json={"error": {"message": "model overloaded"}})] * 4)
    with pytest.raises(LLMRetryExhaustedError) as exc:
        make_client(settings, net).complete(MESSAGES, "ollama/qwen2.5:3b")
    assert "model overloaded" in str(exc.value)
    (row,) = CallLog(settings.llm_log_path).recent(limit=1)
    assert "model overloaded" in row["error"]


def test_context_manager_closes_its_own_http_client(settings):
    with LLMClient(settings) as client:
        http = client.http_client
    assert http.is_closed


def test_close_leaves_a_callers_http_client_open(settings):
    net = FakeNetwork([])
    http = net.client()
    LLMClient(settings, http_client=http).close()
    assert not http.is_closed
