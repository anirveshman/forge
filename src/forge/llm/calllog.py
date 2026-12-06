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

import sqlite3
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any


class CallLog:
    """Thread-safe: every method opens its own short-lived connection.

    A sqlite3 connection refuses to be used from a thread other than the one that created it,
    and Day 9 runs agents in parallel. Opening a connection costs well under a millisecond,
    which is nothing next to a model call, so one connection per operation is the simple fix.
    Several processes writing at once is also fine: SQLite locks the file per write, and the
    `timeout` makes a writer wait for the lock instead of failing (see LEARNINGS.md).
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS llm_calls (
                    id INTEGER PRIMARY KEY,
                    ts REAL NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    latency_ms REAL NOT NULL,
                    attempts INTEGER NOT NULL,
                    ok INTEGER NOT NULL,
                    error TEXT
                )
            """)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, commit on success (roll back on error), always close it."""
        with closing(sqlite3.connect(self.path, timeout=10.0)) as conn:
            conn.row_factory = sqlite3.Row  # set once, where the connection is made
            with conn:  # a transaction: commit or roll back
                yield conn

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
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO llm_calls (
                    ts, provider, model, input_tokens, output_tokens, latency_ms, attempts, ok,
                    error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    time.time(),
                    provider,
                    model,
                    input_tokens,
                    output_tokens,
                    latency_ms,
                    attempts,
                    int(ok),
                    error,
                ),
            )

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        # ORDER BY id, not ts: two calls in the same clock tick share a ts, but id always grows.
        with self._connect() as conn:
            rows = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM llm_calls ORDER BY id DESC LIMIT ?", (limit,)
                )
            ]
        for row in rows:
            row["ok"] = bool(row["ok"])
        return rows
