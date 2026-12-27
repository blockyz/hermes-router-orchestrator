"""Actual separate-process SQLite concurrency tests. Simulated concurrency is not a substitute."""

import json
import multiprocessing as mp
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from router.scheduler import Scheduler


def _init_db(db_path):
    """Initialize a test database with catalog and capability_evidence."""
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS catalog (
            model_id TEXT PRIMARY KEY,
            provider TEXT,
            credential_identity TEXT,
            availability TEXT DEFAULT 'UNVERIFIED',
            live INTEGER DEFAULT 0,
            retired INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS capability_evidence (
            model_id TEXT PRIMARY KEY,
            capability_group TEXT,
            task_class TEXT,
            adapter TEXT,
            evidence_state TEXT DEFAULT 'UNVERIFIED',
            evidence_source TEXT
        );
        CREATE TABLE IF NOT EXISTS access_policy (
            model_id TEXT PRIMARY KEY,
            policy TEXT DEFAULT 'NORMAL'
        );
        CREATE TABLE IF NOT EXISTS quota_reservations (
            id TEXT PRIMARY KEY,
            quota_identity TEXT,
            run_id TEXT,
            model_id TEXT,
            estimated_requests INTEGER DEFAULT 1,
            reserved_at TEXT,
            expires_at TEXT,
            actual_usage TEXT,
            accounting_confidence TEXT,
            status TEXT DEFAULT 'RESERVED',
            dispatched_at TEXT,
            idempotency_key TEXT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS pool_calls (
            reservation TEXT PRIMARY KEY,
            finished REAL, rejected INTEGER DEFAULT 0, pool TEXT
        );
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            objective TEXT,
            state TEXT DEFAULT 'PENDING',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            parent_request_id TEXT,
            state TEXT DEFAULT 'PENDING',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id TEXT PRIMARY KEY,
            task_id TEXT,
            sequence INTEGER DEFAULT 1,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS model_invocations (
            id TEXT PRIMARY KEY,
            attempt_id TEXT,
            requested_model TEXT,
            resolved_model TEXT,
            provider TEXT,
            outcome TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS acceptances (
            task_id TEXT PRIMARY KEY,
            status TEXT
        );
    """)
    conn.commit()
    conn.close()


def worker_consume_reservation(db_path, reservation_id, result_queue, delay_s=0):
    """Worker process: consume a reservation."""
    time.sleep(delay_s)
    try:
        scheduler = Scheduler(db_path=db_path)
        result = scheduler.consume_reservation(reservation_id)
        result_queue.put(("consume", reservation_id, result, None))
    except (sqlite3.Error, ValueError, PermissionError) as e:
        result_queue.put(("consume", reservation_id, None, str(e)))


def worker_create_reservation(
    db_path, quota_identity, run_id, model_id, result_queue, delay_s=0
):
    """Worker process: create a reservation."""
    time.sleep(delay_s)
    try:
        scheduler = Scheduler(db_path=db_path)
        result = scheduler.create_reservation(
            quota_identity, run_id, model_id, idempotency_key="test-key-1"
        )
        result_queue.put(("create", result.get("reservation_id"), result, None))
    except (sqlite3.Error, ValueError, PermissionError) as e:
        result_queue.put(("create", None, None, str(e)))


def worker_claim_dispatch(db_path, reservation_id, result_queue, delay_s=0):
    """Worker process: claim dispatch."""
    time.sleep(delay_s)
    try:
        scheduler = Scheduler(db_path=db_path)
        import router.scheduler as module

        module.snapshot = lambda: {
            "allocations": {
                "test-pool": {
                    "observed_at": int(time.time()),
                    "width": 1,
                    "rpm": 1,
                    "remaining": 1,
                }
            }
        }
        scheduler.inventory_order = ("model-1",)
        result = scheduler.claim_dispatch(reservation_id)
        result_queue.put(("claim", reservation_id, result, None))
    except (sqlite3.Error, ValueError, PermissionError) as e:
        result_queue.put(("claim", reservation_id, None, str(e)))


def probe_concurrent_consume_same_reservation():
    """Two workers try to consume the same reservation concurrently."""
    db_path = tempfile.mktemp(suffix=".db")
    _init_db(db_path)

    scheduler = Scheduler(db_path=db_path)
    reservation = scheduler.create_reservation("test-pool", "run-1", "model-1")
    res_id = reservation["reservation_id"]

    result_queue = mp.Queue()
    p1 = mp.Process(
        target=worker_consume_reservation, args=(db_path, res_id, result_queue, 0)
    )
    p2 = mp.Process(
        target=worker_consume_reservation, args=(db_path, res_id, result_queue, 0.1)
    )

    p1.start()
    p2.start()
    p1.join()
    p2.join()

    assert p1.exitcode == p2.exitcode == 0
    results = [result_queue.get(timeout=5) for _ in range(2)]

    conn = sqlite3.connect(db_path)
    final_status = conn.execute(
        "SELECT status FROM quota_reservations WHERE id=?", (res_id,)
    ).fetchone()[0]
    conn.close()

    os.unlink(db_path)

    # One should succeed (CONSUMED), one should fail (not RESERVED)
    successes = [r for r in results if r[2] is not None]
    failures = [r for r in results if r[3] is not None]

    return {
        "test": "concurrent_consume_same_reservation",
        "reservation_id": res_id,
        "final_status": final_status,
        "successes": len(successes),
        "failures": len(failures),
        "results": results,
        "pass": len(successes) == 1
        and len(failures) == 1
        and final_status == "CONSUMED",
    }


def probe_concurrent_create_same_idempotency_key():
    """Two workers create reservations with the same idempotency key concurrently."""
    db_path = tempfile.mktemp(suffix=".db")
    _init_db(db_path)

    result_queue = mp.Queue()
    idem_key = "test-key-1"

    p1 = mp.Process(
        target=worker_create_reservation,
        args=(db_path, "test-pool", "run-1", "model-1", result_queue, 0),
    )
    p2 = mp.Process(
        target=worker_create_reservation,
        args=(db_path, "test-pool", "run-1", "model-1", result_queue, 0.1),
    )

    p1.start()
    p2.start()
    p1.join()
    p2.join()

    assert p1.exitcode == p2.exitcode == 0
    results = [result_queue.get(timeout=5) for _ in range(2)]

    conn = sqlite3.connect(db_path)
    count = conn.execute(
        "SELECT COUNT(*) FROM quota_reservations WHERE idempotency_key=?", (idem_key,)
    ).fetchone()[0]
    conn.close()

    os.unlink(db_path)

    # Both should succeed (idempotent), but only one record created
    return {
        "test": "concurrent_create_same_idempotency_key",
        "idempotency_key": idem_key,
        "record_count": count,
        "results": results,
        "pass": count == 1 and all(r[2] is not None for r in results),
    }


def probe_concurrent_claim_same_reservation():
    """Two workers claim dispatch on the same reservation concurrently."""
    db_path = tempfile.mktemp(suffix=".db")
    _init_db(db_path)

    scheduler = Scheduler(db_path=db_path)
    reservation = scheduler.create_reservation("test-pool", "run-1", "model-1")
    res_id = reservation["reservation_id"]

    result_queue = mp.Queue()
    p1 = mp.Process(
        target=worker_claim_dispatch, args=(db_path, res_id, result_queue, 0)
    )
    p2 = mp.Process(
        target=worker_claim_dispatch, args=(db_path, res_id, result_queue, 0.1)
    )

    p1.start()
    p2.start()
    p1.join()
    p2.join()

    assert p1.exitcode == p2.exitcode == 0
    results = [result_queue.get(timeout=5) for _ in range(2)]

    conn = sqlite3.connect(db_path)
    dispatched = conn.execute(
        "SELECT dispatched_at FROM quota_reservations WHERE id=?", (res_id,)
    ).fetchone()[0]
    pool_call_count = conn.execute(
        "SELECT COUNT(*) FROM pool_calls WHERE reservation=?", (res_id,)
    ).fetchone()[0]
    conn.close()

    os.unlink(db_path)

    # Both should succeed (idempotent), one dispatched_at, one pool_call
    return {
        "test": "concurrent_claim_same_reservation",
        "reservation_id": res_id,
        "dispatched_at": dispatched,
        "pool_call_count": pool_call_count,
        "results": results,
        "pass": dispatched is not None
        and pool_call_count == 1
        and all(r[2] is not None for r in results),
    }


def test_concurrent_consume_same_reservation():
    assert probe_concurrent_consume_same_reservation()["pass"]


def test_concurrent_create_same_idempotency_key():
    result = probe_concurrent_create_same_idempotency_key()
    assert (
        result["pass"] and len({r[2]["reservation_id"] for r in result["results"]}) == 1
    )


def test_concurrent_claim_same_reservation():
    result = probe_concurrent_claim_same_reservation()
    assert (
        result["pass"]
        and sum(r[2]["already_dispatched"] for r in result["results"]) == 1
    )


def main():
    tests = [
        probe_concurrent_consume_same_reservation,
        probe_concurrent_create_same_idempotency_key,
        probe_concurrent_claim_same_reservation,
    ]

    results = []
    for test in tests:
        print(f"Running {test.__name__}...")
        result = test()
        results.append(result)
        status = "PASS" if result["pass"] else "FAIL"
        print(f"  {test.__name__}: {status}")
        print(json.dumps(result, indent=2))

    all_pass = all(r["pass"] for r in results)
    print(f"\nOverall: {'PASS' if all_pass else 'FAIL'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
