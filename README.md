# Forge

A multi-agent pipeline that turns a labelled GitHub issue into a reviewed, tested pull request, built to run at $0 on local and free-tier models.

Built as a 3-week learning project in production AI engineering: durable workflows, agent orchestration, sandboxed tools, evals, tracing and model routing.

## Setup (WSL2 / Linux)

```bash
uv sync                    # creates .venv and installs exact locked versions
cp .env.example .env       # then add your API keys
ollama pull qwen2.5:3b     # at least one local model
uv run pytest              # everything should pass or be skipped
```

## Layout

```
src/forge/          application code
  config.py         settings from .env
  llm/              everything that talks to models
tests/              automated tests (the spec for each task)
scripts/            developer tools such as the model benchmark
docs/decisions/     architecture decision records
docs/tasks/         the current task for each day
```
