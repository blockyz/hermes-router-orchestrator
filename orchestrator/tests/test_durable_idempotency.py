"""Tests for Phase 2.7B.2.5/2.7B.2.6 — Durable Reservation Idempotency & Integrity.

Uses the real Scheduler with isolated test databases.
"""

import multiprocessing
import os
import sqlite3
import sys
import tempfile
import threading
import unittest

# Resolve the repository root relative to this file so the suite is
# reproducible from a clean checkout (no hard-coded absolute path).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Robust router imports: some test modules (e.g. router hook tests) put router/
# on sys.path, which makes `router` resolve to router/router.py (a module) and
# shadows the router package. Load the router modules directly from their files.
import importlib.util as _importlib_util


def _load_router_module(module_name: str, file_name: str):
    module_path = os.path.join(_REPO_ROOT, "router", file_name)
    spec = _importlib_util.spec_from_file_location(module_name, module_path)
    if spec is None:
        raise ImportError(f"Cannot create spec for {module_name}")
    module = _importlib_util.module_from_spec(spec)
    sys.modules.setdefault(module_name, module)
    if spec.loader is None:
        raise ImportError(f"Cannot load {module_name} (no loader)")
    spec.loader.exec_module(module)
    return module

_scheduler_mod = _load_router_module("durable_test_router_scheduler", "scheduler.py")
Scheduler = _scheduler_mod.Scheduler
IdempotencyConflictError = _scheduler_mod.IdempotencyConflictError
_registry_mod = _load_router_module("durable_test_router_registry", "registry.py")
migrate_router_db = _registry_mod.migrate_router_db


