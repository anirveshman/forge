"""Run the triage eval over a grid of models, output modes and temperatures.

Written by Claude; it works once your triage() and score() pass their tests. Lesson section 6
explains the staged plan; the short version:

    # Stage A: which output mode? One model, temperature 0, all three modes (60 calls)
    uv run python scripts/sweep_triage.py --models ollama/qwen2.5:3b --modes prompt json schema

    # Stage B: which local model and temperature? Winning mode only (120 calls)
    uv run python scripts/sweep_triage.py --modes schema --temps 0 0.7 \
        --models ollama/qwen2.5:1.5b ollama/qwen2.5:3b ollama/qwen2.5-coder:7b

    # Stage C: one free cloud model for comparison; --delay keeps under its rate limit (20 calls)
    uv run python scripts/sweep_triage.py --modes schema --models openrouter/<free model> --delay 4

Each run writes every row to data/sweeps/triage-<time>.csv (for your own analysis) and prints a
summary table you can paste into LEARNINGS.md. The CSV records the git commit, so a result can
always be traced back to the exact prompt that produced it.
"""

import argparse
import csv
import statistics
import subprocess
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from forge.agents.triage import TriageError, triage
from forge.evals.datasets import load_repo_files, load_triage_examples
from forge.evals.triage_score import score
from forge.llm import LLMClient, LLMError

SCORE_FIELDS = [
    "type_correct",
    "difficulty_correct",
    "difficulty_within_one",
    "files_precision",
    "files_recall",
    "files_f1",
]


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
        )
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        return out.stdout.strip() + ("-dirty" if dirty.stdout.strip() else "")
    except OSError:
        return "unknown"


def run(
    llm: LLMClient,
    models: list[str],
    modes: list[str],
    temps: list[float],
    repeats: int = 1,
    limit: int | None = None,
    delay: float = 0.0,
) -> list[dict]:
    examples = load_triage_examples()[:limit]
    repo_files = load_repo_files()
    commit = git_commit()
    total = len(models) * len(modes) * len(temps) * repeats * len(examples)
    rows, done = [], 0

    for model in models:
        for mode in modes:
            for temp in temps:
                for rep in range(repeats):
                    for issue, gold in examples:
                        done += 1
                        row = {
                            "commit": commit,
                            "model": model,
                            "mode": mode,
                            "temperature": temp,
                            "repeat": rep,
                            "issue": issue.id,
                        }
                        try:
                            result = triage(
                                issue, repo_files, llm=llm, model=model, mode=mode, temperature=temp
                            )
                        except (TriageError, LLMError) as err:
                            kind = "invalid" if isinstance(err, TriageError) else "llm_error"
                            row |= {"status": kind, "error": str(err)[:300]}
                            row |= {f: 0 for f in SCORE_FIELDS}
                        else:
                            row |= {
                                "status": "repaired" if result.repaired else "valid",
                                "error": "",
                                "calls": result.calls,
                                "input_tokens": result.input_tokens,
                                "output_tokens": result.output_tokens,
                                "latency_ms": round(result.latency_ms),
                                "pred_type": result.spec.type,
                                "pred_difficulty": result.spec.difficulty,
                                "pred_files": " ".join(result.spec.likely_files),
                            }
                            row |= asdict(score(result.spec, gold))
                        row |= {
                            "gold_type": gold.type,
                            "gold_difficulty": gold.difficulty,
                            "gold_files": " ".join(gold.files),
                        }
                        rows.append(row)
                        where = f"{model} {mode} T={temp} {issue.id}"
                        print(f"[{done}/{total}] {where}: {row['status']}")
                        if delay:
                            time.sleep(delay)
    return rows


def summarise(rows: list[dict]) -> str:
    """One line per (model, mode, temperature). Failed issues count as wrong, not as skipped."""
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["model"], row["mode"], row["temperature"]), []).append(row)

    def pct(xs) -> str:
        return f"{100 * statistics.mean(xs):.0f}%"

    lines = [
        "| model | mode | T | n | valid 1st try | valid after repair | type acc | difficulty acc "
        "| within one | files recall | files F1 | median latency s | mean out tokens |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for (model, mode, temp), rs in groups.items():
        ok = [r for r in rs if r["status"] in ("valid", "repaired")]
        latency = statistics.median(r["latency_ms"] for r in ok) / 1000 if ok else float("nan")
        out_tokens = statistics.mean(r["output_tokens"] for r in ok) if ok else float("nan")
        lines.append(
            f"| {model} | {mode} | {temp} | {len(rs)} "
            f"| {pct([r['status'] == 'valid' for r in rs])} "
            f"| {pct([r['status'] in ('valid', 'repaired') for r in rs])} "
            f"| {pct([r['type_correct'] for r in rs])} "
            f"| {pct([r['difficulty_correct'] for r in rs])} "
            f"| {pct([r['difficulty_within_one'] for r in rs])} "
            f"| {statistics.mean(r['files_recall'] for r in rs):.2f} "
            f"| {statistics.mean(r['files_f1'] for r in rs):.2f} "
            f"| {latency:.1f} | {out_tokens:.0f} |"
        )
    return "\n".join(lines)


def write_csv(rows: list[dict], folder: Path = Path("data/sweeps")) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"triage-{datetime.now():%Y%m%d-%H%M%S}.csv"
    fields = list(dict.fromkeys(key for row in rows for key in row))  # union, in first-seen order
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    add = parser.add_argument
    add("--models", nargs="+", required=True)
    add("--modes", nargs="+", default=["schema"], choices=["prompt", "json", "schema"])
    add("--temps", nargs="+", type=float, default=[0.0])
    add("--repeats", type=int, default=1, help="runs per issue (use 2+ when T > 0)")
    add("--limit", type=int, help="only the first N issues (for a quick smoke test)")
    add("--delay", type=float, default=0.0, help="seconds between calls (rate limits)")
    args = parser.parse_args()

    rows = run(
        LLMClient(), args.models, args.modes, args.temps, args.repeats, args.limit, args.delay
    )
    path = write_csv(rows)
    print(f"\nAll rows: {path}\n")
    print(summarise(rows))


if __name__ == "__main__":
    main()
