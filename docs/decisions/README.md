# Architecture decision records (ADRs)

Each file here records one significant decision: what we were deciding, the options, what we chose, and what it costs us. They are short, numbered, and never deleted; if a decision changes, a new ADR supersedes the old one.

Why bother: six months from now nobody (including you) remembers why Forge uses Temporal or why retries live in `LLMClient`. ADRs answer that, and they are excellent interview material.

Copy `0000-template.md` to start a new one.

| # | Decision | Status |
| --- | --- | --- |
| [0001](0001-development-environment.md) | Develop in WSL2 with Ubuntu | Accepted |
| [0002](0002-local-inference-engine.md) | Ollama as the local inference engine | Accepted |
| [0003](0003-llm-client-layer.md) | OpenAI SDK wrapped in our own LLMClient | Accepted |
| 0004 | How Forge gets structured output from models | Proposed (Anirvesh to write, Day 2) |
| 0005 | Triage model and sampling settings | Proposed (Anirvesh to write, Day 2) |
