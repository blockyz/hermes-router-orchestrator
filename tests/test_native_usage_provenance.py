"""Native usage remains unknown until a public attributable producer exists."""
import json
import sqlite3
from dataclasses import asdict

import pytest

from desktop_router.native import NativeBinding
from desktop_router.native_bridge import NativeExecutionBridge, read_native_history
from desktop_router.test_native_bridge import Service


@pytest.mark.parametrize("usage", [
    {}, {"input_tokens": 0, "output_tokens": 0},
    {"input_tokens": 17, "output_tokens": 23, "usage_status": "ACTUAL",
     "source": "private untrusted receipt"},
    {"input_tokens": 17}, {"output_tokens": 23},
    {"input_tokens": True, "output_tokens": -1},
])
@pytest.mark.parametrize("state", ["SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"])
def test_public_result_does_not_establish_token_provenance(tmp_path, usage, state):
    binding = NativeBinding("job", "task", "attempt", "route", "provider", "model", "parent")
    service = Service()
    service.state = state
    original = service.result
    service.result = lambda handle: dict(original(handle), usage_metadata=usage)
    path = tmp_path / "history.db"
    bridge = NativeExecutionBridge(service, path)
    outcome = bridge.run(binding, "private goal")
    row, = read_native_history(path)
    for direction in ("input", "output"):
        assert row[f"{direction}_tokens"] is None
        assert row[f"{direction}_tokens_status"] == "UNKNOWN"
        assert row[f"{direction}_tokens_source"] == "NATIVE_PUBLIC_USAGE_UNAVAILABLE"
    assert row["usage_status"] == "UNKNOWN"
    assert outcome.settlement_status == outcome.exhaustion_status == "UNKNOWN"
    assert outcome.fallback_eligible is False
    assert len(service.calls) == 1
    assert "private" not in json.dumps(row)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT input_tokens_status,output_tokens_status,"
                          "input_tokens_source,output_tokens_source FROM native_bridge_attempts").fetchone() == (
            "UNKNOWN", "UNKNOWN", "NATIVE_PUBLIC_USAGE_UNAVAILABLE", "NATIVE_PUBLIC_USAGE_UNAVAILABLE")


@pytest.mark.parametrize("counts,status", [((None, None), "UNKNOWN"), ((0, 0), "ACTUAL"),
                                          ((17, 23), "ESTIMATED")])
def test_legacy_read_only_and_additive_migration_preserve_evidence(tmp_path, counts, status):
    import subprocess
    import sys

    binding = NativeBinding("job", "task", "old", "route", "provider", "model", "parent")
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE native_bridge_attempts (correlation TEXT PRIMARY KEY, "
                   "binding TEXT NOT NULL, state TEXT NOT NULL, created_at REAL NOT NULL, "
                   "updated_at REAL NOT NULL, finished_at REAL, native_state TEXT, "
                   "result_hash TEXT, api_calls INTEGER, input_tokens INTEGER, output_tokens INTEGER, "
                   "usage_status TEXT NOT NULL DEFAULT 'UNKNOWN', "
                   "acceptance_status TEXT NOT NULL DEFAULT 'UNVERIFIED')")
        db.execute("INSERT INTO native_bridge_attempts "
                   "(correlation,binding,state,created_at,updated_at,input_tokens,output_tokens,usage_status) "
                   "VALUES(?,?,'FAILED',1,2,?,?,?)",
                   (binding.correlation, json.dumps(asdict(binding)), *counts, status))
    before = path.read_bytes()
    row, = read_native_history(path)
    process = subprocess.run([sys.executable, "-B", "-m", "desktop_router.native_bridge",
                              "--history", str(path)], capture_output=True, text=True, check=False)
    assert process.returncode == 0, process.stderr
    assert json.loads(process.stdout)["attempts"] == [row]
    assert path.read_bytes() == before
    for direction, count in zip(("input", "output"), counts):
        assert row[f"{direction}_tokens"] == count
        assert row[f"{direction}_tokens_status"] == "UNKNOWN"
        assert row[f"{direction}_tokens_source"] == "LEGACY_USAGE_PROVENANCE_UNAVAILABLE"
    assert row["usage_status"] == status  # historical aggregate is not directional proof
    with sqlite3.connect(path) as db:
        assert "input_tokens_status" not in {r[1] for r in db.execute(
            "PRAGMA table_info(native_bridge_attempts)")}
    service = Service()
    NativeExecutionBridge(service, path)  # explicit writable initialization only
    assert read_native_history(path) == (row,)
    assert service.calls == []
    migrated = path.read_bytes()
    assert read_native_history(path) == (row,)
    assert path.read_bytes() == migrated


def test_missing_history_does_not_create_storage(tmp_path):
    path = tmp_path / "absent.db"
    with pytest.raises(sqlite3.OperationalError):
        read_native_history(path)
    assert not path.exists()
