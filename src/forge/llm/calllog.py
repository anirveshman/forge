"""CallLog: a record of every model call Forge makes, in a local SQLite database.

YOUR DAY 1 TASK (do this one first; it is smaller). The spec is tests/test_calllog.py.

Why log every call: from day 5 on, every question you ask about Forge ("which stage burns
the most tokens?", "how often does OpenRouter rate-limit us?", "did this prompt change make
calls slower?") is answered by querying this table. It is the seed of the observability you
build properly on day 15.

Why SQLite: it is a full SQL database in a single file, built into Python (`import sqlite3`),
with no server to run. Perfect until you need many processes writing at once (day 9).

What to build:
- __init__(path): create the parent folder if missing, connect, and create a table
  `llm_calls` if it does not exist, with columns:
      id (INTEGER PRIMARY KEY), ts (REAL, unix time), provider, model,
      input_tokens, output_tokens, latency_ms, attempts, ok (INTEGER 0/1), error
- record(...): insert one row. Always use `?` placeholders, never f-strings in SQL
  (look up "SQL injection" to see why).
- recent(limit): newest rows first, as a list of dicts, with `ok` turned back into a bool.
  Hint: `connection.row_factory = sqlite3.Row` makes rows easy to turn into dicts.

Things to think about: should you keep one connection open or open one per call? What happens
if two processes write at the same time? Write your answer in LEARNINGS.md.
"""

from pathlib import Path
from typing import Any


class CallLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        raise NotImplementedError("Day 1: create the database and table")

    def record(
        self,
        *,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        attempts: int,
        ok: bool,
        error: str | None = None,
    ) -> None:
        raise NotImplementedError("Day 1: insert one row")

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        raise NotImplementedError("Day 1: return the newest rows first")