def create_test_db(db_path: str):
    """Create an isolated test database."""
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER DEFAULT 1, retired INTEGER DEFAULT 0, retirement_reason TEXT
    )""")
    conn.execute("""CREATE TABLE capability_evidence (
        model_id TEXT, capability_group TEXT, task_class TEXT, adapter TEXT,
        tool_calling TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, latency_s REAL,
        token_accounting_confidence TEXT, evidence_source TEXT,
        sample_count INTEGER, evidence_state TEXT,
        PRIMARY KEY (model_id, capability_group, task_class, adapter)
    )""")
    conn.execute("""CREATE TABLE access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
    )""")
    conn.execute("""CREATE TABLE quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT, model_id TEXT,
        estimated_requests INTEGER, reserved_at TEXT, expires_at TEXT,
        actual_usage TEXT, accounting_confidence TEXT, status TEXT,
        idempotency_key TEXT UNIQUE
    )""")
    conn.execute("""CREATE TABLE grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, quota_identity TEXT,
        status TEXT, calls_used INTEGER, max_calls INTEGER
    )""")
    conn.commit()
    conn.close()


class TestDurableReservationIdempotency(unittest.TestCase):
    """Test durable, database-enforced reservation idempotency."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self._tmp, "test.db")
        create_test_db(self.db_path)
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_scheduler(self):
        return Scheduler(db_path=self.db_path)
    
    def test_first_creation_with_new_key(self):
        """First request creates one reservation and persists its idempotency key."""
        scheduler = self._make_scheduler()
        
        result = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        
        self.assertEqual(result["status"], "RESERVED")
        self.assertFalse(result.get("idempotent", False))
        
        # Verify in DB
        conn = sqlite3.connect(self.db_path)
        row = conn.execute(
            "SELECT id, idempotency_key FROM quota_reservations WHERE idempotency_key=?",
            ("run-1:task-1",)
        ).fetchone()
        conn.close()
        
        self.assertIsNotNone(row)
        self.assertEqual(row[0], result["reservation_id"])
    
    def test_repeated_creation_same_key(self):
        """Repeated requests with the same key return the existing reservation."""
        scheduler = self._make_scheduler()
        
        result1 = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        result2 = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        
        self.assertEqual(result1["reservation_id"], result2["reservation_id"])
        self.assertTrue(result2.get("idempotent", False))
        
        # Verify only one reservation in DB
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)
    
    def test_same_key_conflicting_parameters(self):
        """Same key with conflicting parameters raises IdempotencyConflictError."""
        scheduler = self._make_scheduler()
        
        scheduler.create_reservation(
            "pool", "run-1", "model-a", idempotency_key="run-1:task-1"
        )
        
        # Different model should conflict
        with self.assertRaises(IdempotencyConflictError):
            scheduler.create_reservation(
                "pool", "run-1", "model-b", idempotency_key="run-1:task-1"
            )
    
    def test_concurrent_creation_same_key(self):
        """Concurrent requests from multiple threads using the same key."""
        scheduler = self._make_scheduler()
        results = []
        errors = []
        
        def create():
            try:
                result = scheduler.create_reservation(
                    "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
                )
                results.append(result)
            except Exception as e:  # noqa: BLE001 - capture any thread exception
                errors.append(e)
        
        threads = [threading.Thread(target=create) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(results), 5)
        # All should get the same reservation
        self.assertEqual(len({r["reservation_id"] for r in results}), 1)
        
        # Verify only one reservation in DB
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)
    
    def test_recovery_after_lost_response(self):
        """Recovery after successful commit but simulated lost response."""
        scheduler = self._make_scheduler()
        
        # First creation
        result1 = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        
        # Simulate lost response - caller doesn't have the result
        # Retry with same key
        result2 = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        
        # Should get the same reservation
        self.assertEqual(result1["reservation_id"], result2["reservation_id"])
        self.assertTrue(result2.get("idempotent", False))
    
    def test_recovery_after_definitive_failure(self):
        """Recovery when creation definitively failed before commit."""
        scheduler = self._make_scheduler()
        
        # Simulate capacity exceeded by creating 10 reservations
        for i in range(10):
            scheduler.create_reservation("pool", "run-1", f"model-{i}", 
                                        idempotency_key=f"run-1:task-{i}")
        
        # Next creation should fail with PermissionError
        with self.assertRaises(PermissionError):
            scheduler.create_reservation("pool", "run-1", "test-model",
                                         idempotency_key="run-1:task-99")
        
        # Retry should also fail (capacity still exceeded)
        with self.assertRaises(PermissionError):
            scheduler.create_reservation("pool", "run-1", "test-model",
                                         idempotency_key="run-1:task-99")
    
    def test_existing_reservation_without_key(self):
        """Existing reservations without an idempotency key remain manageable."""
        scheduler = self._make_scheduler()
        
        # Create without key
        result = scheduler.create_reservation("pool", "run-1", "test-model")
        
        # CONSUMED -> RELEASED is invalid (consumed reservation cannot be released)
        self.assertEqual(scheduler.consume_reservation(result["reservation_id"])["status"], "CONSUMED")
        with self.assertRaises(ValueError) as ctx:
            scheduler.release_reservation(result["reservation_id"])
        self.assertIn("Cannot release reservation in state", str(ctx.exception))
        # A settled claim cannot be resurrected. A separate pending legacy
        # reservation still supports transition to ambiguous and reconciliation.
        with self.assertRaises(ValueError):
            scheduler.mark_unknown_outcome(result["reservation_id"])
        pending = scheduler.create_reservation("pool", "run-1", "test-model")
        held = scheduler.mark_unknown_outcome(pending["reservation_id"])
        self.assertEqual(held["status"], "UNKNOWN_OUTCOME")
        settled = scheduler.reconcile_unknown_outcome(pending["reservation_id"], "CONSUMED")
        self.assertEqual(settled["status"], "CONSUMED")
    
    def test_get_by_idempotency_key(self):
        """Retrieve a reservation by its idempotency key."""
        scheduler = self._make_scheduler()
        
        result = scheduler.create_reservation(
            "pool", "run-1", "test-model", idempotency_key="run-1:task-1"
        )
        
        retrieved = scheduler.get_reservation_by_idempotency_key("run-1:task-1")
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["reservation_id"], result["reservation_id"])
    
    def test_no_key_returns_none(self):
        """get_reservation_by_idempotency_key returns None for non-existent key."""
        scheduler = self._make_scheduler()
        
        result = scheduler.get_reservation_by_idempotency_key("nonexistent")
        
        self.assertIsNone(result)


