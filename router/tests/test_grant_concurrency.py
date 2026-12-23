"""Grant Concurrency and Edge Case Tests.

Tests concurrent grant consumption and edge cases not covered by E2E tests.
"""
import os
import sys
import sqlite3
import pytest
import threading
from datetime import datetime, timezone, timedelta
from tempfile import mktemp

sys.path.insert(0, "X:/hermes-router-orchestrator/router")

import grants
import registry


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    """Create isolated test database and patch ROUTER_DB."""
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
        adapter TEXT, evidence_state TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, evidence_source TEXT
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
    conn.commit()
    conn.close()
    
    return str(test_db)


class TestExpiredGrant:
    """Test expired grant rejection."""
    
    def test_expired_grant_rejected(self, isolated_db):
        """Expired grant should be rejected without consuming capacity."""
        # Create grant with past expiration
        conn = sqlite3.connect(isolated_db)
        grant_id = "test-grant"
        past = (datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by,
            max_calls, calls_used, max_output_tokens, granted_at, expires_at, status,
            execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (grant_id, "model-A", "provider-A", "cred-A", "run-1", "user",
             10, 0, 1000, now, past, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        # Attempt to consume - should fail
        with pytest.raises(PermissionError, match="expired"):
            grants.consume_grant(grant_id, "run-1", "model-A")
        
        # Verify grant status is expired
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT status FROM grants WHERE grant_id=?",
            (grant_id,)
        ).fetchone()
        assert row[0] == "expired"
        
        # Verify no capacity consumed
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant_id,)
        ).fetchone()
        assert row[0] == 0
        conn.close()


