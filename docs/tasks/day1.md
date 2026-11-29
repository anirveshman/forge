# Day 1 task: LLMClient and CallLog

Lesson: "Forge Day 1: Environment, Models and the LLM Layer" (linked from the roadmap).

## What is already here (written by Claude)

| File | What it is |
| --- | --- |
| `pyproject.toml`, `uv.lock` | Project config and exact dependency versions |
| `src/forge/config.py` | Settings loaded from `.env` |
| `src/forge/llm/providers.py` | The four providers and how to reach them |
| `src/forge/llm/types.py` | `Completion` and the error types |
| `tests/` | The spec: tests that describe what your code must do |
| `scripts/bench.py` | Compares models once your client works |
| `.github/workflows/ci.yml` | Lint, format check and tests on every PR |

## What you write

1. `src/forge/llm/calllog.py`: start here, it is smaller. Delete the skip line in `tests/test_calllog.py`, then `uv run pytest tests/test_calllog.py -x`.
2. `src/forge/llm/client.py`: same with `tests/test_llm_client.py`. The module docstring walks you through it step by step.
3. `docs/decisions/0002` and `0003`: your own words.
4. Run `scripts/bench.py` on 3 local and 2 cloud models; put the table and your quality scores in `LEARNINGS.md`.

## Workflow

```bash
git switch main && git pull
git switch -c day1-llm-client
uv sync                      # install everything from the lockfile
uv run pytest                # run tests
uv run ruff check . && uv run ruff format .   # lint and format before committing
git add -A && git commit -m "Implement CallLog"
git push -u origin day1-llm-client            # then open a PR and ask me to review
```

Stuck for more than 20 minutes on one test? Ask in the thread with the error output. That is part of the process, not a failure.
