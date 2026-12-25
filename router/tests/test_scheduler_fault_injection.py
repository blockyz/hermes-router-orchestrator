"""Scheduler reservation transaction/connection fault injection tests.

Mirrors router/tests/test_grant_concurrency.py::TestGrantFaultInjection, but for
the Scheduler's reservation methods. The pre-fix implementations used manual
ROLLBACK/close with no try/finally, so a mid-transaction SQL failure leaked the
connection and left the transaction open. The _transaction() context manager now
guarantees: exactly one connection created and closed, ROLLBACK only when a
transaction is active, primary exception preserved, and cleanup failures chained.

These tests are deterministic (monkeypatched sqlite3.connect) and assert the
commit/rollback/close counts plus exception chaining for each failure class.
"""
import os
import sqlite3
import sys
from pathlib import Path as _ProjectPath

import pytest

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.append(_PROJECT + "/router")

from scheduler import Scheduler

_ORIG_CONNECT = sqlite3.connect


@pytest.fixture
def isolated_db(tmp_path):
    """Create an isolated database with the canonical quota_reservations schema."""
    test_db = tmp_path / "test_scheduler.db"
    conn = _ORIG_CONNECT(str(test_db))
    conn.execute("""CREATE TABLE quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
        reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
        accounting_confidence TEXT, status TEXT, idempotency_key TEXT UNIQUE,
        dispatched_at TEXT
    )""")
    conn.commit()
    conn.close()
    return str(test_db)


def _seed_reservation(db, res_id, status="RESERVED", dispatched_at=None):
    """Pre-create a reservation row using the real (unpatched) connect."""
    conn = _ORIG_CONNECT(db)
    conn.execute(
        "INSERT INTO quota_reservations (id, quota_identity, run_id, model_id, "
        "estimated_requests, reserved_at, expires_at, status, dispatched_at) "
        "VALUES (?,?,?,?,1,'2026-01-01T00:00:00Z','2026-12-31T00:00:00Z',?,?)",
        (res_id, "cred-A", "run-1", "model-1", status, dispatched_at))
    conn.commit()
    conn.close()


def _make_failing_connect(fail_sql=None, fail_message="SQL failed",
                          fail_on_close=False, fail_on_begin=False,
                          fail_on_connect=False, counts=None):
    """Build a sqlite3.connect replacement that fails on the chosen operation.

    counts (optional dict) tracks commit/rollback/close counts on the wrapper.
    """
    if fail_on_connect:
        def failing_connect(*args, **kwargs):
            raise sqlite3.Error(fail_message)
        return failing_connect

    def __init__(self, *args, **kwargs):
        self._conn = _ORIG_CONNECT(*args, **kwargs)

    def execute(self, *args, **kwargs):
        sql = args[0] if args else ""
        if fail_on_begin and sql == "BEGIN IMMEDIATE":
            raise sqlite3.Error(fail_message)
        if fail_sql is not None and sql.startswith(fail_sql):
            raise sqlite3.Error(fail_message)
        if counts is not None:
            if sql == "COMMIT":
                counts["commit"] += 1
            elif sql == "ROLLBACK":
                counts["rollback"] += 1
        return self._conn.execute(*args, **kwargs)

    def close(self):
        if counts is not None:
            counts["close"] += 1
        if fail_on_close:
            raise sqlite3.Error("Close failed")
        self._conn.close()

    def __getattr__(self, name):
        return getattr(self._conn, name)

    return type("FailingConnection", (), {"__init__": __init__,
                                          "execute": execute,
                                          "close": close,
                                          "__getattr__": __getattr__})


@pytest.fixture
def counts():
    return {"commit": 0, "rollback": 0, "close": 0}


@pytest.fixture
def patch_connect(monkeypatch, counts):
    """Patch sqlite3.connect to return a failing wrapper; records counts."""
    def _patch(fail_sql=None, fail_message="SQL failed", fail_on_close=False,
               fail_on_begin=False, fail_on_connect=False):
        cls = _make_failing_connect(fail_sql=fail_sql, fail_message=fail_message,
                                    fail_on_close=fail_on_close,
                                    fail_on_begin=fail_on_begin,
                                    fail_on_connect=fail_on_connect, counts=counts)
        monkeypatch.setattr(sqlite3, "connect", cls)
        return counts
    return _patch