# ─── Phase 2.7B.2.6 Tests ───────────────────────────────────────────────

class TestIdempotencyConflictDetection(unittest.TestCase):
    """Test deterministic conflict detection for idempotency keys."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self._tmp, "test.db")
        create_test_db(self.db_path)
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_scheduler(self):
        return Scheduler(db_path=self.db_path)
    
    def test_same_key_same_identity(self):
        """Same key, same identity returns existing reservation."""
        scheduler = self._make_scheduler()
        
        r1 = scheduler.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        r2 = scheduler.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        
        self.assertEqual(r1["reservation_id"], r2["reservation_id"])
        self.assertTrue(r2["idempotent"])
    
    def test_same_key_different_model(self):
        """Same key, different model raises IdempotencyConflictError."""
        scheduler = self._make_scheduler()
        
        scheduler.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        
        with self.assertRaises(IdempotencyConflictError):
            scheduler.create_reservation("pool", "run-1", "model-b", idempotency_key="***")
    
    def test_same_key_different_quota(self):
        """Same key, different quota identity raises IdempotencyConflictError."""
        scheduler = self._make_scheduler()
        
        scheduler.create_reservation("pool-a", "run-1", "model-a", idempotency_key="***")
        
        with self.assertRaises(IdempotencyConflictError):
            scheduler.create_reservation("pool-b", "run-1", "model-a", idempotency_key="***")
    
    def test_same_key_different_run(self):
        """Same key, different run identity raises IdempotencyConflictError."""
        scheduler = self._make_scheduler()
        
        scheduler.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        
        with self.assertRaises(IdempotencyConflictError):
            scheduler.create_reservation("pool", "run-2", "model-a", idempotency_key="***")
    
    def test_legacy_reservation_without_key(self):
        """Existing legacy reservation without idempotency key remains manageable."""
        scheduler = self._make_scheduler()
        
        # Create without key
        r = scheduler.create_reservation("pool", "run-1", "model-a")
        
        # Should be able to consume/release
        self.assertEqual(scheduler.consume_reservation(r["reservation_id"])["status"], "CONSUMED")


class TestAdapterContractEnforcement(unittest.TestCase):
    """Test that the adapter enforces idempotency contract."""
    
    def test_supported_scheduler_with_key(self):
        """Scheduler that supports idempotency_key works correctly."""
        from orchestrator.integration import SchedulerAdapter
        
        tmp = tempfile.mkdtemp()
        db_path = os.path.join(tmp, "test.db")
        create_test_db(db_path)
        
        scheduler = Scheduler(db_path=db_path)
        adapter = SchedulerAdapter(scheduler)
        
        result = adapter.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        self.assertIn("reservation_id", result)
        
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    
    def test_unsupported_scheduler_with_key_fails(self):
        """Scheduler that doesn't support idempotency_key fails explicitly."""
        from orchestrator.integration import IntegrationError, SchedulerAdapter
        
        class NoIdempotencyScheduler:
            def create_reservation(self, quota_identity, run_id, model_id):
                return {"reservation_id": "old-style"}
        
        adapter = SchedulerAdapter(NoIdempotencyScheduler())
        
        with self.assertRaises(IntegrationError) as ctx:
            adapter.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        
        self.assertIn("does not support durable idempotency", str(ctx.exception))
    
    def test_unsupported_scheduler_without_key_works(self):
        """Scheduler that doesn't support idempotency_key works without key."""
        from orchestrator.integration import SchedulerAdapter
        
        class NoIdempotencyScheduler:
            def create_reservation(self, quota_identity, run_id, model_id):
                return {"reservation_id": "old-style"}
        
        adapter = SchedulerAdapter(NoIdempotencyScheduler())
        
        result = adapter.create_reservation("pool", "run-1", "model-a")
        self.assertEqual(result["reservation_id"], "old-style")
    
    def test_internal_typeerror_propagates(self):
        """Internal Scheduler TypeError must propagate, not be masked."""
        from orchestrator.integration import SchedulerAdapter
        
        class TypeErrorScheduler:
            def create_reservation(self, quota_identity, run_id, model_id, idempotency_key=None):
                # Simulate internal TypeError
                raise TypeError("internal scheduler error")
        
        adapter = SchedulerAdapter(TypeErrorScheduler())
        
        # With key - should propagate the original TypeError, not mask it
        with self.assertRaises(TypeError) as ctx:
            adapter.create_reservation("pool", "run-1", "model-a", idempotency_key="***")
        
        self.assertIn("internal scheduler error", str(ctx.exception))
    
    def test_internal_typeerror_no_key_propagates(self):
        """Internal Scheduler TypeError without key must propagate."""
        from orchestrator.integration import SchedulerAdapter
        
        class TypeErrorScheduler:
            def create_reservation(self, quota_identity, run_id, model_id, idempotency_key=None):
                raise TypeError("internal scheduler error")
        
        adapter = SchedulerAdapter(TypeErrorScheduler())
        
        # Without key - should propagate the original TypeError
        with self.assertRaises(TypeError) as ctx:
            adapter.create_reservation("pool", "run-1", "model-a")
        
        self.assertIn("internal scheduler error", str(ctx.exception))


