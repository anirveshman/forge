import pytest

from forge.llm.providers import get_providers, parse_model_ref


def test_parse_model_ref_splits_on_first_slash():
    assert parse_model_ref("ollama/qwen2.5:3b") == ("ollama", "qwen2.5:3b")
    assert parse_model_ref("openrouter/meta-llama/llama-3.3-70b-instruct:free") == (
        "openrouter",
        "meta-llama/llama-3.3-70b-instruct:free",
    )


@pytest.mark.parametrize("bad", ["qwen2.5:3b", "/model", "ollama/", ""])
def test_parse_model_ref_rejects_malformed(bad):
    with pytest.raises(ValueError):
        parse_model_ref(bad)


def test_ollama_needs_no_key(settings):
    providers = get_providers(settings)
    assert providers["ollama"].needs_key is False
    assert providers["openrouter"].api_key == "test-openrouter-key"
    assert providers["gemini"].api_key is None
