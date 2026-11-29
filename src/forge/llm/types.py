"""Data types shared by everything that talks to a model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Completion:
    """One finished model call, in a provider-neutral shape.

    Every agent in Forge receives this, never a raw provider response, so swapping
    providers never ripples through the codebase.
    """

    text: str
    provider: str  # e.g. "ollama"
    model: str  # the provider's own model name, e.g. "qwen2.5:3b"
    input_tokens: int
    output_tokens: int
    latency_ms: float  # wall-clock time for the whole call, including retries
    attempts: int  # 1 if the first try worked
    finish_reason: str | None = None  # "stop", "length", "tool_calls", ...
    ttft_ms: float | None = None  # time to first token; only set for streaming calls (stretch goal)


class LLMError(Exception):
    """A model call failed and retrying will not help (bad request, bad key, unknown model)."""


class LLMRetryExhaustedError(LLMError):
    """A model call kept failing with retryable errors until we ran out of attempts."""


class ProviderNotConfiguredError(LLMError):
    """The model's provider needs an API key that is not set."""
