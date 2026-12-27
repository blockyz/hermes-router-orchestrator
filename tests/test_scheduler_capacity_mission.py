"""Mission regressions for reservation exposure and unknown-outcome settlement."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from router.scheduler import Scheduler


def _required(row: dict | None) -> dict:
    assert row is not None
    return row


def _schema(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE quota_reservations (
            id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT, model_id TEXT,
            estimated_requests INTEGER, reserved_at TEXT, expires_at TEXT,
            actual_usage TEXT, accounting_confidence TEXT, status TEXT,
            idempotency_key TEXT UNIQUE, dispatched_at TEXT
        );
        CREATE TABLE pool_calls (
            reservation TEXT PRIMARY KEY, pool TEXT NOT NULL,
            finished REAL, rejected INTEGER DEFAULT 0
        );
        """
    )
    conn.commit()
    conn.close()


def _allocation(width: int, rpm: int = 2) -> dict:
    return {
        "allocations": {
            "shared": {
                "observed_at": __import__("time").time().__int__(),
                "remaining": rpm,
                "rpm": rpm,
                "width": width,
            }
        }
    }


def test_two_reserved_calls_at_width_two_each_claim_once(
    monkeypatch, tmp_path: Path
) -> None:
    """A claimed call moves from reservation exposure to one pool-call exposure."""
    db = tmp_path / "router.db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: _allocation(width=2))
    scheduler = Scheduler(str(db))
    scheduler.inventory_order = ("model",)

    first = scheduler.create_reservation("shared", "run-a", "model")
    second = scheduler.create_reservation("shared", "run-b", "model")

    assert (
        _required(scheduler.claim_dispatch(first["reservation_id"]))[
            "already_dispatched"
        ]
        is False
    )
    assert (
        _required(scheduler.claim_dispatch(second["reservation_id"]))[
            "already_dispatched"
        ]
        is False
    )

    conn = sqlite3.connect(db)
    try:
        assert conn.execute("SELECT COUNT(*) FROM pool_calls").fetchone()[0] == 2
        assert (
            scheduler._active_count(
                conn,
                "shared",
                __import__("datetime").datetime.now(__import__("datetime").UTC),
            )
            == 0
        )
    finally:
        conn.close()


def test_claim_revalidates_lowered_concurrency_without_double_counting(
    monkeypatch, tmp_path: Path
) -> None:
    """A second reservation is refused if capacity falls after admission."""
    db = tmp_path / "router.db"
    _schema(db)
    state = {"width": 2}
    monkeypatch.setattr(
        "router.scheduler.snapshot", lambda: _allocation(width=state["width"])
    )
    scheduler = Scheduler(str(db))
    scheduler.inventory_order = ("model",)
    first = scheduler.create_reservation("shared", "run-a", "model")
    second = scheduler.create_reservation("shared", "run-b", "model")

    assert (
        _required(scheduler.claim_dispatch(first["reservation_id"]))[
            "already_dispatched"
        ]
        is False
    )
    state["width"] = 1
    with pytest.raises(ValueError, match="Pool allocation no longer available"):
        scheduler.claim_dispatch(second["reservation_id"])

    conn = sqlite3.connect(db)
    try:
        assert conn.execute("SELECT COUNT(*) FROM pool_calls").fetchone()[0] == 1
        assert (
            conn.execute(
                "SELECT dispatched_at FROM quota_reservations WHERE id=?",
                (second["reservation_id"],),
            ).fetchone()[0]
            is None
        )
    finally:
        conn.close()


def test_unknown_reconciliation_is_idempotent_and_releases_held_capacity(
    monkeypatch, tmp_path: Path
) -> None:
    db = tmp_path / "router.db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: _allocation(width=2))
    scheduler = Scheduler(str(db))
    scheduler.inventory_order = ("model",)
    reservation = scheduler.create_reservation("shared", "run-a", "model")
    scheduler.claim_dispatch(reservation["reservation_id"])
    scheduler.mark_unknown_outcome(reservation["reservation_id"])

    assert (
        _required(
            scheduler.reconcile_unknown_outcome(
                reservation["reservation_id"], "RELEASED", evidence="confirmed not sent"
            )
        )["status"]
        == "RELEASED"
    )
    assert (
        _required(
            scheduler.reconcile_unknown_outcome(
                reservation["reservation_id"], "RELEASED"
            )
        )["reconciled"]
        is True
    )

    conn = sqlite3.connect(db)
    try:
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM pool_calls WHERE reservation=?",
                (reservation["reservation_id"],),
            ).fetchone()[0]
            == 0
        )
        assert (
            conn.execute(
                "SELECT status FROM quota_reservations WHERE id=?",
                (reservation["reservation_id"],),
            ).fetchone()[0]
            == "RELEASED"
        )
    finally:
        conn.close()


def test_expired_pending_then_shared_alias_and_settlement(monkeypatch, tmp_path):
    db = tmp_path / "ledger.db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: _allocation(2))
    sc = Scheduler(str(db))
    sc.inventory_order = ("a", "b")
    sc.create_reservation("shared", "old", "a", ttl_seconds=-1)
    rid = sc.create_reservation("shared", "first", "a")["reservation_id"]
    sc.claim_dispatch(rid)
    bid = sc.create_reservation("shared", "second", "b")["reservation_id"]
    sc.claim_dispatch(bid)
    sc.mark_unknown_outcome(rid)
    with pytest.raises(ValueError):
        sc.reconcile_unknown_outcome(rid, "CONSUMED")
    for _ in range(2):
        sc.reconcile_unknown_outcome(
            rid, "CONSUMED", evidence="operator confirmed charge #42"
        )
    with sqlite3.connect(db) as c:
        assert c.execute(
            "SELECT finished,actual_usage FROM pool_calls JOIN quota_reservations ON reservation=id WHERE id=?",
            (rid,),
        ).fetchone() == (pytest.approx(__import__("time").time(), abs=3, rel=0), None)
    with pytest.raises(PermissionError):
        sc.create_reservation("shared", "third", "b")


def test_documented_window_never_shortens_local_floor(monkeypatch, tmp_path):
    import time

    from router import capacity

    now = int(time.time())
    row = {
        "provider": "p",
        "shared_quota_group": "shared",
        "capacity": {
            "remaining": 4,
            "rpm": 1,
            "observed_at": now,
            "source": "operator",
            "window_seconds": 120,
            "count_basis": "request",
        },
    }
    limits = capacity.allocations([row])
    assert limits["shared"]["window_seconds"] == 120
    db = tmp_path / "db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: {"allocations": limits})
    sc = Scheduler(str(db))
    sc.inventory_order = ("a",)
    rid = sc.create_reservation("shared", "a", "a")["reservation_id"]
    sc.claim_dispatch(rid)
    sc.finish_call(rid, 200, True)
    sc.consume_reservation(rid)
    monkeypatch.setattr(capacity, "time", type("Clock", (), {"time": lambda: now + 70}))
    with pytest.raises(PermissionError):
        sc.create_reservation("shared", "b", "a")
    row["capacity"]["count_basis"] = "tokens"
    assert not capacity.allocations([row])
