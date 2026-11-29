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

import time
from collections.abc import Callable

import httpx

from forge.config import Settings, get_settings
from forge.llm.calllog import CallLog
from forge.llm.types import Completion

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
        raise NotImplementedError("Day 1: build the client (see the module docstring)")

    def complete(
        self,
        messages: list[Message],
        model: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Completion:
        """Send a chat to `model` ("provider/model-name") and return the finished reply."""
        raise NotImplementedError("Day 1: implement complete()")
