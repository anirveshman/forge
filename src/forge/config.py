"""Settings loaded from environment variables and the `.env` file.

Why a settings class instead of `os.environ[...]` scattered around the code:
- every setting the app uses is listed in one place, with a type and a default;
- values are validated once, at startup, so a typo fails immediately and loudly;
- tests can build a `Settings(...)` object directly, without touching the real environment.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Provider credentials. None means "not configured"; using that provider then fails fast.
    openrouter_api_key: str | None = None
    gemini_api_key: str | None = None
    groq_api_key: str | None = None

    # Ollama needs no key. Override if Ollama runs somewhere else (e.g. in Docker on day 20).
    ollama_base_url: str = "http://localhost:11434/v1"

    # Reliability knobs for LLMClient.
    llm_timeout_s: float = 120.0
    llm_max_retries: int = 3
    llm_backoff_base_s: float = 1.0

    # Where every LLM call is logged.
    llm_log_path: Path = Path("data/llm_calls.sqlite")


@lru_cache
def get_settings() -> Settings:
    """The app-wide settings, read once."""
    return Settings()
