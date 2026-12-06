"""LLMClient: the one door every Forge agent uses to talk to any model.

YOUR DAY 1 TASK. The spec is tests/test_llm_client.py; make every test there pass.

Why this layer exists (see the Day 1 lesson, section 5): agents should never know which
provider they are talking to, never handle retries themselves, and never forget to log.
Putting all of that here means later features (routing on day 10, tracing on day 15,
budgets on day 11) plug into one place instead of every agent.

Suggested order of work, one test at a time:

1. __init__: store the settings, build the providers with `get_providers`, store
   `http_client`, `sleep` and a `CallLog` (create one at `settings.llm_log_path` if none given).

2. A helper that returns an `openai.OpenAI` client for a provider name:
   - unknown provider        -> raise LLMError
   - provider needs a key but has none -> raise ProviderNotConfiguredError (before any request!)
   - build `OpenAI(base_url=..., api_key=..., timeout=..., http_client=self.http_client,
     max_retries=0)` and cache it per provider so you don't rebuild it on every call.
   Question to answer in your ADR: why `max_retries=0`? (The SDK retries by default. What goes
   wrong if both the SDK and your code retry, and whose retry policy should win?)

3. complete():
   - split the model ref with `parse_model_ref`
   - call `client.chat.completions.create(model=..., messages=..., **params)`, adding
     temperature / max_tokens only if the caller passed them
   - turn the response into a `Completion` (text, tokens from `response.usage`, finish_reason)
   - measure latency with `time.perf_counter()` around the whole thing, retries included

4. Retries. Retry these, which are transient:
       openai.RateLimitError (429), openai.InternalServerError (5xx),
       openai.APITimeoutError, openai.APIConnectionError
   Do NOT retry other `openai.APIStatusError`s (400, 401, 404...): wrap them in LLMError.
   Wait `llm_backoff_base_s * 2 ** (attempt - 1)` seconds between tries using `self.sleep`
   (never `time.sleep` directly: the tests replace it so they run instantly).
   After `llm_max_retries` retries, raise LLMRetryExhaustedError. Use `raise ... from err`
   so the original error stays visible in the traceback.

5. Logging: record every call in `self.call_log`, success or failure, exactly once.

Stretch goals once the tests pass (no tests for these; try them on real models):
- Add `stream()` that yields text chunks and records time to first token (`ttft_ms`).
- Add jitter to the backoff (a random extra 0 to 25%). Why do big systems need jitter?
- Respect a `Retry-After` header on 429s when the provider sends one.
"""

import random
import time
from collections.abc import Callable

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

from forge.config import Settings, get_settings
from forge.llm.calllog import CallLog
from forge.llm.providers import get_providers, parse_model_ref
from forge.llm.types import (
    Completion,
    LLMError,
    LLMRetryExhaustedError,
    ProviderNotConfiguredError,
)

Message = dict[str, str]


class LLMClient:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        http_client: httpx.Client | None = None,
        call_log: CallLog | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.settings = settings or get_settings()
        self.providers = get_providers(self.settings)

        # Only close the HTTP client in close() if we created it; a caller's client is theirs.
        self._owns_http_client = http_client is None
        self.http_client = http_client or httpx.Client()
        self.sleep = sleep

        self.call_log = call_log or CallLog(self.settings.llm_log_path)

        self._clients: dict[str, OpenAI] = {}

    def close(self) -> None:
        """Release pooled HTTP connections. Safe to call more than once."""
        if self._owns_http_client:
            self.http_client.close()

    def __enter__(self) -> "LLMClient":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _get_client(self, provider_name: str) -> OpenAI:
        provider = self.providers.get(provider_name)

        if provider is None:
            raise LLMError(f"Unknown provider: {provider_name}")

        if provider.needs_key and not provider.api_key:
            raise ProviderNotConfiguredError(
                f"API key for provider '{provider_name}' is not configured"
            )

        if provider_name not in self._clients:
            self._clients[provider_name] = OpenAI(
                base_url=provider.base_url,
                api_key=provider.api_key,
                timeout=self.settings.llm_timeout_s,
                http_client=self.http_client,
                max_retries=0,
            )

        return self._clients[provider_name]

    def complete(
        self,
        messages: list[Message],
        model: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Completion:
        """Send a chat to `model` ("provider/model-name") and return the finished reply."""

        provider_name, model_name = parse_model_ref(model)
        client = self._get_client(provider_name)

        params = {}

        if temperature is not None:
            params["temperature"] = temperature

        if max_tokens is not None:
            params["max_tokens"] = max_tokens

        start = time.perf_counter()

        attempts = 0
        input_tokens = 0
        output_tokens = 0

        try:
            for attempt in range(1, self.settings.llm_max_retries + 2):
                attempts = attempt

                try:
                    response = client.chat.completions.create(
                        model=model_name,
                        messages=messages,
                        **params,
                    )
                    break

                except (
                    RateLimitError,
                    InternalServerError,
                    APITimeoutError,
                    APIConnectionError,
                ) as err:
                    if attempt > self.settings.llm_max_retries:
                        # Keep the root cause in the message: the call log stores str(err),
                        # and "503 overloaded" is what you need when debugging from logs.
                        raise LLMRetryExhaustedError(
                            f"Request failed after {attempt} attempts: {type(err).__name__}: {err}"
                        ) from err

                    base_delay = self.settings.llm_backoff_base_s * (2 ** (attempt - 1))

                    jitter = random.uniform(0, base_delay * 0.25)
                    delay = base_delay + jitter

                    self.sleep(delay)

                except APIStatusError as err:
                    raise LLMError(f"Provider returned HTTP {err.status_code}: {err}") from err

            latency_ms = (time.perf_counter() - start) * 1000

            # Some providers (and some free OpenRouter models) omit `usage` entirely.
            usage = response.usage
            input_tokens = (usage.prompt_tokens or 0) if usage else 0
            output_tokens = (usage.completion_tokens or 0) if usage else 0

            completion = Completion(
                text=response.choices[0].message.content or "",
                provider=provider_name,
                model=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                attempts=attempts,
                finish_reason=response.choices[0].finish_reason,
            )

            self.call_log.record(
                provider=provider_name,
                model=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                attempts=attempts,
                ok=True,
                error=None,
            )

            return completion

        except Exception as err:
            latency_ms = (time.perf_counter() - start) * 1000

            self.call_log.record(
                provider=provider_name,
                model=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                attempts=attempts,
                ok=False,
                error=str(err),
            )

            raise
