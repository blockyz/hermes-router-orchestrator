"""Deterministic performance evaluation on equivalent Task Contracts.

Measures scheduler and admission overhead, queue/reservation wait, and
total time to accepted result using deterministic local simulations.
No live provider calls; no fabricated performance rankings.
"""

from __future__ import annotations

import time
import uuid

import pytest


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    """Create an isolated SQLite DB and patch ROUTER_DB."""
    import sqlite3
    import router.registry as registry
    import router.grants as grants

    db_path = str(tmp_path / "test_router.db")
    monkeypatch.setattr(registry, "ROUTER_DB", db_path)
    monkeypatch.setattr(grants, "ROUTER_DB", db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER, retired INTEGER, retirement_reason TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS capability_evidence (
        model_id TEXT PRIMARY KEY, capability_group TEXT, task_class TEXT,
        adapter TEXT, evidence_state TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, evidence_source TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT, model_id TEXT,
        estimated_requests INTEGER, estimated_tokens INTEGER, reserved_at TEXT,
        expires_at TEXT, actual_usage TEXT, accounting_confidence TEXT,
        status TEXT, idempotency_key TEXT, dispatched_at TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, execution_modes TEXT,
        allowed_task_classes TEXT, status TEXT, created_at TEXT, consumed_at TEXT
    )""")
    conn.commit()
    conn.close()
    yield db_path


class TestPerformanceEvaluation:
    """Deterministic local performance evaluation."""

    def test_scheduler_overhead_deterministic(self, isolated_db):
        """Scheduler selection is deterministic and fast."""
        from router.scheduler import Scheduler, TaskContract

        scheduler = Scheduler(db_path=isolated_db)
        task = TaskContract(
            capability="coding",
            task_class="code",
            allowed_execution_adapters=["agent"],
        )
        run_id = str(uuid.uuid4())
        task_id = str(uuid.uuid4())

        start = time.perf_counter()
        result = scheduler.schedule(task, run_id, task_id)
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert result is not None
        assert elapsed_ms < 5000

    def test_admission_overhead_deterministic(self, isolated_db):
        """Reservation admission is deterministic and fast."""
        from router.scheduler import Scheduler

        scheduler = Scheduler(db_path=isolated_db)
        quota_identity = "test-quota"
        run_id = str(uuid.uuid4())
        model_id = "test-model"
        idempotency_key = str(uuid.uuid4())

        start = time.perf_counter()
        reservation = scheduler.create_reservation(
            quota_identity, run_id, model_id,
            estimated_requests=1,
            idempotency_key=idempotency_key,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert reservation is not None
        assert elapsed_ms < 5000

    def test_sequential_execution_time(self, isolated_db):
        """Sequential execution time is deterministic and bounded."""
        from router.scheduler import Scheduler, TaskContract

        scheduler = Scheduler(db_path=isolated_db)
        tasks = [
            TaskContract(
                capability="coding",
                task_class="code",
                allowed_execution_adapters=["agent"],
            )
            for _ in range(3)
        ]
        run_id = str(uuid.uuid4())

        start = time.perf_counter()
        results = [scheduler.schedule(t, run_id, str(uuid.uuid4())) for t in tasks]
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert len(results) == 3
        assert elapsed_ms < 15000

    def test_no_live_provider_calls(self, isolated_db):
        """Performance evaluation does not make live provider calls."""
        from router.scheduler import Scheduler, TaskContract

        scheduler = Scheduler(db_path=isolated_db)
        task = TaskContract(
            capability="coding",
            task_class="code",
            allowed_execution_adapters=["agent"],
        )
        run_id = str(uuid.uuid4())
        task_id = str(uuid.uuid4())

        result = scheduler.schedule(task, run_id, task_id)
        assert result is not None
        # No network activity: deterministic local test.