class TestSchedulerReservationFaultInjection:
    """Deterministic fault injection for Scheduler reservation transactions."""

    def test_connection_creation_failure_propagates_no_close(self, isolated_db, patch_connect, counts):
        """Connection creation failure propagates; no close attempted."""
        _seed_reservation(isolated_db, "r1")
        patch_connect(fail_on_connect=True, fail_message="Connection creation failed")
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="Connection creation failed"):
            s.consume_reservation("r1")
        # No connection was created, so no close was attempted.
        assert counts["close"] == 0

    def test_begin_immediate_failure_connection_closed_no_rollback(self, isolated_db, patch_connect, counts):
        """BEGIN IMMEDIATE failure: connection closed, no rollback."""
        _seed_reservation(isolated_db, "r1")
        patch_connect(fail_on_begin=True, fail_message="BEGIN IMMEDIATE failed")
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="BEGIN IMMEDIATE failed"):
            s.consume_reservation("r1")
        assert counts["close"] == 1, f"Expected 1 close, got {counts['close']}"
        assert counts["rollback"] == 0, "No rollback should be attempted"

    def test_sql_failure_during_transaction_rollback_attempted(self, isolated_db, patch_connect, counts):
        """SQL failure mid-transaction: rollback attempted, connection closed."""
        _seed_reservation(isolated_db, "r1")
        patch_connect(fail_sql="UPDATE quota_reservations SET status='CONSUMED'",
                      fail_message="SQL execution failed mid-transaction")
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="SQL execution failed"):
            s.consume_reservation("r1")
        assert counts["rollback"] == 1, "Rollback should be attempted"
        assert counts["close"] == 1, "Connection should be closed"

    def test_rollback_failure_preserves_primary_exception(self, isolated_db, monkeypatch):
        """Rollback failure: primary exception preserved, rollback failure chained."""
        _seed_reservation(isolated_db, "r1")

        class _RollbackFails:
            def __init__(self, *args, **kwargs):
                self._conn = _ORIG_CONNECT(*args, **kwargs)
            def execute(self, *args, **kwargs):
                sql = args[0] if args else ""
                if sql.startswith("UPDATE quota_reservations SET status='CONSUMED'"):
                    raise sqlite3.Error("Primary SQL failure")
                if sql == "ROLLBACK":
                    raise sqlite3.Error("Rollback also failed")
                return self._conn.execute(*args, **kwargs)
            def close(self):
                self._conn.close()
            def __getattr__(self, name):
                return getattr(self._conn, name)
        monkeypatch.setattr(sqlite3, "connect", _RollbackFails)

        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="Primary SQL failure") as ctx:
            s.consume_reservation("r1")
        assert ctx.value.__cause__ is not None
        assert "Rollback also failed" in str(ctx.value.__cause__)

    def test_commit_failure_does_not_return_success(self, isolated_db, monkeypatch):
        """Commit failure: operation does not return success."""
        _seed_reservation(isolated_db, "r1")
        cls = _make_failing_connect(fail_sql="COMMIT", fail_message="Commit failed")
        monkeypatch.setattr(sqlite3, "connect", cls)
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="Commit failed"):
            s.consume_reservation("r1")

    def test_close_failure_preserves_primary_exception(self, isolated_db, patch_connect, counts):
        """Close failure: primary exception preserved, close failure chained."""
        _seed_reservation(isolated_db, "r1")
        patch_connect(fail_sql="UPDATE quota_reservations SET status='CONSUMED'",
                      fail_message="Primary SQL failure", fail_on_close=True)
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="Primary SQL failure") as ctx:
            s.consume_reservation("r1")
        assert ctx.value.__cause__ is not None
        assert "Close failed" in str(ctx.value.__cause__)

    def test_successful_lifecycle_exactly_one_commit_no_rollback(self, isolated_db, patch_connect, counts):
        """Successful lifecycle: exactly one commit, no rollback, one close."""
        _seed_reservation(isolated_db, "r1")
        patch_connect()  # no failure
        s = Scheduler(isolated_db)
        result = s.consume_reservation("r1")
        assert result == {"reservation_id": "r1", "status": "CONSUMED"}
        assert counts["commit"] == 1, f"Expected 1 commit, got {counts['commit']}"
        assert counts["rollback"] == 0, "No rollback after successful commit"
        assert counts["close"] == 1, f"Expected 1 close, got {counts['close']}"


