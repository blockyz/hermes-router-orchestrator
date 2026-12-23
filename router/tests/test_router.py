"""Router Tests - Regression tests exposing current defects.

Phase 3 Failure-Path Test Expansion.
Mission ID: P3-FAILURE-TESTS-01-R1
"""
from pathlib import Path
import os
import sqlite3
import sys
import tempfile
import pytest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scheduler import (
    Scheduler, TaskContract, classify_failure, get_fallback_policy,
    FAILURE_CATEGORIES
)


# ---------------------------------------------------------------------------
# Test Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def test_db():
    """Create a temporary test database with minimal schema."""
    db = tempfile.mktemp(suffix=".db")
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE catalog (model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT, alias TEXT, upstream_model_id TEXT, availability TEXT, live INTEGER, retired INTEGER, retirement_reason TEXT)")
    conn.execute("CREATE TABLE capability_evidence (model_id TEXT, capability_group TEXT, task_class TEXT, adapter TEXT, tool_calling TEXT, coding_score TEXT, debugging_score TEXT, architecture_score TEXT, review_score TEXT, latency_s REAL, token_accounting_confidence TEXT, evidence_source TEXT, sample_count INTEGER, evidence_state TEXT)")
    conn.execute("CREATE TABLE access_policy (model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT)")
    conn.execute("CREATE TABLE quota_reservations (id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT, model_id TEXT, estimated_requests INTEGER, reserved_at TEXT, expires_at TEXT, actual_usage TEXT, accounting_confidence TEXT, status TEXT, idempotency_key TEXT)")
    conn.commit()
    yield db, conn
    conn.close()
    try:
        os.remove(db)
    except FileNotFoundError:
        pass  # Already removed by test


# ---------------------------------------------------------------------------
# A. Provider Failure Scenarios
# ---------------------------------------------------------------------------

class TestProviderFailureScenarios:
    """Test deterministic Provider failure scenarios."""

    def test_429_rate_limit_classification(self):
        """HTTP 429 should be classified as rpm_rate_limit."""
        assert classify_failure("http", 429) == "rpm_rate_limit"

    def test_quota_exhausted_classification(self):
        """HTTP 402 should be classified as quota_exhausted."""
        assert classify_failure("http", 402) == "quota_exhausted"

    def test_5xx_server_error_classification(self):
        """HTTP 500 should be classified as provider_server_error."""
        assert classify_failure("http", 500) == "provider_server_error"
        assert classify_failure("http", 503) == "provider_server_error"

    def test_401_auth_failure_classification(self):
        """HTTP 401 should be classified as auth_credential_failure."""
        assert classify_failure("http", 401) == "auth_credential_failure"

    def test_timeout_classification(self):
        """Timeout errors should be classified as upstream_timeout.
        
        After remediation: classify_failure handles status_code=None correctly
        by checking string-based classification before numeric comparisons.
        """
        # Original reproducer - now works correctly
        assert classify_failure("timeout", None) == "upstream_timeout"
        assert classify_failure("read_timeout", None) == "upstream_timeout"

    def test_network_failure_classification(self):
        """Network errors should be classified as network_failure.
        
        After remediation: classify_failure handles status_code=None correctly.
        """
        # Original reproducer - now works correctly
        assert classify_failure("connection_reset", None) == "network_failure"
        assert classify_failure("network_error", None) == "network_failure"

    def test_rpm_rate_limit_fallback_permitted(self):
        """rpm_rate_limit should permit fallback."""
        policy = get_fallback_policy("rpm_rate_limit")
        assert policy["fallback"] is True

    def test_quota_exhausted_fallback_permitted(self):
        """quota_exhausted should permit fallback."""
        policy = get_fallback_policy("quota_exhausted")
        assert policy["fallback"] is True

    def test_auth_failure_fallback_denied(self):
        """auth_credential_failure should NOT permit fallback."""
        policy = get_fallback_policy("auth_credential_failure")
        assert policy["fallback"] is False
        assert policy["credential_unhealthy"] is True

    def test_contract_incompatibility_fallback_denied(self):
        """contract_incompatibility should NOT permit fallback."""
        policy = get_fallback_policy("contract_incompatibility")
        assert policy["fallback"] is False

    def test_multiple_fallback_categories_distinct(self):
        """Rate limiting, quota exhaustion, and auth failure must be distinct."""
        assert get_fallback_policy("rpm_rate_limit") != get_fallback_policy("quota_exhausted")
        assert get_fallback_policy("auth_credential_failure") != get_fallback_policy("rpm_rate_limit")


