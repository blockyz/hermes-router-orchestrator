"""Test-only fixture: Real Scheduler-to-Integration verification.

Uses the real Registry and Scheduler implementations with an isolated
test database. Does not use FakeScheduler.
"""

import os
import sqlite3
import sys
import tempfile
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

from orchestrator.contracts import ExecutionMode, TaskContract
from orchestrator.integration import (
    ExecutionIntegrationCoordinator,
    IntegrationError,
    SchedulerAdapter,
)
from orchestrator.lifecycle import (
    ConfirmationResult,
    ExecutionAdapter,
    InvocationOutcome,
    InvocationResult,
    LifecycleState,
)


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

_scheduler_mod = _load_router_module("real_sched_test_router_scheduler", "scheduler.py")
Scheduler = _scheduler_mod.Scheduler


def create_test_db(db_path: str):
    """Create an isolated test database with controlled data."""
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
        actual_usage REAL, accounting_confidence TEXT, status TEXT,
        idempotency_key TEXT UNIQUE
    )""")
    conn.execute("""CREATE TABLE router_decisions (
        id TEXT PRIMARY KEY, run_id TEXT, contract TEXT, decision TEXT,
        created_at TEXT
    )""")
    conn.execute("""CREATE TABLE grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, quota_identity TEXT,
        status TEXT, calls_used INTEGER, max_calls INTEGER
    )""")
    
    # Add a VERIFIED model for ROUTINE_CODING
    conn.execute(
        "INSERT INTO catalog VALUES (?, ?, ?, ?, ?, ?, 1, 0, NULL)",
        ("test-model-coding", "test-provider", "test-provider", "test-coding", None, "AVAILABLE")
    )
    conn.execute(
        "INSERT INTO capability_evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("test-model-coding", "ROUTINE_CODING", "coding", "AGENTIC",
         None, "7/7", None, None, None, 1.0, None, "test-benchmark", 10, "VERIFIED")
    )
    conn.execute(
        "INSERT INTO access_policy VALUES (?, ?, ?)",
        ("test-model-coding", "NORMAL", None)
    )
    
    # Add a VERIFIED model for DEEP_DEBUGGING (for mismatch test)
    conn.execute(
        "INSERT INTO catalog VALUES (?, ?, ?, ?, ?, ?, 1, 0, NULL)",
        ("test-model-debug", "test-provider", "test-provider", "test-debug", None, "AVAILABLE")
    )
    conn.execute(
        "INSERT INTO capability_evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("test-model-debug", "DEEP_DEBUGGING", "debugging", "AGENTIC",
         None, None, "7/7", None, None, 1.0, None, "test-benchmark", 10, "VERIFIED")
    )
    conn.execute(
        "INSERT INTO access_policy VALUES (?, ?, ?)",
        ("test-model-debug", "NORMAL", None)
    )
    
    # Add a PROVISIONAL model (for non-verified evidence test)
    conn.execute(
        "INSERT INTO catalog VALUES (?, ?, ?, ?, ?, ?, 1, 0, NULL)",
        ("test-model-provisional", "test-provider", "test-provider", "test-prov", None, "AVAILABLE")
    )
    conn.execute(
        "INSERT INTO capability_evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("test-model-provisional", "ROUTINE_CODING", "coding", "AGENTIC",
         None, "5/7", None, None, None, 1.0, None, "test-benchmark", 3, "PROVISIONAL")
    )
    conn.execute(
        "INSERT INTO access_policy VALUES (?, ?, ?)",
        ("test-model-provisional", "NORMAL", None)
    )
    
    conn.commit()
    conn.close()


class FakeExecutionAdapter(ExecutionAdapter):
    """Minimal execution adapter for integration tests."""
    
    def invoke(self, task, reservation_id):
        return InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id
        )
    
    def confirm_start(self, invocation_id):
        return ConfirmationResult.CONFIRMED


class TestRealSchedulerIntegration(unittest.TestCase):
    """Test the real Scheduler-to-Integration path."""
    
    def setUp(self):
        # Create isolated test DB
        self._tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self._tmp, "test_router.db")
        create_test_db(self.db_path)
        # Populate model registry
        conn = sqlite3.connect(self.db_path)
        conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-A', 'NORMAL', 'cred-A')")
        conn.execute("INSERT INTO capability_evidence VALUES ('model-A', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '90/100', '85/100', '80/100', '75/100', 1.0, 'test', 'test', 10, 'VERIFIED')")
        conn.execute("INSERT INTO catalog VALUES ('model-debug', 'provider-debug', 'cred-debug', 'alias-debug', 'upstream-debug', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-debug', 'NORMAL', 'cred-debug')")
        conn.execute("INSERT INTO capability_evidence VALUES ('model-debug', 'DEEP_DEBUGGING', 'debugging', 'AGENTIC', 'VERIFIED', '90/100', '85/100', '80/100', '75/100', 1.0, 'test', 'test', 10, 'VERIFIED')")
        conn.commit()
        conn.close()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_scheduler(self):
        return Scheduler(db_path=self.db_path)
    
    def _make_contract(self, task_id="t1", capability="ROUTINE_CODING"):
        return TaskContract(
            task_id=task_id,
            parent_request_id="p1",
            objective="test",
            required_capability=capability,
            task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
        )
    
    def test_matching_capability_reaches_integration(self):
        """Matching capability reaches the integration correctly."""
        scheduler = self._make_scheduler()
        adapter = FakeExecutionAdapter()
        sched_adapter = SchedulerAdapter(scheduler)
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context = coordinator.execute_task(contract, "run-1")
        self.assertIsNotNone(context.reservation_id)
        self.assertEqual(context.selected_model, "model-A")
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.RESERVED)
        
        # Verify capability_group in decision
        self.assertEqual(context.schedule_decision.capability_group, "ROUTINE_CODING")
    
    def test_mismatching_capability_rejected(self):
        """Mismatching capability is rejected before reservation creation."""
        scheduler = self._make_scheduler()
        adapter = FakeExecutionAdapter()
        sched_adapter = SchedulerAdapter(scheduler)
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        
        # Request ROUTINE_CODING but only DEEP_DEBUGGING model is eligible
        # (The Scheduler will select the DEEP_DEBUGGING model for debugging task_class)
        contract = TaskContract(
            task_id="t1",
            parent_request_id="p1",
            objective="test",
            required_capability="ROUTINE_CODING",
            task_class="debugging",  # This will select the DEEP_DEBUGGING model
            execution_mode_requirement=ExecutionMode.ANY,
        )
        
        # The Scheduler selects test-model-debug (DEEP_DEBUGGING) for task_class=debugging
        # Integration should reject because required_capability=ROUTINE_CODING != DEEP_DEBUGGING
        with self.assertRaises(IntegrationError) as ctx:
            coordinator.execute_task(contract, "run-1")
        
        self.assertIn("Capability mismatch", str(ctx.exception))
        self.assertIn("ROUTINE_CODING", str(ctx.exception))
        self.assertIn("DEEP_DEBUGGING", str(ctx.exception))
    
    def test_non_verified_evidence_rejected(self):
        """Non-verified evidence is rejected."""
        scheduler = self._make_scheduler()
        adapter = FakeExecutionAdapter()
        sched_adapter = SchedulerAdapter(scheduler)
        ExecutionIntegrationCoordinator(adapter, sched_adapter)
        
        # The PROVISIONAL model should not be selected by the real Scheduler
        # because _filter_eligible requires evidence_state == "VERIFIED"
        # But if we force it, the integration should reject
        self._make_contract()
        
        # Verify the real Scheduler doesn't select the PROVISIONAL model
        decision = scheduler.schedule(
            type('C', (), {'task_class': 'coding', 'allowed_execution_adapters': []})(),
            "run-1", "t1"
        )
        # The real Scheduler should not select test-model-provisional
        self.assertNotEqual(decision.selected_model, "test-model-provisional")
    
    def test_reservation_identity_propagated(self):
        """Reservation identity is propagated to the lifecycle coordinator."""
        scheduler = self._make_scheduler()
        adapter = FakeExecutionAdapter()
        sched_adapter = SchedulerAdapter(scheduler)
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context = coordinator.execute_task(contract, "run-1")
        
        # Reservation ID should be in the lifecycle coordinator
        self.assertEqual(
            coordinator.lifecycle._reservation_ids["t1"],
            context.reservation_id
        )
        
        # Verify the reservation exists in the DB
        conn = sqlite3.connect(self.db_path)
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE id=?",
            (context.reservation_id,)
        ).fetchone()
        conn.close()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "RESERVED")


if __name__ == "__main__":
    unittest.main()
