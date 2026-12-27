"""Process termination/restart test: reconstruct execution report exclusively from durable Ledger."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from router import registry
from router.scheduler import Scheduler


def _init_db(db_path):
    """Initialize a test database."""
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
            idempotency_key TEXT
        );
        CREATE TABLE IF NOT EXISTS pool_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation TEXT,
            pool TEXT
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


def run_scheduler_operation(db_path, operation, args, inventory_order=None):
    """Run a scheduler operation in a separate process."""
    inventory_setup = f"scheduler.inventory_order = {inventory_order!r}" if inventory_order else ""
    script = f"""
import sys
import json
sys.path.insert(0, r'{REPO_ROOT}')
from router.scheduler import Scheduler
scheduler = Scheduler(db_path=r'{db_path}')
{inventory_setup}
result = scheduler.{operation}({args})
print(json.dumps(result))
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    if result.returncode != 0:
        return {"error": result.stderr}
    return json.loads(result.stdout)


def reconstruct_report(db_path, run_id):
    """Reconstruct an execution report exclusively from the durable Ledger."""
    conn = sqlite3.connect(db_path)
    try:
        run = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if not run:
            return {"error": f"Run not found: {run_id}"}
        
        tasks = conn.execute("SELECT * FROM tasks WHERE parent_request_id = ?", (run_id,)).fetchall()
        report = {
            "run_id": run_id,
            "state": run[2],
            "created_at": run[3],
            "tasks": []
        }
        
        for t in tasks:
            task_id = t[0]
            attempts = conn.execute("SELECT * FROM attempts WHERE task_id = ?", (task_id,)).fetchall()
            invocations = []
            for a in attempts:
                invs = conn.execute("SELECT * FROM model_invocations WHERE attempt_id = ?", (a[0],)).fetchall()
                invocations.extend(invs)
            
            acceptance = conn.execute("SELECT status FROM acceptances WHERE task_id = ?", (task_id,)).fetchone()
            reservations = conn.execute("""
                SELECT id, quota_identity, status, dispatched_at 
                FROM quota_reservations 
                WHERE run_id = ?
            """, (run_id,)).fetchall()
            pool_calls = conn.execute("""
                SELECT pc.id, pc.reservation, pc.pool 
                FROM pool_calls pc
                JOIN quota_reservations qr ON pc.reservation = qr.id
                WHERE qr.run_id = ?
            """, (run_id,)).fetchall()
            
            report["tasks"].append({
                "task_id": task_id,
                "state": t[2],
                "attempts": len(attempts),
                "invocations": len(invocations),
                "acceptance": acceptance[0] if acceptance else None,
                "reservations": [{"id": r[0], "pool": r[1], "status": r[2], "dispatched": r[3]} for r in reservations],
                "pool_calls": [{"id": p[0], "reservation": p[1], "pool": p[2]} for p in pool_calls]
            })
        
        return report
    finally:
        conn.close()


def main():
    db_path = tempfile.mktemp(suffix=".db")
    _init_db(db_path)
    
    run_id = "test-restart-run"
    
    # Create run record first
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO runs (run_id, objective, state, created_at) VALUES (?, ?, ?, ?)",
                 (run_id, "Test objective", "RUNNING", datetime.now(UTC).isoformat()))
    task_id = "task-1"
    conn.execute("INSERT INTO tasks (id, parent_request_id, state, created_at) VALUES (?, ?, ?, ?)",
                 (task_id, run_id, "RUNNING", datetime.now(UTC).isoformat()))
    conn.commit()
    conn.close()
    
    # Process 1: Create reservation
    print("Process 1: Creating reservation...")
    result1 = run_scheduler_operation(db_path, "create_reservation", "'test-pool', 'test-restart-run', 'model-1'")
    print(f"  Reservation: {json.dumps(result1, indent=2)}")
    
    # Simulate process termination
    print("Simulating process termination...")
    
    # Process 2: Claim dispatch (after "restart")
    print("Process 2: Claiming dispatch...")
    res_id = result1.get("reservation_id")
    result2 = run_scheduler_operation(db_path, "claim_dispatch", f"'{res_id}'")
    print(f"  Claim: {json.dumps(result2, indent=2)}")
    
    # Process 3: Reconstruct report (after "restart")
    print("Process 3: Reconstructing report from durable Ledger...")
    report = reconstruct_report(db_path, run_id)
    print(f"  Report: {json.dumps(report, indent=2)}")
    
    # Verify reconstruction
    conn = sqlite3.connect(db_path)
    reservation_status = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (res_id,)).fetchone()
    dispatched_at = conn.execute("SELECT dispatched_at FROM quota_reservations WHERE id=?", (res_id,)).fetchone()
    pool_call_count = conn.execute("SELECT COUNT(*) FROM pool_calls WHERE reservation=?", (res_id,)).fetchone()[0]
    conn.close()
    
    os.unlink(db_path)
    
    # Verify (pool_calls may be 0 without inventory_order)
    pass_conditions = [
        reservation_status is not None,
        dispatched_at is not None,
        len(report["tasks"]) > 0,
        report["tasks"][0]["reservations"][0]["dispatched"] is not None
    ]
    
    result = {
        "test": "process_termination_restart_reconstruction",
        "run_id": run_id,
        "reservation_id": res_id,
        "reservation_status": reservation_status,
        "dispatched_at": dispatched_at,
        "pool_call_count": pool_call_count,
        "report_reconstructed": len(report.get("tasks", [])) > 0,
        "pass": all(pass_conditions)
    }
    
    print(f"\nOverall: {'PASS' if result['pass'] else 'FAIL'}")
    print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
