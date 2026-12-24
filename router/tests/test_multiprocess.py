"""Multi-process SQLite Reservation - Phase 2.2C.1R.3. RECREATED."""
import multiprocessing as mp
import os
import sqlite3
import tempfile
from datetime import UTC, datetime, timedelta


def setup_db(db):
    c=sqlite3.connect(db)
    c.execute("CREATE TABLE quota_reservations (id INTEGER PRIMARY KEY AUTOINCREMENT,quota_identity TEXT,run_id TEXT,model_id TEXT,estimated_requests INTEGER,reserved_at TEXT,expires_at TEXT,actual_usage TEXT,accounting_confidence TEXT,status TEXT)")
    c.commit(); c.close()

def worker(db,qi,rid,mid,q):
    try:
        c=sqlite3.connect(db)
        c.execute("BEGIN IMMEDIATE")
        active=c.execute("SELECT COUNT(*) FROM quota_reservations WHERE quota_identity=? AND status='RESERVED' AND expires_at>?",(qi,datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))).fetchone()[0]
        if active<3:
            now=datetime.now(UTC); exp=now+timedelta(seconds=300)
            c.execute("INSERT INTO quota_reservations (quota_identity,run_id,model_id,estimated_requests,reserved_at,expires_at,actual_usage,accounting_confidence,status) VALUES (?,?,?,?,?,?,?,?,'RESERVED')",(qi,rid,mid,1,now.strftime("%Y-%m-%dT%H:%M:%SZ"),exp.strftime("%Y-%m-%dT%H:%M:%SZ"),None,"UNKNOWN"))
            c.execute("COMMIT"); q.put(("success",rid))
        else:
            c.execute("ROLLBACK"); q.put(("rejected",rid))
    except Exception as e:  # noqa: BLE001 - capture worker exception
        try: c.execute("ROLLBACK")
        except Exception: pass  # noqa: BLE001,S110 - cleanup must not fail
        q.put(("error",str(e)))
    finally: c.close()

def test_multiprocess_reservations():
    """Test multi-process reservation creation."""
    db = tempfile.mktemp(suffix=".db")
    setup_db(db)
    try:
        processes = []
        queue = mp.Queue()
        for i in range(5):
            p = mp.Process(target=worker, args=(db, "quota-A", f"run-{i}", f"model-{i}", queue))
            processes.append(p)
            p.start()
        for p in processes:
            p.join(timeout=30)
        results = []
        while not queue.empty():
            results.append(queue.get())
        # At least some should succeed
        successes = [r for r in results if r[0] == "success"]
        assert len(successes) >= 1, f"Expected at least 1 success, got {len(successes)}"
    finally:
        os.remove(db)