class TestSchedulerDispatchFaultInjection:
    """Fault injection for the durable dispatch claim path."""

    def test_claim_dispatch_sql_failure_rollback_and_close(self, isolated_db, patch_connect, counts):
        """claim_dispatch SQL failure: rollback attempted, connection closed."""
        _seed_reservation(isolated_db, "r1", status="RESERVED")
        patch_connect(fail_sql="UPDATE quota_reservations SET dispatched_at",
                      fail_message="dispatch UPDATE failed")
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="dispatch UPDATE failed"):
            s.claim_dispatch("r1")
        assert counts["rollback"] == 1
        assert counts["close"] == 1

    def test_claim_dispatch_already_dispatched_idempotent(self, isolated_db):
        """claim_dispatch on an already-dispatched reservation returns idempotently."""
        _seed_reservation(isolated_db, "r1", status="RESERVED",
                          dispatched_at="2026-01-01T00:00:00Z")
        s = Scheduler(isolated_db)
        result = s.claim_dispatch("r1")
        assert result["already_dispatched"] is True
        assert result["dispatched_at"] == "2026-01-01T00:00:00Z"

    def test_mark_unknown_outcome_sql_failure_rollback_and_close(self, isolated_db, patch_connect, counts):
        """mark_unknown_outcome SQL failure: rollback attempted, connection closed."""
        _seed_reservation(isolated_db, "r1", status="RESERVED")
        patch_connect(fail_sql="UPDATE quota_reservations SET status='UNKNOWN_OUTCOME'",
                      fail_message="unknown UPDATE failed")
        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="unknown UPDATE failed"):
            s.mark_unknown_outcome("r1")
        assert counts["rollback"] == 1
        assert counts["close"] == 1


class TestSchedulerConnectionLeakRegression:
    """Regression: a mid-transaction SQL failure must close the connection.

    Before the _transaction() hardening, a failed UPDATE left the connection
    open (leaked) and the transaction active, locking the DB file. These tests
    fail against the previous implementation and pass after the fix.
    """

    def test_mid_transaction_failure_closes_connection(self, isolated_db, monkeypatch):
        _seed_reservation(isolated_db, "r1", status="RESERVED")
        closed = []

        class _LeakProbe:
            def __init__(self, *args, **kwargs):
                self._conn = _ORIG_CONNECT(*args, **kwargs)
            def execute(self, *args, **kwargs):
                sql = args[0] if args else ""
                if sql.startswith("UPDATE quota_reservations SET status='CONSUMED'"):
                    raise sqlite3.Error("simulated disk-full on UPDATE")
                return self._conn.execute(*args, **kwargs)
            def close(self):
                closed.append(1)
                self._conn.close()
            def __getattr__(self, name):
                return getattr(self._conn, name)
        monkeypatch.setattr(sqlite3, "connect", _LeakProbe)

        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="simulated disk-full"):
            s.consume_reservation("r1")

        # Exactly one close: the connection is not leaked.
        assert len(closed) == 1, f"Expected connection closed exactly once, got {len(closed)}"

    def test_mid_transaction_failure_db_file_released(self, isolated_db, monkeypatch):
        """The DB file must be releasable after a mid-transaction failure.

        A leaked connection holds the file open; on Windows, os.remove then
        raises PermissionError (WinError 32). Removing the file cleanly proves
        no connection leaked.
        """
        _seed_reservation(isolated_db, "r1", status="RESERVED")

        class _LeakProbe:
            def __init__(self, *args, **kwargs):
                self._conn = _ORIG_CONNECT(*args, **kwargs)
            def execute(self, *args, **kwargs):
                sql = args[0] if args else ""
                if sql.startswith("UPDATE quota_reservations SET status='CONSUMED'"):
                    raise sqlite3.Error("simulated disk-full on UPDATE")
                return self._conn.execute(*args, **kwargs)
            def close(self):
                self._conn.close()
            def __getattr__(self, name):
                return getattr(self._conn, name)
        monkeypatch.setattr(sqlite3, "connect", _LeakProbe)

        s = Scheduler(isolated_db)
        with pytest.raises(sqlite3.Error, match="simulated disk-full"):
            s.consume_reservation("r1")
        # If a connection leaked, this fails with PermissionError on Windows.
        os.remove(isolated_db)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
