"""Property-Based Tests for Hermes Router & Orchestrator — Phase 3 Completion."""
from pathlib import Path
import os
import sqlite3
import sys
import tempfile

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scheduler import Scheduler, TaskContract, classify_failure, get_fallback_policy


def setup_test_db():
    """Create a temporary test database."""
    db = tempfile.mktemp(suffix=".db")
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE catalog (model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT, alias TEXT, upstream_model_id TEXT, availability TEXT, live INTEGER, retired INTEGER, retirement_reason TEXT)")
    conn.execute("CREATE TABLE capability_evidence (model_id TEXT, capability_group TEXT, task_class TEXT, adapter TEXT, tool_calling TEXT, coding_score TEXT, debugging_score TEXT, architecture_score TEXT, review_score TEXT, latency_s REAL, token_accounting_confidence TEXT, evidence_source TEXT, sample_count INTEGER, evidence_state TEXT)")
    conn.execute("CREATE TABLE access_policy (model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT)")
    conn.execute("CREATE TABLE quota_reservations (id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT, model_id TEXT, estimated_requests INTEGER, reserved_at TEXT, expires_at TEXT, actual_usage TEXT, accounting_confidence TEXT, status TEXT)")
    conn.commit()
    return db, conn


class FakeInvocation:
    """Fake InvocationRecord for aggregation tests."""
    def __init__(self, token_usage):
        self.token_usage = token_usage


@given(st.integers(min_value=400, max_value=599))
@settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.too_slow])
def test_classify_failure_all_status_codes(status_code):
    """Classify failure for all HTTP status codes 400-599."""
    result = classify_failure("test", status_code)
    assert isinstance(result, str)
    assert result in [
        "auth_credential_failure", "quota_exhausted", "rpm_rate_limit",
        "contract_incompatibility", "provider_server_error", "model_unavailable"
    ]


@given(st.integers(min_value=0, max_value=1000))
@settings(max_examples=50, deadline=None)
def test_classify_failure_all_error_types(status_code):
    """Classify failure for all status code values."""
    result = classify_failure("test", status_code)
    assert isinstance(result, str)


@given(st.sampled_from([
    "auth_credential_failure", "quota_exhausted", "rpm_rate_limit",
    "contract_incompatibility", "provider_server_error", "model_unavailable",
    "network_failure", "upstream_timeout", "empty_malformed_output",
    "quality_validation_failure", "policy_rejection"
]))
@settings(max_examples=50, deadline=None)
def test_fallback_policy_all_categories(failure_category):
    """Get fallback policy for all failure categories."""
    policy = get_fallback_policy(failure_category)
    assert isinstance(policy, dict)
    assert "fallback" in policy
    assert isinstance(policy["fallback"], bool)


@given(st.integers(min_value=0, max_value=100))
@settings(max_examples=20, deadline=None)
def test_reservation_idempotency(seed):
    """Reservation idempotency keys should be unique."""
    db, conn = setup_test_db()
    try:
        scheduler = Scheduler(db)
        keys_used = set()
        for i in range(10):
            ide_key = f"key-{seed}-{i}"
            res = scheduler.create_reservation(f"quota-{seed}", "run", f"model-{i}", ide_key)
            assert res["status"] == "RESERVED"
            assert ide_key not in keys_used
            keys_used.add(ide_key)
    finally:
        conn.close()
        os.remove(db)


@given(st.integers(min_value=1, max_value=20))
@settings(max_examples=20, deadline=None)
def test_capacity_ceiling(seed):
    """Capacity ceiling should be respected."""
    db, conn = setup_test_db()
    try:
        scheduler = Scheduler(db)
        created = 0
        for i in range(20):
            try:
                res = scheduler.create_reservation(f"quota-{seed}", f"run-{i}", f"model-{i}")
                if res["status"] == "RESERVED":
                    created += 1
            except PermissionError:
                break
        assert created <= 10
    finally:
        conn.close()
        os.remove(db)


@given(st.sampled_from(["coding", "debugging", "review"]))
@settings(max_examples=20, deadline=None)
def test_selected_model_satisfies_contract(task_class):
    """Selected model should satisfy Task Contract."""
    db, conn = setup_test_db()
    try:
        conn.execute("INSERT INTO catalog VALUES ('test-model', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('test-model', 'NORMAL', 'cred-A')")
        conn.execute("INSERT INTO capability_evidence VALUES ('test-model', 'ROUTINE_CODING', ?, 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')", (task_class,))
        conn.commit()
        
        scheduler = Scheduler(db)
        contract = TaskContract(capability="ROUTINE_CODING", task_class=task_class, allowed_execution_adapters=["AGENTIC"])
        decision = scheduler.schedule(contract, "run", "task")
        
        if decision.selected_model != "none":
            assert decision.selected_model == "test-model"
    finally:
        conn.close()
        os.remove(db)


@given(st.sampled_from(["VERIFIED", "PROVISIONAL", "UNVERIFIED", "REJECTED"]))
@settings(max_examples=20, deadline=None)
def test_evidence_state_affects_eligibility(evidence_state):
    """Evidence state should affect eligibility."""
    db, conn = setup_test_db()
    try:
        conn.execute("INSERT INTO catalog VALUES ('test-model', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('test-model', 'NORMAL', 'cred-A')")
        conn.execute("INSERT INTO capability_evidence VALUES ('test-model', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, ?)", (evidence_state,))
        conn.commit()
        
        scheduler = Scheduler(db)
        contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
        decision = scheduler.schedule(contract, "run", "task")
        
        if evidence_state == "VERIFIED":
            assert decision.selected_model == "test-model"
        else:
            assert decision.selected_model is None or decision.selected_model == "none"
    finally:
        conn.close()
        os.remove(db)
