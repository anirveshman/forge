"""The specification for the triage agent. Your Day 2 task is to make every test here pass.

Do tests/test_llm_client.py::test_passes_response_format_only_when_given first: triage needs it.
Remove the `pytestmark` line below when you start, then:

    uv run pytest tests/test_triage.py -x
"""

import json

import httpx
import pytest

from forge.agents.triage import (
    Issue,
    TaskSpec,
    TriageError,
    TriageParseError,
    build_messages,
    parse_spec,
    response_format_for,
    triage,
)
from forge.llm import LLMClient, LLMError
from tests.conftest import FakeNetwork, chat_response

pytestmark = pytest.mark.skip(reason="Day 2: remove this line when you start on triage")

ISSUE = Issue(
    id="X1",
    title="Crash when usage is missing",
    body="complete() raises AttributeError when the provider sends no usage block.",
)
REPO_FILES = ["README.md", "src/forge/llm/client.py", "src/forge/llm/calllog.py"]
MODEL = "ollama/qwen2.5:3b"

GOOD = {
    "reasoning": "complete() reads response.usage without checking for None.",
    "summary": "Handle a missing usage block in LLMClient.complete",
    "type": "bug",
    "difficulty": "easy",
    "likely_files": ["src/forge/llm/client.py"],
    "acceptance_criteria": ["A reply without usage returns text and logs 0 tokens"],
}
GOOD_JSON = json.dumps(GOOD)


def make_llm(settings, net: FakeNetwork) -> LLMClient:
    return LLMClient(settings, http_client=net.client(), sleep=lambda s: None)


def body(request: httpx.Request) -> dict:
    return json.loads(request.content)


# --- 1. Output modes ------------------------------------------------------------------------


def test_response_format_for_each_mode():
    assert response_format_for("prompt") is None
    assert response_format_for("json") == {"type": "json_object"}

    schema_format = response_format_for("schema")
    assert schema_format["type"] == "json_schema"
    assert schema_format["json_schema"]["name"] == "TaskSpec"
    assert schema_format["json_schema"]["schema"] == TaskSpec.model_json_schema()


# --- 2. The prompt ---------------------------------------------------------------------------


def test_messages_carry_the_issue_and_every_file():
    messages = build_messages(ISSUE, REPO_FILES)
    assert messages[0]["role"] == "system"
    assert messages[-1]["role"] == "user"

    text = "\n".join(m["content"] for m in messages)
    assert ISSUE.title in text
    assert ISSUE.body in text
    for path in REPO_FILES:
        assert path in text


def test_messages_name_every_field():
    """In "prompt" and "json" modes nothing else tells the model which keys to write."""
    text = "\n".join(m["content"] for m in build_messages(ISSUE, REPO_FILES))
    for field in TaskSpec.model_fields:
        assert field in text, f"the prompt never mentions {field!r}"


# --- 3. Parsing what small models actually send ----------------------------------------------


def test_parses_plain_json():
    assert parse_spec(GOOD_JSON) == TaskSpec(**GOOD)


def test_parses_json_inside_code_fences():
    assert parse_spec(f"```json\n{GOOD_JSON}\n```").type == "bug"


def test_parses_json_with_chatter_around_it():
    text = f"Sure! Here is the triage:\n{GOOD_JSON}\nLet me know if you need anything else."
    assert parse_spec(text).difficulty == "easy"


@pytest.mark.parametrize(
    "text",
    [
        "I could not find any JSON to give you.",  # no JSON at all
        '{"type": "bug", "summary": ',  # cut off by max_tokens
        json.dumps(GOOD | {"type": "Bug"}),  # wrong case: not an allowed value
        json.dumps(GOOD | {"acceptance_criteria": []}),  # breaks min_length=1
        json.dumps({k: v for k, v in GOOD.items() if k != "difficulty"}),  # missing field
    ],
)
def test_invalid_replies_raise_parse_error(text):
    with pytest.raises(TriageParseError):
        parse_spec(text)


# --- 4. The agent: call, parse, repair -------------------------------------------------------


def test_happy_path(settings):
    net = FakeNetwork([httpx.Response(200, json=chat_response(GOOD_JSON, 300, 80))])
    result = triage(ISSUE, REPO_FILES, llm=make_llm(settings, net), model=MODEL, mode="schema")

    assert result.spec == TaskSpec(**GOOD)
    assert result.calls == 1
    assert result.repaired is False
    assert result.input_tokens == 300
    assert result.output_tokens == 80

    sent = body(net.requests[0])
    assert sent["temperature"] == 0.0
    assert sent["max_tokens"] == 512
    assert sent["response_format"] == response_format_for("schema")


def test_prompt_mode_sends_no_response_format(settings):
    net = FakeNetwork([httpx.Response(200, json=chat_response(GOOD_JSON))])
    triage(ISSUE, REPO_FILES, llm=make_llm(settings, net), model=MODEL, mode="prompt")
    assert "response_format" not in body(net.requests[0])


def test_repairs_an_invalid_reply(settings):
    net = FakeNetwork(
        [
            httpx.Response(200, json=chat_response("not json at all", 300, 5)),
            httpx.Response(200, json=chat_response(GOOD_JSON, 320, 80)),
        ]
    )
    result = triage(ISSUE, REPO_FILES, llm=make_llm(settings, net), model=MODEL)

    assert result.spec.type == "bug"
    assert result.calls == 2
    assert result.repaired is True
    assert result.input_tokens == 620  # summed over both calls
    assert result.output_tokens == 85

    first, second = (body(r)["messages"] for r in net.requests)
    assert second[: len(first)] == first  # the repair continues the same conversation
    assert second[len(first)] == {"role": "assistant", "content": "not json at all"}
    assert second[len(first) + 1]["role"] == "user"  # ...followed by the error, as feedback
    assert len(second) == len(first) + 2


def test_gives_up_after_max_repairs(settings):
    net = FakeNetwork([httpx.Response(200, json=chat_response("nope"))] * 2)
    with pytest.raises(TriageError):
        triage(ISSUE, REPO_FILES, llm=make_llm(settings, net), model=MODEL, max_repairs=1)
    assert len(net.requests) == 2  # one try + one repair


def test_transport_errors_are_not_repaired(settings):
    """A 400 is LLMClient's business. Repair is only for bad content."""
    net = FakeNetwork([httpx.Response(400, json={"error": {"message": "bad model"}})])
    with pytest.raises(LLMError):
        triage(ISSUE, REPO_FILES, llm=make_llm(settings, net), model=MODEL)
    assert len(net.requests) == 1
