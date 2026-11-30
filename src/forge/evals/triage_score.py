"""Scoring one triage prediction against its gold label.

YOUR DAY 2 TASK (after triage.py). The spec is tests/test_triage_score.py; lesson section 6.

`score(pred, gold)` compares a TaskSpec with a gold label and returns a TriageScore:
- type_correct: exact match
- difficulty_correct: exact match
- difficulty_within_one: true when the labels are at most one step apart on easy < medium < hard
  (an "easy" for a "medium" is a smaller mistake than an "easy" for a "hard")
- files_precision, files_recall, files_f1: set overlap between predicted and gold paths
      precision = |pred & gold| / |pred|      (how many of the files it named were right)
      recall    = |pred & gold| / |gold|      (how many of the right files it found)
      f1        = 2 * p * r / (p + r)         (0 when p + r == 0)
  Normalise paths first: strip whitespace and a leading "./", and ignore duplicates.
  Conventions: no predicted files -> precision 0. Both sets empty -> all three are 1.0.

Acceptance criteria are free text and are not scored automatically today (that needs an LLM
judge, a later day).
"""

from dataclasses import dataclass

from forge.agents.triage import TaskSpec
from forge.evals.datasets import Gold


@dataclass(frozen=True)
class TriageScore:
    type_correct: bool
    difficulty_correct: bool
    difficulty_within_one: bool
    files_precision: float
    files_recall: float
    files_f1: float


def score(pred: TaskSpec, gold: Gold) -> TriageScore:
    raise NotImplementedError("Day 2, scoring")
