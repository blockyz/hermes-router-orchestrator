import hashlib
import json
import os
import sqlite3
import subprocess
import sys

import pytest

from router.intelligence import _connect_read_only, query


def _legacy_db(path):
    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE quota_reservations (
                id TEXT PRIMARY KEY,
                quota_identity TEXT,
                run_id TEXT,
                model_id TEXT,
                reserved_at TEXT,
                dispatched_at TEXT,
                expires_at TEXT,
                actual_usage TEXT,
                accounting_confidence TEXT,
                status TEXT
            );
            CREATE TABLE grants (
                grant_id TEXT PRIMARY KEY,
                model_id TEXT,
                provider TEXT,
                quota_identity TEXT,
                run_id TEXT,
                max_calls INTEGER,
                calls_used INTEGER,
                granted_at TEXT,
                expires_at TEXT,
                status TEXT
            );
            CREATE TABLE catalog (
                model_id TEXT PRIMARY KEY,
                provider TEXT,
                availability TEXT,
                live INTEGER,
                retired INTEGER
            );
            CREATE TABLE overlays (
                version TEXT PRIMARY KEY,
                base TEXT,
                body TEXT,
                approved INTEGER,
                active INTEGER
            );
            INSERT INTO overlays VALUES ('initial', NULL, '{}', 1, 1);
            INSERT INTO catalog VALUES
                ('sealion coding', 'sealion', 'AVAILABLE', 1, 0),
                ('other model', 'other-provider', 'UNKNOWN', 1, 0);

            INSERT INTO quota_reservations VALUES
                ('reservation-a', 'sealion', '49cd9695dbe945879588eda857742f63',
                 'sealion coding', '2026-12-25T22:19:49Z', '2026-12-25T22:19:49Z',
                 '2026-12-25T22:24:49Z', NULL, 'UNKNOWN', 'CONSUMED'),
                ('reservation-b', 'sealion', 'b04ef29994a24684a510e8528e61237d',
                 'sealion coding', '2026-12-25T22:51:54Z', '2026-12-25T22:51:54Z',
                 '2026-12-25T22:56:54Z', NULL, 'UNKNOWN', 'CONSUMED');

            INSERT INTO grants VALUES
                ('grant-a', 'sealion coding', 'sealion', 'sealion',
                 '49cd9695dbe945879588eda857742f63', 1, 1,
                 '2026-12-25T22:19:49Z', '2026-12-25T22:22:49Z', 'active'),
                ('grant-b', 'sealion coding', 'sealion', 'sealion',
                 'b04ef29994a24684a510e8528e61237d', 1, 1,
                 '2026-12-25T22:51:54Z', '2026-12-25T22:54:54Z', 'active');
            """
        )


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_legacy_router_records_are_visible_but_not_capability_samples(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)

    result = query(str(db), {"evidence_review": "sealion coding"})

    assert result["history"] == "PARTIAL"
    assert result["history_summary"]["host_runs_table"] == "ABSENT"
    assert result["history_summary"]["current_format_runs"] == 0
    assert result["history_summary"]["legacy_runs"] == 2
    assert result["samples"] == 0
    assert result["legacy_execution_count"] == 2
    assert {item["run_id"] for item in result["legacy_executions"]} == {
        "49cd9695dbe945879588eda857742f63",
        "b04ef29994a24684a510e8528e61237d",
    }
    assert all(item["dispatch_recorded"] for item in result["legacy_executions"])
    assert all(
        item["provider_acceptance"] == "UNKNOWN"
        and item["task_acceptance"] == "UNKNOWN"
        and item["capability_qualification"] == "NOT_ESTABLISHED"
        for item in result["legacy_executions"]
    )
    assert result["comparative_change"] is False


def test_legacy_latest_and_individual_inspection_preserve_provenance(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)

    latest = query(str(db), {"latest_run": True})
    inspected = query(
        str(db), {"inspect_run": "49cd9695dbe945879588eda857742f63"}
    )

    assert latest["run_id"] == "b04ef29994a24684a510e8528e61237d"
    assert latest["history_source"] == "legacy_router_ledger"
    assert inspected["history"] == "PARTIAL"
    assert inspected["model_ids"] == ["sealion coding"]
    assert inspected["provider_ids"] == ["sealion"]
    assert inspected["reservations"][0]["status"] == "CONSUMED"
    assert inspected["grants"][0]["calls_used"] == 1
    assert inspected["host_delivery"] == "UNKNOWN"


def test_other_models_do_not_inherit_sealion_legacy_evidence(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)

    result = query(str(db), {"evidence_review": "other model"})

    assert result["samples"] == 0
    assert result["legacy_execution_count"] == 0
    assert result["legacy_executions"] == []
    assert result["history"] == "PARTIAL"


def test_read_only_inspection_does_not_change_database_bytes_or_schema(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)
    before_hash = _sha256(db)
    with sqlite3.connect(db) as conn:
        before_tables = conn.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        before_version = conn.execute("PRAGMA schema_version").fetchone()[0]

    assert query(str(db), {"preferences": True})["policy"] == {}
    assert len(query(str(db), {"inventory": True})["catalog"]) == 2
    query(str(db), {"latest_run": True})
    query(str(db), {"inspect_run": "49cd9695dbe945879588eda857742f63"})
    query(str(db), {"evidence_review": "sealion coding"})

    with sqlite3.connect(db) as conn:
        after_tables = conn.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        after_version = conn.execute("PRAGMA schema_version").fetchone()[0]

    assert _sha256(db) == before_hash
    assert after_tables == before_tables
    assert after_version == before_version


def test_read_only_connection_enforces_query_only(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)
    conn = _connect_read_only(db)
    try:
        assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            conn.execute("CREATE TABLE should_not_exist (id INTEGER)")
    finally:
        conn.close()


def test_missing_history_remains_empty_without_schema_initialization(tmp_path):
    db = tmp_path / "router.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE catalog (model_id TEXT, provider TEXT)")
        conn.execute("INSERT INTO catalog VALUES ('m', 'p')")

    before_hash = _sha256(db)
    with sqlite3.connect(db) as conn:
        before_tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()

    result = query(str(db), {"latest_run": True})

    with sqlite3.connect(db) as conn:
        after_tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    assert result["history"] == "EMPTY"
    assert result["history_summary"]["host_runs_table"] == "ABSENT"
    assert result["history_summary"]["legacy_runs"] == 0
    assert _sha256(db) == before_hash
    assert after_tables == before_tables


def test_missing_database_is_not_created_by_inspection(tmp_path):
    db = tmp_path / "not-created" / "router.db"
    with pytest.raises(FileNotFoundError, match="does not exist"):
        query(str(db), {"inventory": True})
    assert not db.parent.exists()


def test_current_host_run_is_not_double_counted_as_legacy(tmp_path):
    db = tmp_path / "router.db"
    _legacy_db(db)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE host_runs (run TEXT PRIMARY KEY, fingerprint TEXT, report TEXT, context TEXT)"
        )
        conn.execute(
            "INSERT INTO host_runs VALUES (?, ?, ?, ?)",
            ("current-run", "fp", '{"task_outputs":{}}', '{"classes":{},"providers":{}}'),
        )
        conn.execute(
            "INSERT INTO quota_reservations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "reservation-current",
                "sealion",
                "current-run",
                "sealion coding",
                "2026-12-27T00:00:00Z",
                "2026-12-27T00:00:00Z",
                "2026-12-27T00:05:00Z",
                None,
                "UNKNOWN",
                "CONSUMED",
            ),
        )

    result = query(str(db), {"evidence_review": "sealion coding"})

    assert result["history"] == "MIXED"
    assert result["samples"] == 0
    assert result["legacy_execution_count"] == 2
    assert "current-run" not in {
        row["run_id"] for row in result["legacy_executions"]
    }
    latest = query(str(db), {"latest_run": True})
    assert latest["history"] == "MIXED"
    assert latest["latest_current_run"]["run_id"] == "current-run"
    assert latest["latest_legacy_run"]["run_id"] == "b04ef29994a24684a510e8528e61237d"
    assert latest["latest_run_order"] == "UNKNOWN_INCOMPARABLE_SOURCES"


def test_skill_worker_inspection_uses_read_only_legacy_history(tmp_path):
    home = tmp_path / "hermes-home"
    runtime_dir = home / "advanced-router-runtime"
    runtime_dir.mkdir(parents=True)
    db = runtime_dir / "router.db"
    _legacy_db(db)
    before_hash = _sha256(db)
    worker = (
        __import__("pathlib").Path(__file__).resolve().parents[1]
        / "skills"
        / "model-intelligence"
        / "worker.py"
    )
    env = os.environ.copy()
    env["HERMES_HOME"] = str(home)

    completed = subprocess.run(
        [sys.executable, str(worker)],
        input=json.dumps({"evidence_review": "sealion coding"}),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    payload = json.loads(completed.stdout)

    assert payload["history"] == "PARTIAL"
    assert payload["legacy_execution_count"] == 2
    assert _sha256(db) == before_hash
