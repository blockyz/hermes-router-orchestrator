"""Duration reporting is observational, read-only and never settlement evidence."""
import json
import sqlite3

import pytest

from desktop_router.native_bridge import read_native_history
from tests.test_native_intelligence_history import WORKER, invoke, retain_intent


@pytest.mark.parametrize("start,end,expected", [
    (10.0, 12.5, 2.5), (10.0, 10.0, 0.0),
    (10.0, None, None), (10.0, 9.0, None),
    ("invalid-clock", 12.5, None), (1e308, -1e308, None),
    (float("inf"), 12.5, None), (10.0, float("inf"), None),
])
def test_native_duration_fresh_process_read_only(tmp_path, start, end, expected):
    path = retain_intent(tmp_path)
    # Legacy or damaged clocks must not create negative/fabricated durations.
    with sqlite3.connect(path) as db:
        db.execute("UPDATE native_bridge_attempts SET created_at=?,finished_at=?",
                   (start, end))
    before = path.read_bytes()
    row, = read_native_history(path)
    assert row["duration_seconds"] == expected
    assert row["duration_status"] == ("ESTIMATED" if expected is not None else "UNKNOWN")
    assert row["duration_source"] == (
        "RECORDED_WALL_CLOCK_DIFFERENCE" if expected is not None else "DURATION_UNAVAILABLE")
    result = invoke(WORKER, tmp_path, {"native_history": True})
    assert result.returncode == 0, result.stderr
    public, = json.loads(result.stdout)["attempts"]
    for key in ("duration_seconds", "duration_status", "duration_source"):
        assert public[key] == row[key]
    assert public["state"] == public["settlement_status"] == "UNKNOWN"
    assert json.loads(result.stdout)["quality_score"] == "NOT_PRODUCED"
    assert path.read_bytes() == before
