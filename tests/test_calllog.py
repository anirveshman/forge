"""The specification for CallLog. Remove the skip line below when you start on it."""

from forge.llm.calllog import CallLog


def record(log: CallLog, **overrides) -> None:
    fields = dict(
        provider="ollama",
        model="qwen2.5:3b",
        input_tokens=10,
        output_tokens=5,
        latency_ms=123.0,
        attempts=1,
        ok=True,
        error=None,
    )
    log.record(**(fields | overrides))


def test_creates_database_and_parent_folder(tmp_path):
    path = tmp_path / "nested" / "calls.sqlite"
    CallLog(path)
    assert path.exists()


def test_recent_returns_newest_first(tmp_path):
    log = CallLog(tmp_path / "calls.sqlite")
    record(log, model="first")
    record(log, model="second")
    rows = log.recent(limit=10)
    assert [r["model"] for r in rows] == ["second", "first"]


def test_rows_round_trip_all_fields(tmp_path):
    log = CallLog(tmp_path / "calls.sqlite")
    record(log, ok=False, error="boom", attempts=4)
    (row,) = log.recent(limit=1)
    assert row["ok"] is False
    assert row["error"] == "boom"
    assert row["attempts"] == 4
    assert row["latency_ms"] == 123.0
    assert row["ts"] > 0  # a timestamp is added automatically


def test_data_survives_reopening(tmp_path):
    path = tmp_path / "calls.sqlite"
    record(CallLog(path))
    assert len(CallLog(path).recent()) == 1


def test_recent_orders_by_insertion_even_when_timestamps_tie(tmp_path, monkeypatch):
    monkeypatch.setattr("forge.llm.calllog.time.time", lambda: 1000.0)  # same clock tick
    log = CallLog(tmp_path / "calls.sqlite")
    for name in ["a", "b", "c"]:
        record(log, model=name)
    assert [r["model"] for r in log.recent()] == ["c", "b", "a"]


def test_can_record_from_other_threads(tmp_path):
    """Day 9 runs agents in parallel; one shared sqlite3 connection would raise here."""
    from concurrent.futures import ThreadPoolExecutor

    log = CallLog(tmp_path / "calls.sqlite")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: record(log, model=f"m{i}"), range(20)))
    assert len(log.recent(limit=100)) == 20
