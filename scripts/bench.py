"""Compare models on the same prompts: your first (tiny) eval.

Usage, once LLMClient works:

    uv run python scripts/bench.py ollama/qwen2.5:1.5b ollama/qwen2.5:3b ollama/qwen2.5-coder:7b \
        openrouter/<a free model> gemini/<a model from AI Studio>

Find model names with `ollama list`, on openrouter.ai/models (filter by free), and in
Google AI Studio's model picker. Each answer is printed so you can score it 1 to 5 by hand;
copy the summary table into LEARNINGS.md with your scores.
"""

import statistics
import sys

from forge.llm import LLMClient, LLMError

PROMPTS = [
    "In one sentence, what is a KV cache?",
    "Write a Python function that returns the n-th Fibonacci number iteratively.",
    'Return only JSON: {"type": "bug" or "feature", "summary": string} for this issue: '
    "'Clicking save twice creates duplicate records.'",
    "A bug report says tests fail only on Windows. List three likely causes.",
    "Explain the difference between a Docker image and a container to a beginner.",
]


def main(models: list[str]) -> None:
    if not models:
        sys.exit(__doc__)
    client = LLMClient()
    rows = []
    for model in models:
        latencies, tok_per_s, failures = [], [], 0
        for prompt in PROMPTS:
            try:
                result = client.complete([{"role": "user", "content": prompt}], model)
            except LLMError as err:
                failures += 1
                print(f"\n[{model}] FAILED: {err}")
                continue
            latencies.append(result.latency_ms)
            if result.output_tokens and result.latency_ms:
                tok_per_s.append(result.output_tokens / (result.latency_ms / 1000))
            print(f"\n[{model}] {prompt}\n{result.text.strip()}\n")
        rows.append(
            (
                model,
                statistics.median(latencies) if latencies else float("nan"),
                statistics.median(tok_per_s) if tok_per_s else float("nan"),
                failures,
            )
        )

    print(f"\n{'model':<55} {'median ms':>10} {'tok/s':>8} {'failed':>7}")
    for model, ms, tps, failed in rows:
        print(f"{model:<55} {ms:>10.0f} {tps:>8.1f} {failed:>7}")


if __name__ == "__main__":
    main(sys.argv[1:])
