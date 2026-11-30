"""The triage agent: GitHub issue in, validated TaskSpec out.

YOUR DAY 2 TASK. The spec is tests/test_triage.py. Lesson: "Forge Day 2" (linked from the roadmap).

What is already here (written by Claude): the data types. `TaskSpec` is the contract every later
stage relies on (lesson section 4). You may change its fields, but then update the tests and the
gold labels in evals/triage/ to match, and say why in ADR 0004.

What you write, in this order (each step has tests):

1. `response_format_for(mode)`: what to send as `response_format` for each output mode.
       "prompt" -> None (send nothing; the prompt alone asks for JSON)
       "json"   -> {"type": "json_object"}
       "schema" -> {"type": "json_schema",
                    "json_schema": {"name": "TaskSpec", "schema": TaskSpec.model_json_schema()}}

2. `build_messages(issue, repo_files)`: the prompt. A system message with the rules and a user
   message with the data. Lesson section 5 covers what makes a good extraction prompt for a
   small model. The tests only check that the issue, every file path and every TaskSpec field name
   reach the model; the wording is yours. Labelling rules: evals/triage/GUIDELINES.md. Your prompt
   should teach the model the same rules the gold labels follow.

3. `parse_spec(text)`: model text -> TaskSpec, or raise TriageParseError.
   Small models wrap JSON in ```json fences or add a sentence before or after it. Cope with both.
   Hint: `TaskSpec.model_validate_json(...)` raises `pydantic.ValidationError`, whose `str()` is a
   precise, human-readable error. That string is what the repair step sends back to the model.

4. `triage(...)`: call the model, parse, and on a TriageParseError send ONE repair turn:
       messages + [{"role": "assistant", "content": <the bad reply>},
                   {"role": "user", "content": <the error + an ask for corrected JSON>}]
   Up to `max_repairs` repairs; after that, raise TriageError from the last parse error.
   Do NOT catch LLMError here: transport failures are LLMClient's job (lesson section 4's table).
   Always pass temperature and max_tokens; pass response_format only when it is not None.

Stretch: drop `likely_files` entries that are not in `repo_files` (models invent paths), and
count how often that happens.
"""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from forge.llm import LLMClient

Message = dict[str, str]
OutputMode = Literal["prompt", "json", "schema"]
IssueType = Literal["bug", "feature", "refactor", "docs", "tests", "chore"]
Difficulty = Literal["easy", "medium", "hard"]


class TaskSpec(BaseModel):
    """What triage hands to the rest of the pipeline.

    Field order matters: most engines generate fields in schema order, so `reasoning` comes first
    and the model writes a sentence of thought before it commits to labels (lesson section 3).
    The descriptions are part of the prompt: in "schema" mode the model sees them.
    """

    reasoning: str = Field(
        description="One or two sentences: what the issue asks for and where in the code it lives."
    )
    summary: str = Field(description="The task as one imperative sentence.")
    type: IssueType = Field(
        description=(
            "bug: behaviour is wrong; feature: new behaviour; refactor: same behaviour, better "
            "code; docs: documentation only; tests: tests only; chore: build, CI, tooling, config."
        )
    )
    difficulty: Difficulty = Field(
        description=(
            "easy: one file, a small local change; medium: a few files, or new logic plus tests; "
            "hard: a design change across several modules."
        )
    )
    likely_files: list[str] = Field(
        description="Paths copied exactly from the repository file list that will need to change."
    )
    acceptance_criteria: list[str] = Field(
        min_length=1, description="Checkable statements that are true once the issue is done."
    )


@dataclass(frozen=True)
class Issue:
    id: str
    title: str
    body: str


@dataclass(frozen=True)
class TriageResult:
    spec: TaskSpec
    calls: int  # model calls made: 1, or more if repairs were needed
    repaired: bool  # True if the first reply was not valid
    input_tokens: int  # summed over all calls
    output_tokens: int
    latency_ms: float  # summed over all calls


class TriageError(Exception):
    """Triage could not produce a valid TaskSpec."""


class TriageParseError(TriageError):
    """One model reply could not be turned into a TaskSpec."""


def response_format_for(mode: OutputMode) -> dict | None:
    raise NotImplementedError("Day 2, step 1")


def build_messages(issue: Issue, repo_files: list[str]) -> list[Message]:
    raise NotImplementedError("Day 2, step 2")


def parse_spec(text: str) -> TaskSpec:
    raise NotImplementedError("Day 2, step 3")


def triage(
    issue: Issue,
    repo_files: list[str],
    *,
    llm: LLMClient,
    model: str,
    mode: OutputMode = "schema",
    temperature: float = 0.0,
    max_tokens: int = 512,
    max_repairs: int = 1,
) -> TriageResult:
    raise NotImplementedError("Day 2, step 4")
