"""Which providers Forge can call, and how to reach each one.

All of them speak the OpenAI chat-completions wire format, so one client works for all;
only the base URL and the API key differ.

A model is named as "<provider>/<model>", for example:
    ollama/qwen2.5:3b
    openrouter/meta-llama/llama-3.3-70b-instruct:free
    gemini/gemini-2.5-flash
Everything after the first "/" is passed to the provider unchanged.
"""

from dataclasses import dataclass

from forge.config import Settings


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    api_key: str | None  # None = not configured
    needs_key: bool = True


def get_providers(settings: Settings) -> dict[str, Provider]:
    return {
        "ollama": Provider(
            name="ollama",
            base_url=settings.ollama_base_url,
            api_key="ollama",  # Ollama ignores the key, but the SDK requires a non-empty one
            needs_key=False,
        ),
        "openrouter": Provider(
            name="openrouter",
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
        ),
        "gemini": Provider(
            name="gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            api_key=settings.gemini_api_key,
        ),
        "groq": Provider(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.groq_api_key,
        ),
    }


def parse_model_ref(ref: str) -> tuple[str, str]:
    """Split "provider/model" into its two parts.

    >>> parse_model_ref("openrouter/meta-llama/llama-3.3-70b-instruct:free")
    ('openrouter', 'meta-llama/llama-3.3-70b-instruct:free')
    """
    provider, sep, model = ref.partition("/")
    if not sep or not provider or not model:
        raise ValueError(f"Model must look like 'provider/model', got {ref!r}")
    return provider, model