# ─── Multiprocessing Concurrency Test ────────────────────────────────────

def _mp_create_reservation(db_path: str, quota_identity: str, run_id: str, 
                            model_id: str, idempotency_key: str, result_queue):
    """Worker function for multiprocessing test."""
    import os as _os
    import sys
    _root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    if _root not in sys.path:
        sys.path.insert(0, _root)
    # Robust import: some other test modules (e.g. router hook tests) put
    # router/ on sys.path, which makes `router` resolve to router/router.py
    # (a module) and shadows the router package. Import the module file
    # directly to be safe in either context.
    try:
        from router.scheduler import Scheduler
    except ImportError:
        import importlib.util
        _spec = importlib.util.spec_from_file_location(
            "scheduler", _os.path.join(_root, "router", "scheduler.py"))
        if _spec is None:
            raise ImportError("Cannot create spec for scheduler")
        _scheduler_mod = importlib.util.module_from_spec(_spec)
        if _spec.loader is None:
            raise ImportError("Cannot load scheduler (no loader)")
        _spec.loader.exec_module(_scheduler_mod)
        Scheduler = _scheduler_mod.Scheduler  # type: ignore[misc]  # dual-context import fallback
    
    scheduler = Scheduler(db_path=db_path)
    try:
        result = scheduler.create_reservation(
            quota_identity, run_id, model_id, idempotency_key=idempotency_key
        )
        result_queue.put(("success", result))
    except Exception as e:  # noqa: BLE001 - capture worker exception
        result_queue.put(("error", str(e)))


class TestMultiprocessingConcurrency(unittest.TestCase):
    """Test concurrent reservation creation from independent processes."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self._tmp, "test.db")
        create_test_db(self.db_path)
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def test_concurrent_processes_same_key(self):
        """Concurrent processes using the same idempotency key."""
        result_queue = multiprocessing.Queue()
        num_processes = 5
        
        processes = [
            multiprocessing.Process(
                target=_mp_create_reservation,
                args=(self.db_path, "pool", "run-1", "model-a", "run-1:task-1", result_queue)
            )
            for _ in range(num_processes)
        ]
        
        for p in processes:
            p.start()
        for p in processes:
            p.join()
        
        results = [result_queue.get() for _ in range(num_processes)]
        
        # Count successes and errors
        successes = [r for status, r in results if status == "success"]
        [r for status, r in results if status == "error"]
        
        # At least one should succeed, rest may get idempotent results
        self.assertGreater(len(successes), 0)
        
        # All successful callers should get the same reservation ID
        reservation_ids = {r["reservation_id"] for r in successes}
        self.assertEqual(len(reservation_ids), 1)
        
        # Verify exactly one reservation in DB
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)


# ─── Migration Safety Test ───────────────────────────────────────────────

def create_legacy_db(db_path: str):
    """Create a legacy database with INTEGER PRIMARY KEY AUTOINCREMENT."""
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE quota_reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
        reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
        accounting_confidence TEXT, status TEXT
    )""")
    # Add representative legacy reservations
    for i in range(3):
        conn.execute(
            "INSERT INTO quota_reservations (quota_identity, run_id, model_id, "
            "estimated_requests, estimated_tokens, reserved_at, expires_at, "
            "actual_usage, accounting_confidence, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f"pool-{i}", f"run-{i}", f"model-{i}", 1, None,
             "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z",
             None, "UNKNOWN", "RESERVED")
        )
    conn.commit()
    conn.close()


