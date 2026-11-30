"""Loading eval datasets. Written by Claude; nothing to implement here.

A dataset is a JSON Lines file: one JSON object per line, so a diff shows exactly which example
changed. Each triage example looks like:

    {"id": "T01", "title": "...", "body": "...",
     "gold": {"type": "bug", "difficulty": "easy", "files": ["src/forge/llm/client.py"]}}
"""

import json
from dataclasses import dataclass
from pathlib import Path

from forge.agents.triage import Difficulty, Issue, IssueType

TRIAGE_DIR = Path(__file__).resolve().parents[3] / "evals" / "triage"


@dataclass(frozen=True)
class Gold:
    type: IssueType
    difficulty: Difficulty
    files: list[str]


def load_triage_examples(path: Path = TRIAGE_DIR / "issues.jsonl") -> list[tuple[Issue, Gold]]:
    examples = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        gold = row["gold"]
        examples.append(
            (
                Issue(id=row["id"], title=row["title"], body=row["body"]),
                Gold(type=gold["type"], difficulty=gold["difficulty"], files=list(gold["files"])),
            )
        )
    return examples


def load_repo_files(path: Path = TRIAGE_DIR / "repo_files.txt") -> list[str]:
    """The repository's file list, frozen at the moment the issues were labelled.

    Frozen on purpose: if the eval read the live repo, adding a file tomorrow would silently
    change every score, and you could no longer compare today's run with next week's.
    """
    return [p.strip() for p in Path(path).read_text(encoding="utf-8").splitlines() if p.strip()]