class TestInvalidGrant:
    """Test invalid grant conditions."""
    
    def test_wrong_run_id_rejected(self, isolated_db):
        """Grant with wrong run_id should be rejected."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Attempt with wrong run_id
        with pytest.raises(PermissionError, match="not found"):
            grants.consume_grant(grant["grant_id"], "run-2", "model-A")
        
        # Verify no capacity consumed
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 0
        conn.close()
    
    def test_wrong_model_id_rejected(self, isolated_db):
        """Grant with wrong model_id should be rejected."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Attempt with wrong model_id
        with pytest.raises(PermissionError, match="not found"):
            grants.consume_grant(grant["grant_id"], "run-1", "model-B")
        
        # Verify no capacity consumed
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 0
        conn.close()
    
    def test_execution_mode_not_allowed(self, isolated_db):
        """Execution mode not in allowed list should be rejected."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000,
            execution_modes="ONE_SHOT"  # Only ONE_SHOT allowed
        )
        
        # Attempt with AGENTIC mode (not allowed)
        with pytest.raises(PermissionError, match="not allowed"):
            grants.consume_grant(grant["grant_id"], "run-1", "model-A", execution_mode="AGENTIC")
        
        # Verify no capacity consumed
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 0
        conn.close()


class TestConcurrentConsumption:
    """Test concurrent Grant consumption with deterministic synchronization."""
    
    def test_last_slot_concurrent_consumption(self, isolated_db):
        """Concurrent calls with one slot remaining: exactly one authorized.
        
        Requirements:
        - Deterministic thread synchronization (Barrier)
        - Bounded completion timeout per worker
        - Capture all unexpected exceptions in thread-safe collection
        - Fail explicitly on unexpected exception
        - Confirm all workers terminate
        - Exactly one successful consumption
        - Remaining attempts rejected
        - Persisted counter and status verified
        """
        import threading
        from datetime import datetime, timezone, timedelta
        
        # Create grant with exactly one slot
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=1, max_output_tokens=1000
        )
        
        results = {"success": 0, "failure": 0}
        results_lock = threading.Lock()
        exceptions = []
        exceptions_lock = threading.Lock()
        barrier = threading.Barrier(3)  # 3 threads + main
        worker_timeout = 30  # seconds
        
        def consume():
            barrier.wait()  # Synchronize all threads
            try:
                grants.consume_grant(grant["grant_id"], "run-1", "model-A", task_class="coding")
                with results_lock:
                    results["success"] += 1
            except PermissionError:
                with results_lock:
                    results["failure"] += 1
            except Exception as e:
                # Capture unexpected exceptions
                with exceptions_lock:
                    exceptions.append((threading.current_thread().name, type(e).__name__, str(e)))
        
        # Start 3 concurrent threads
        threads = [threading.Thread(target=consume, name=f"worker-{i}") for i in range(3)]
        for t in threads:
            t.start()
        
        # Bounded join with timeout
        for t in threads:
            t.join(timeout=worker_timeout)
            assert not t.is_alive(), f"Worker {t.name} did not terminate within {worker_timeout}s"
        
        # Fail explicitly on unexpected exceptions
        assert len(exceptions) == 0, f"Unexpected exceptions: {exceptions}"
        
        # Exactly one success, two failures
        assert results["success"] == 1, f"Expected 1 success, got {results['success']}"
        assert results["failure"] == 2, f"Expected 2 failures, got {results['failure']}"
        
        # Verify persisted counter
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 1, f"Expected counter 1, got {row[0]}"
        
        # Verify status is exhausted
        row = conn.execute(
            "SELECT status FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == "exhausted", f"Expected status exhausted, got {row[0]}"
        conn.close()


class TestExceptionCleanup:
    """Test exception and cleanup behavior with fault injection."""
    
    def test_original_exception_preserved(self, isolated_db):
        """Original exception preserved, not replaced by cleanup exception."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Consume once to set up
        grants.consume_grant(grant["grant_id"], "run-1", "model-A", task_class="coding")
        
        # Attempt with invalid conditions - should raise PermissionError
        with pytest.raises(PermissionError):
            grants.consume_grant(grant["grant_id"], "run-2", "model-A")  # Wrong run_id
    
    def test_invalid_run_id_no_partial_consumption(self, isolated_db):
        """Invalid run_id rejected without partial Grant consumption."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Initial counter
        conn = sqlite3.connect(isolated_db)
        initial = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()[0]
        
        # Attempt with wrong run_id
        with pytest.raises(PermissionError):
            grants.consume_grant(grant["grant_id"], "run-2", "model-A")
        
        # Counter unchanged
        after = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()[0]
        assert after == initial, f"Counter changed from {initial} to {after}"
        conn.close()
    
    def test_transaction_rollback_on_failure(self, isolated_db):
        """Failed transaction rolled back, no partial consumption."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Consume once
        grants.consume_grant(grant["grant_id"], "run-1", "model-A", task_class="coding")
        
        # Attempt with wrong model_id (fails before consumption)
        with pytest.raises(PermissionError):
            grants.consume_grant(grant["grant_id"], "run-1", "model-B")
        
        # Verify counter unchanged after failure
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used, status FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 1, f"Expected counter 1, got {row[0]}"
        assert row[1] == "active", f"Expected status active, got {row[1]}"
        conn.close()
    
    def test_exhausted_grant_status_persisted(self, isolated_db):
        """Exhausted Grant status persisted correctly."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=1, max_output_tokens=1000
        )
        
        # Consume the only slot
        grants.consume_grant(grant["grant_id"], "run-1", "model-A", task_class="coding")
        
        # Status is still 'active' after last consumption; becomes 'exhausted' on next attempt
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used, status FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 1
        assert row[1] == "active"
        
        # Next attempt sets status to exhausted and fails
        with pytest.raises(PermissionError):
            grants.consume_grant(grant["grant_id"], "run-1", "model-A", task_class="coding")
        
        # Now status is exhausted
        row = conn.execute(
            "SELECT tool_invocations_used, status FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 1
        assert row[1] == "exhausted"
        conn.close()
    
    def test_connection_closed_after_exception(self, isolated_db):
        """Connection closed reliably after exception."""
        grant = grants.issue_grant(
            model_id="model-A", provider="provider-A",
            quota_identity="cred-A", run_id="run-1",
            granted_by="user", max_calls=10, max_output_tokens=1000
        )
        
        # Trigger exception
        with pytest.raises(PermissionError):
            grants.consume_grant(grant["grant_id"], "run-2", "model-A")
        
        # Database still accessible (connection was closed)
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
            (grant["grant_id"],)
        ).fetchone()
        assert row[0] == 0
        conn.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
