# Day 2 task: the triage agent

Lesson: "Forge Day 2: Sampling, Structured Output and the Triage Agent" (linked from the roadmap).

## What is already here (written by Claude)

| File | What it is |
| --- | --- |
| `src/forge/agents/triage.py` | `TaskSpec`, `Issue`, `TriageResult`, the errors, and four stubs for you |
| `src/forge/evals/triage_score.py` | `TriageScore` and a stub for `score()` |
| `src/forge/evals/datasets.py` | Loads the labelled issues and the frozen file list |
| `evals/triage/issues.jsonl` | 20 issues about Forge itself, with gold labels |
| `evals/triage/GUIDELINES.md` | The rules the gold labels follow |
| `evals/triage/repo_files.txt` | The repo's file list when the issues were written |
| `scripts/sweep_triage.py` | Runs the eval over models, modes and temperatures |
| `tests/test_triage.py`, `tests/test_triage_score.py` | The spec, skipped until you start |
| `tests/test_datasets.py` | Guards the dataset against typos; runs already |

## What you write

1. `LLMClient.complete()`: a `response_format` parameter, passed through only when given. Unskip
   `test_passes_response_format_only_when_given` in `tests/test_llm_client.py`.
2. `src/forge/agents/triage.py`: steps 1 to 4 in its docstring, against `tests/test_triage.py`.
3. `src/forge/evals/triage_score.py`: against `tests/test_triage_score.py`.
4. Review every gold label in `evals/triage/issues.jsonl` against `GUIDELINES.md`. Change any you
   disagree with **before** your first sweep.
5. Run the sweep in stages (the script's docstring), then llama.cpp CPU against Vulkan.
6. `docs/decisions/0004` and `0005`, and a Day 2 section in `docs/LEARNINGS.md` with the tables.

## Workflow

```bash
git switch main && git pull
git switch -c day2-triage
uv sync
uv run pytest tests/test_triage.py -x
uv run python scripts/sweep_triage.py --models ollama/qwen2.5:3b --limit 3   # smoke test first
```