class TestMigrationSafety(unittest.TestCase):
    """Test migration safety on isolated copy of legacy database."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.legacy_db_path = os.path.join(self._tmp, "legacy.db")
        self.migrated_db_path = os.path.join(self._tmp, "migrated.db")
        create_legacy_db(self.legacy_db_path)
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def test_migration_preserves_data(self):
        """Migration preserves all existing reservations."""
        import shutil
        shutil.copy2(self.legacy_db_path, self.migrated_db_path)
        
        # Run migration
        # Monkey-patch to use our test DB
        registry = _registry_mod
        original_db = registry.ROUTER_DB
        registry.ROUTER_DB = self.migrated_db_path
        try:
            migrate_router_db()
        finally:
            registry.ROUTER_DB = original_db
        
        # Verify row count
        conn = sqlite3.connect(self.migrated_db_path)
        count = conn.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0]
        self.assertEqual(count, 3)
        
        # Verify id column is now TEXT
        cursor = conn.execute("PRAGMA table_info(quota_reservations)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertEqual(columns["id"], "TEXT")
        self.assertIn("idempotency_key", columns)
        
        # Verify existing reservations are still accessible
        rows = conn.execute("SELECT id, quota_identity, run_id, model_id FROM quota_reservations").fetchall()
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertIsNotNone(row[0])  # id should be set
        
        # Verify lifecycle operations still work
        first_id = rows[0][0]
        conn.execute("UPDATE quota_reservations SET status='CONSUMED' WHERE id=?", (first_id,))
        conn.commit()
        conn.close()
    
    def test_migration_idempotent(self):
        """Migration can be safely rerun."""
        import shutil
        shutil.copy2(self.legacy_db_path, self.migrated_db_path)
        
        registry = _registry_mod
        original_db = registry.ROUTER_DB
        registry.ROUTER_DB = self.migrated_db_path
        try:
            # Run migration twice
            migrate_router_db()
            migrate_router_db()
        finally:
            registry.ROUTER_DB = original_db
        
        # Verify row count is still correct
        conn = sqlite3.connect(self.migrated_db_path)
        count = conn.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0]
        self.assertEqual(count, 3)
        conn.close()
    
    def test_new_idempotency_after_migration(self):
        """New idempotency keys work after migration."""
        import shutil
        shutil.copy2(self.legacy_db_path, self.migrated_db_path)
        
        registry = _registry_mod
        original_db = registry.ROUTER_DB
        registry.ROUTER_DB = self.migrated_db_path
        try:
                migrate_router_db()
        finally:
            registry.ROUTER_DB = original_db
        
        # Now create a new reservation with idempotency key
        scheduler = Scheduler(db_path=self.migrated_db_path)
        
        result = scheduler.create_reservation("pool", "run-new", "model-new",
                                               idempotency_key="new:task")
        self.assertIn("reservation_id", result)
        self.assertFalse(result["idempotent"])
        
        # Verify it's in the DB
        conn = sqlite3.connect(self.migrated_db_path)
        row = conn.execute(
            "SELECT id, idempotency_key FROM quota_reservations WHERE idempotency_key=?",
            ("new:task",)
        ).fetchone()
        conn.close()
        self.assertIsNotNone(row)


if __name__ == "__main__":
    unittest.main()
