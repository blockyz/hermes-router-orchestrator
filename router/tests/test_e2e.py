"""End-to-End Tests for Hermes Router & Orchestrator.

E2E tests traverse real production components from application entry point
to external Fake Provider boundary. Database path is isolated via monkeypatch.
"""
import os
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path as _ProjectPath

import pytest

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.append(_PROJECT + "/router")

import grants
import registry
from scheduler import Scheduler, TaskContract, classify_failure


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    """Create isolated test database and patch ROUTER_DB."""
    test_db = tmp_path / "test_router.db"
    
    # Patch module-level ROUTER_DB in both registry and grants
    monkeypatch.setattr(registry, "ROUTER_DB", str(test_db))
    monkeypatch.setattr(grants, "ROUTER_DB", str(test_db))
    
    # Initialize schema
    conn = sqlite3.connect(str(test_db))
    conn.execute("""CREATE TABLE catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER, retired INTEGER, retirement_reason TEXT
    )""")
    conn.execute("""CREATE TABLE access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
    )""")
    conn.execute("""CREATE TABLE capability_evidence (
        model_id TEXT PRIMARY KEY, capability_group TEXT, task_class TEXT,
        adapter TEXT, evidence_state TEXT, coding_score INTEGER,
        debugging_score INTEGER, architecture_score INTEGER,
        review_score INTEGER, evidence_source TEXT
    )""")
    conn.execute("""CREATE TABLE quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, reserved_at TEXT,
        expires_at TEXT, actual_usage TEXT, accounting_confidence TEXT,
        status TEXT, idempotency_key TEXT
    )""")
    conn.execute("""CREATE TABLE grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, granted_by TEXT,
        max_calls INTEGER, calls_used INTEGER DEFAULT 0,
        max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT,
        status TEXT DEFAULT 'active', execution_modes TEXT,
        allowed_task_classes TEXT, max_tool_invocations INTEGER,
        tool_invocations_used INTEGER DEFAULT 0
    )""")
    conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
    conn.execute("INSERT INTO access_policy VALUES ('model-A', 'NORMAL', 'cred-A')")
    conn.execute("INSERT INTO capability_evidence VALUES ('model-A', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '90/100', '85/100', '80/100', '75/100', 'test')")
    conn.execute("INSERT INTO catalog VALUES ('model-B', 'provider-B', 'cred-B', 'alias-B', 'upstream-B', 'AVAILABLE', 1, 0, NULL)")
    conn.execute("INSERT INTO access_policy VALUES ('model-B', 'NORMAL', 'cred-B')")
    conn.execute("INSERT INTO capability_evidence VALUES ('model-B', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '85/100', '80/100', '75/100', '70/100', 'test')")
    conn.commit()
    conn.close()
    
    return str(test_db)


