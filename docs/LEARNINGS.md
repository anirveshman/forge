# Day 1 — LLM Client and Benchmarking

## What I built

- Implemented `CallLog` using SQLite to persist LLM request metadata, including provider, model, token usage, latency, attempts, success status and errors.
- Implemented `LLMClient` as a common interface for communicating with different LLM providers.
- Added provider configuration, client caching, retries with exponential backoff and jitter, and request logging.
- Used the OpenAI SDK with provider-specific base URLs to support multiple OpenAI-compatible APIs.

## Benchmark results

Ran five identical prompts against three local models and two cloud providers. The prompts tested:
- Basic technical knowledge (KV cache).
- Python coding (iterative Fibonacci).
- Structured output (JSON classification).
- Debugging and reasoning (Windows-specific test failures).
- Technical explanation (Docker images vs containers).

| Model | Median latency | Effective throughput | Failures |
|---|---:|---:|---:|
| Qwen 2.5 1.5B | 8.44 s | 29.5 tok/s | 0 |
| Qwen 2.5 3B | 12.54 s | 17.7 tok/s | 0 |
| Qwen 2.5 Coder 7B | 21.47 s | 8.3 tok/s | 0 |
| OpenRouter Flint | 7.70 s | 48.4 tok/s | 0 |
| Gemini Flash | 8.14 s* | 16.9 tok/s | 3 |

*Gemini's figures are based on only two successful responses. Three requests failed with HTTP 503 after four attempts.*

## Observations

### Local models
- Qwen 2.5 1.5B was the fastest local model in this benchmark and handled simple tasks reasonably well.
- Qwen 2.5 3B was slower but produced generally reasonable answers.
- Qwen 2.5 Coder 7B provided useful coding and debugging responses, but had considerably higher latency.
- Larger models were not automatically faster or better for every task.

### Cloud models
- OpenRouter Flint produced strong answers across the tested prompts, particularly in technical explanations and debugging.
- Gemini returned good answers when successful, but its three HTTP 503 failures highlighted the importance of provider reliability.

### Important limitations
- Five prompts are insufficient to establish definitive model rankings.
- Effective tokens/second measures end-to-end throughput, not pure generation speed.
- First-request model loading can affect local latency.
- Model quality was evaluated manually and qualitatively, not through a comprehensive automated evaluation suite.

## Key learnings

1. Different models have different trade-offs between speed, quality and reliability.
2. Model selection should depend on the task rather than simply choosing the largest available model.
3. Retries help handle temporary provider failures, but they cannot guarantee availability.
4. Provider-independent interfaces make it easier to change models without changing the rest of the application.
5. Logging model calls is important for measuring performance, debugging failures and making informed model-selection decisions.

## Initial model-selection hypotheses

- Qwen 1.5B: Simple classification and lightweight extraction.
- Qwen 3B: General lightweight reasoning.
- Qwen Coder 7B: Local coding tasks.
- OpenRouter Flint: More demanding coding and reasoning tasks.
- Gemini Flash: Further evaluation required due to observed API failures.

These are initial hypotheses based on a small benchmark, not final production decisions.

## Follow-ups after the Day 1 review (2026-12-06)

### Gemini's 503s: overload, not quota

Google's API signals quota with **HTTP 429** (`RESOURCE_EXHAUSTED`). **HTTP 503**
(`UNAVAILABLE`, "the model is overloaded") means Google's servers were busy, so these failures
were capacity problems on their side, not our limits running out. Two consequences for the
Day 11 router:
- A 503 is worth a retry later or a switch to another provider; a 429 quota error is not worth
  retrying until the quota resets, so the router should mark that provider unavailable.
- The call log now keeps the provider's own message in the error column (it used to say only
  "Request failed after 4 attempts"), so this question can be answered from the log next time.

### One connection or one per call? Two processes writing at once?

`CallLog` used to hold one long-lived SQLite connection. That is efficient, but a `sqlite3`
connection refuses to be used from any thread other than the one that created it, and Day 9
runs agents in parallel. It now opens a short-lived connection per operation, which costs far
less than a millisecond next to a model call of several seconds.

Two processes writing at once is safe: SQLite locks the whole file for each write, so writes
are serialised rather than interleaved. The second writer waits for the lock (up to the
connection's 10 s `timeout`) instead of failing with "database is locked". That is fine for a
few writes per second. When many processes write constantly, the answer is a client-server
database such as Postgres, which Forge adopts from Day 15.
