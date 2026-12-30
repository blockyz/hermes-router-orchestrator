"""Accounting regressions: false current-process send is not historical no-send."""
import sqlite3

import pytest

from router.scheduler import Scheduler
from tests.test_scheduler_capacity_mission import _allocation, _schema


@pytest.mark.parametrize("settled", [False, True])
def test_finish_cannot_erase_prior_claim_on_recovery(tmp_path, monkeypatch, settled):
    db = tmp_path / "ledger.db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: _allocation(2))
    sc = Scheduler(str(db))
    sc.inventory_order = ("model",)
    rid = sc.create_reservation("shared", "unique-run", "model")["reservation_id"]
    sc.claim_dispatch(rid)
    if settled:
        sc.consume_reservation(rid)
        sc.finish_call(rid, 200, True)
    else:
        sc.mark_unknown_outcome(rid)
    with sqlite3.connect(db) as conn:
        before = conn.execute("SELECT * FROM pool_calls").fetchall()
    sc.finish_call(rid, None, False)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT * FROM pool_calls").fetchall() == before


def test_consumption_closes_pool_before_next_parallel_claim(tmp_path, monkeypatch):
    db = tmp_path / "ledger.db"
    _schema(db)
    monkeypatch.setattr("router.scheduler.snapshot", lambda: _allocation(2))
    scheduler = Scheduler(str(db))
    scheduler.inventory_order = ("model",)
    first = scheduler.create_reservation("shared", "alpha", "model")["reservation_id"]
    scheduler.claim_dispatch(first)
    second = scheduler.create_reservation("shared", "beta", "model")["reservation_id"]
    scheduler.consume_reservation(first)
    # Interleave beta before the executor's later finish_call(200, True).
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT finished FROM pool_calls WHERE reservation=?", (first,)).fetchone()[0] is not None
    scheduler.claim_dispatch(second)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT dispatched_at FROM quota_reservations WHERE id=?", (second,)).fetchone()[0] is not None