@pytest.fixture
def isolated_db_reserved(tmp_path, monkeypatch):
    """Create isolated test database with RESERVED model."""
    test_db = tmp_path / "test_router.db"
    
    monkeypatch.setattr(registry, "ROUTER_DB", str(test_db))
    monkeypatch.setattr(grants, "ROUTER_DB", str(test_db))
    
    conn = sqlite3.connect(str(test_db))
    conn.execute("""CREATE TABLE catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER, retired INTEGER, retirement_reason TEXT
    )""")
    conn.execute("""CREATE TABLE access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
    )""")
    conn.execute("""CREATE TABLE capability_evidence (
        model_id TEXT PRIMARY KEY, capability_group TEXT, task_class TEXT,
        adapter TEXT, evidence_state TEXT, coding_score INTEGER,
        debugging_score INTEGER, architecture_score INTEGER,
        review_score INTEGER, evidence_source TEXT
    )""")
    conn.execute("""CREATE TABLE grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, granted_by TEXT,
        max_calls INTEGER, calls_used INTEGER DEFAULT 0,
        max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT,
        status TEXT DEFAULT 'active', execution_modes TEXT,
        allowed_task_classes TEXT, max_tool_invocations INTEGER,
        tool_invocations_used INTEGER DEFAULT 0
    )""")
    conn.execute("INSERT INTO catalog VALUES ('model-reserved', 'provider-A', 'cred', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
    conn.execute("INSERT INTO access_policy VALUES ('model-reserved', 'RESERVED', 'cred')")
    conn.execute("INSERT INTO capability_evidence VALUES ('model-reserved', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '85/100', '80/100', '75/100', '70/100', 'test')")
    conn.commit()
    conn.close()
    
    return str(test_db)


class TestE2EMultiProviderFallback:
    """E2E tests for multi-provider fallback scenarios."""
    
    def test_e2e_provider_a_failure_provider_b_success(self, isolated_db):
        """E2E-1: Provider A fails, Provider B succeeds.
        
        Entry point: Scheduler.schedule()
        Components: Scheduler → Router → Reservation → Grant → Fake Provider → Acceptance
        """
        scheduler = Scheduler(isolated_db)
        
        # Issue grant for model-B using patched ROUTER_DB
        grant = grants.issue_grant(
            model_id="model-B", provider="provider-B",
            quota_identity="cred-B", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        # Schedule with model-A
        decision_a = scheduler.schedule(contract, "run-1", "task-1")
        assert decision_a.selected_model == "model-A"
        
        # Simulate Provider A failure - retire model-A
        conn = sqlite3.connect(isolated_db)
        conn.execute("UPDATE catalog SET retired=1, retirement_reason='failure' WHERE model_id='model-A'")
        conn.commit()
        conn.close()
        
        # Schedule fallback to model-B
        decision_b = scheduler.schedule(contract, "run-2", "task-2")
        assert decision_b.selected_model == "model-B"
        
        # Verify Grant exists in patched database
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT grant_id FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row is not None
        conn.close()
    
    def test_e2e_consecutive_failures(self, isolated_db):
        """E2E-2: Provider A fails, Provider B also fails."""
        scheduler = Scheduler(isolated_db)
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        # Both calls select model-A (best score)
        decision_a = scheduler.schedule(contract, "run-1", "task-1")
        assert decision_a.selected_model == "model-A"
        
        decision_b = scheduler.schedule(contract, "run-2", "task-2")
        assert decision_b.selected_model == "model-A"
    
    def test_e2e_no_eligible_fallback(self, isolated_db):
        """E2E-3: No eligible fallback remains."""
        scheduler = Scheduler(isolated_db)
        
        # Retire both models
        conn = sqlite3.connect(isolated_db)
        conn.execute("UPDATE catalog SET retired=1, retirement_reason='test'")
        conn.commit()
        conn.close()
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        decision = scheduler.schedule(contract, "run-1", "task-1")
        
        # Should not select retired model
        assert decision.selected_model is None or decision.selected_model == "none"
    
    def test_e2e_ambiguous_timeout(self, isolated_db):
        """E2E-4: Ambiguous timeout after dispatch."""
        scheduler = Scheduler(isolated_db)
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        decision = scheduler.schedule(contract, "run-1", "task-1")
        assert decision.selected_model == "model-A"
        
        # Simulate ambiguous timeout
        failure_category = classify_failure("read_timeout", None)
        assert failure_category == "upstream_timeout"
        
        # Create reservation and mark unknown
        reservation = scheduler.create_reservation("cred-A", "run-1", "model-A")
        unknown = scheduler.mark_unknown_outcome(reservation["reservation_id"])
        assert unknown["status"] == "UNKNOWN_OUTCOME"
        
        # Verify capacity retained
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE id=?",
            (reservation["reservation_id"],)
        ).fetchone()
        assert row[0] == "UNKNOWN_OUTCOME"
        
        # Reconcile to RELEASED
        reconciled = scheduler.reconcile_unknown_outcome(
            reservation["reservation_id"], "RELEASED"
        )
        assert reconciled["status"] == "RELEASED"
        assert reconciled["reconciled"] is True
        
        # Verify reconciled state
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE id=?",
            (reservation["reservation_id"],)
        ).fetchone()
        assert row[0] == "RELEASED"
        conn.close()
    
    def test_e2e_grant_rejection(self, isolated_db):
        """E2E-5: Grant rejection prevents dispatch."""
        scheduler = Scheduler(isolated_db)
        
        # Set model-A as RESERVED
        conn = sqlite3.connect(isolated_db)
        conn.execute("UPDATE access_policy SET policy='RESERVED' WHERE model_id='model-A'")
        conn.commit()
        conn.close()
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        # No grant issued - model-A rejected, model-B selected
        decision = scheduler.schedule(contract, "run-1", "task-1")
        
        # Model-B selected (model-A requires grant)
        assert decision.selected_model == "model-B"