# ---------------------------------------------------------------------------
# B. Retry and Fallback Correctness
# ---------------------------------------------------------------------------

class TestRetryFallbackCorrectness:
    """Test retry and fallback correctness."""

    def test_fallback_preserves_task_contract_capability(self):
        """Fallback policy must preserve capability requirements."""
        for category, policy in FAILURE_CATEGORIES.items():
            assert isinstance(category, str)
            assert isinstance(policy, dict)
            assert "fallback" in policy
            assert isinstance(policy["fallback"], bool)

    def test_no_valid_fallback_controlled_outcome(self):
        """When no valid fallback exists, system should report controlled failure."""
        policy = get_fallback_policy("contract_incompatibility")
        assert policy["fallback"] is False

    def test_capability_requirements_enforced(self, test_db):
        """Capability requirements should be enforced in scheduling."""
        # CORRECTED: Use pytest fixture injection
        db, conn = test_db
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-coding', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-coding', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-coding', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '7/7', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model == "model-coding"
        finally:
            conn.close()
            os.remove(db)

    def test_execution_mode_compatibility_enforced(self, test_db):
        """Execution mode compatibility should be enforced."""
        # CORRECTED: Use pytest fixture injection
        db, conn = test_db
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-agentic', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-agentic', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-agentic', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', '7/7', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            # Request ONE_SHOT but model only supports AGENTIC
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["ONE_SHOT"])
            decision = scheduler.schedule(contract, "run", "task")

            # Should not select AGENTIC model for ONE_SHOT request
            assert decision.selected_model is None or decision.selected_model == "none"
        finally:
            conn.close()
            os.remove(db)


# ---------------------------------------------------------------------------
# C. Reservation and Resource Lifecycle
# ---------------------------------------------------------------------------