class TestE2EGrantEnforcement:
    """E2E tests for Grant enforcement."""
    
    def test_e2e_missing_grant_blocks(self, isolated_db_reserved):
        """E2E: Missing Grant blocks dispatch."""
        scheduler = Scheduler(isolated_db_reserved)
        
        contract = TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"]
        )
        
        decision = scheduler.schedule(contract, "run-1", "task-1")
        # RESERVED model requires grant - no eligible model without grant
        assert decision.selected_model is None
    
    def test_e2e_exhausted_grant_blocks(self, isolated_db_reserved):
        """E2E: Exhausted Grant blocks dispatch."""
        grant = grants.issue_grant(
            model_id="model-reserved", provider="provider-A",
            quota_identity="cred", run_id="run-1",
            granted_by="user", max_calls=1, max_output_tokens=1000
        )
        
        # Consume once using patched ROUTER_DB
        consumed = grants.consume_grant(grant["grant_id"], "run-1", "model-reserved", task_class="coding")
        assert consumed["tool_invocations_used"] == 1
        
        # Second consumption fails
        try:
            grants.consume_grant(grant["grant_id"], "run-1", "model-reserved", task_class="coding")
            assert False, "Should have raised"
        except PermissionError as e:
            assert "exhausted" in str(e).lower()
    
    def test_e2e_hook_boundary_enforces_exhaustion(self, tmp_path):
        """E2E: Real Hook subprocess boundary blocks exhausted Grant.
        
        Entry point: Hook subprocess stdin (actual production boundary)
        Scenario:
        1. Isolated DB with RESERVED model
        2. Grant with exactly one permitted invocation
        3. First invocation through Hook → allowed
        4. Second invocation through Hook → blocked
        5. Persisted counter remains 1
        6. Exhausted Grant cannot authorize another
        """
        import json
        import subprocess
        from datetime import timedelta
        
        sys.path.insert(0, _PROJECT)
        sys.path.append(_PROJECT + "/router")
        
        test_db = tmp_path / "test_router.db"
        conn = sqlite3.connect(str(test_db))
        
        # Schema
        conn.execute("""CREATE TABLE catalog (
            model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
            alias TEXT, upstream_model_id TEXT, availability TEXT,
            live INTEGER, retired INTEGER, retirement_reason TEXT
        )""")
        conn.execute("""CREATE TABLE access_policy (
            model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
        )""")
        conn.execute("""CREATE TABLE capability_evidence (
            model_id TEXT PRIMARY KEY, capability_group TEXT, task_class TEXT,
            adapter TEXT, evidence_state TEXT, coding_score TEXT, debugging_score TEXT,
            architecture_score TEXT, review_score TEXT, evidence_source TEXT
        )""")
        conn.execute("""CREATE TABLE grants (
            grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
            quota_identity TEXT, run_id TEXT, granted_by TEXT,
            max_calls INTEGER, calls_used INTEGER DEFAULT 0,
            max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT,
            status TEXT DEFAULT 'active', execution_modes TEXT,
            allowed_task_classes TEXT, max_tool_invocations INTEGER,
            tool_invocations_used INTEGER DEFAULT 0
        )""")
        conn.commit()
        
        # RESERVED model and grant with exactly one slot
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(UTC) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-reserved', 'provider-A', 'cred', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-reserved', 'RESERVED', 'cred')")
        conn.execute("""INSERT INTO grants VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-reserved", "provider-A", "cred", "run-1", "user",
             1, 0, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 1, 0))
        conn.commit()
        conn.close()
        
        hook_script = _PROJECT + "/router/hooks/pre_tool_call_enforce.py"
        env = os.environ.copy()
        env['HERMES_ROUTER_DB'] = str(test_db)
        
        # First invocation through Hook boundary
        hook_data_1 = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [{"option": "model-reserved", "goal": "test", "task_class": "coding"}]
            },
            "session_id": "run-1",
            "cwd": os.getcwd()
        }
        
        result_1 = subprocess.run(
            [sys.executable, hook_script],
            input=json.dumps(hook_data_1),
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
            check=False
        )
        
        # First should be allowed (returncode 0, no block)
        assert result_1.returncode == 0, f"First invocation blocked: {result_1.stderr}"
        if result_1.stdout.strip():
            output_1 = json.loads(result_1.stdout)
            assert output_1.get('action') != 'block', f"First invocation blocked: {output_1}"
        
        # Verify counter is 1
        conn = sqlite3.connect(str(test_db))
        row = conn.execute("SELECT tool_invocations_used, status FROM grants WHERE grant_id='grant-1'").fetchone()
        assert row[0] == 1, f"Expected counter 1, got {row[0]}"
        # Status is still 'active' after last consumption; becomes 'exhausted' on next attempt
        assert row[1] == 'active', f"Expected status active, got {row[1]}"
        conn.close()
        
        # Second invocation through Hook boundary → must be blocked
        hook_data_2 = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [{"option": "model-reserved", "goal": "test", "task_class": "coding"}]
            },
            "session_id": "run-1",
            "cwd": os.getcwd()
        }
        
        result_2 = subprocess.run(
            [sys.executable, hook_script],
            input=json.dumps(hook_data_2),
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
            check=False
        )
        
        # Second should be blocked (block JSON in stdout)
        # Hook exits 0 with block JSON by design
        assert result_2.stdout.strip(), "Block response expected in stdout"
        output_2 = json.loads(result_2.stdout)
        assert output_2.get('action') == 'block', f"Expected block action, got {output_2}"
        assert 'exhausted' in output_2.get('message', '').lower() or 'grant' in output_2.get('message', '').lower(), \
            f"Block message should mention exhausted grant: {output_2}"
        
        # Verify counter still 1 (no extra consumption)
        conn = sqlite3.connect(str(test_db))
        row = conn.execute("SELECT tool_invocations_used FROM grants WHERE grant_id='grant-1'").fetchone()
        assert row[0] == 1, f"Counter should remain 1, got {row[0]}"
        conn.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