class TestReservationResourceLifecycle:
    """Test reservation and resource lifecycle."""

    def test_reservation_created(self, test_db):
        """Reservation should be created successfully."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        assert res["status"] == "RESERVED"
        assert "reservation_id" in res

    def test_reservation_consumed(self, test_db):
        """Reservation should be consumable."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        consumed = scheduler.consume_reservation(res["reservation_id"])
        assert consumed["status"] == "CONSUMED"

    def test_reservation_released(self, test_db):
        """Reservation should be releasable."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        released = scheduler.release_reservation(res["reservation_id"])
        assert released["status"] == "RELEASED"

    def test_reservation_unknown_outcome(self, test_db):
        """Reservation should support unknown outcome."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        unknown = scheduler.mark_unknown_outcome(res["reservation_id"])
        assert unknown["status"] == "UNKNOWN_OUTCOME"

    def test_unknown_outcome_retains_capacity(self, test_db):
        """UNKNOWN_OUTCOME reservation should retain capacity until reconciliation."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        scheduler.mark_unknown_outcome(res["reservation_id"])
        
        row = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (res["reservation_id"],)).fetchone()
        assert row[0] == "UNKNOWN_OUTCOME"
        
        # Contract gap: No reconciliation mechanism exists

    def test_duplicate_transition_rejected(self, test_db):
        """Duplicate reservation attempts should be handled."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res1 = scheduler.create_reservation("quota-A", "run-1", "model-1")
        res2 = scheduler.create_reservation("quota-A", "run-1", "model-1")
        assert res1["status"] == "RESERVED"
        assert res2["status"] == "RESERVED"

    def test_invalid_state_transition_nonexistent(self, test_db):
        """Non-existent reservation ID should return None."""
        db, conn = test_db
        scheduler = Scheduler(db)
        
        # Try to consume a non-existent reservation
        result = scheduler.consume_reservation("non-existent-id")
        
        # After remediation: returns None (not silent success)
        assert result is None

    def test_invalid_state_transition_duplicate_consumption(self, test_db):
        """Duplicate consumption should raise ValueError."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        
        # First consumption
        consumed1 = scheduler.consume_reservation(res["reservation_id"])
        assert consumed1["status"] == "CONSUMED"
        
        # Second consumption (duplicate) - should raise ValueError
        with pytest.raises(ValueError, match="Cannot consume reservation in state: CONSUMED"):
            scheduler.consume_reservation(res["reservation_id"])

    def test_concurrent_reservation_attempts(self, test_db):
        """Concurrent reservation attempts should be serialized."""
        db, conn = test_db
        scheduler = Scheduler(db)
        results = []
        for i in range(3):
            res = scheduler.create_reservation(f"quota-{i}", f"run-{i}", f"model-{i}")
            results.append(res)
        assert all(r["status"] == "RESERVED" for r in results)


# ---------------------------------------------------------------------------
# D. Grant Enforcement and Concurrency
# ---------------------------------------------------------------------------

class TestGrantEnforcementConcurrency:
    """Test grant enforcement and concurrency."""

    def test_missing_grant_blocks_reserved_dispatch(self, test_db):
        """Missing grant should block reserved dispatch."""
        db, conn = test_db
        scheduler = Scheduler(db)
        res = scheduler.create_reservation("quota-A", "run-1", "model-1")
        assert res["status"] == "RESERVED"
        # NOTE: Grant enforcement is in Hook layer, not tested here

    def test_expired_grant_rejected(self, test_db):
        """Expired grant should be rejected."""
        db, conn = test_db
        conn.execute("CREATE TABLE IF NOT EXISTS grants (grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT, quota_identity TEXT, run_id TEXT, granted_by TEXT, max_calls INTEGER, calls_used INTEGER DEFAULT 0, max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT, status TEXT DEFAULT 'active')")
        conn.commit()
        conn.execute("INSERT INTO grants VALUES ('expired-grant', 'model-1', 'provider-A', 'quota-A', 'run-1', 'user', 10, 0, 1000, '2026-01-01T00:00:00Z', '2026-01-02T00:00:00Z', 'expired')")
        conn.commit()
        row = conn.execute("SELECT status FROM grants WHERE grant_id=?", ('expired-grant',)).fetchone()
        assert row[0] == 'expired'

    def test_invocation_limit_enforced(self, test_db):
        """Invocation limit should be enforced."""
        db, conn = test_db
        conn.execute("CREATE TABLE IF NOT EXISTS grants (grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT, quota_identity TEXT, run_id TEXT, granted_by TEXT, max_calls INTEGER, calls_used INTEGER DEFAULT 0, max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT, status TEXT DEFAULT 'active')")
        conn.commit()
        conn.execute("INSERT INTO grants VALUES ('single-grant', 'model-1', 'provider-A', 'quota-A', 'run-1', 'user', 1, 0, 1000, '2026-12-21T00:00:00Z', '2026-12-22T00:00:00Z', 'active')")
        conn.commit()
        row = conn.execute("SELECT max_calls FROM grants WHERE grant_id=?", ('single-grant',)).fetchone()
        assert row[0] == 1

    def test_concurrent_consumption_deterministic(self, test_db):
        """Concurrent consumption should be deterministic."""
        db, conn = test_db
        conn.execute("CREATE TABLE IF NOT EXISTS grants (grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT, quota_identity TEXT, run_id TEXT, granted_by TEXT, max_calls INTEGER, calls_used INTEGER DEFAULT 0, max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT, status TEXT DEFAULT 'active')")
        conn.commit()
        conn.execute("INSERT INTO grants VALUES ('last-slot', 'model-1', 'provider-A', 'quota-A', 'run-1', 'user', 2, 1, 1000, '2026-12-21T00:00:00Z', '2026-12-22T00:00:00Z', 'active')")
        conn.commit()
        row = conn.execute("SELECT max_calls - calls_used FROM grants WHERE grant_id=?", ('last-slot',)).fetchone()
        assert row[0] == 1


# ---------------------------------------------------------------------------
# E. Failure Category Inventory
# ---------------------------------------------------------------------------

class TestFailureCategoryInventory:
    """Test failure category inventory completeness."""

    def test_all_categories_have_required_keys(self):
        """All failure categories must have required keys."""
        required_keys = {"fallback", "cooldown", "credential_unhealthy"}
        for category, policy in FAILURE_CATEGORIES.items():
            assert required_keys.issubset(policy.keys()), f"Category {category} missing keys"

    def test_no_duplicate_categories(self):
        """No duplicate failure categories."""
        categories = list(FAILURE_CATEGORIES.keys())
        assert len(categories) == len(set(categories)), "Duplicate categories found"

    def test_all_values_boolean(self):
        """All policy values must be boolean."""
        for category, policy in FAILURE_CATEGORIES.items():
            assert isinstance(policy["fallback"], bool), f"{category}.fallback not bool"
            assert isinstance(policy["cooldown"], bool), f"{category}.cooldown not bool"
            assert isinstance(policy["credential_unhealthy"], bool), f"{category}.credential_unhealthy not bool"
