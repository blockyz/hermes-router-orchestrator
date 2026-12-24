"""Integration Tests for Hermes Router & Orchestrator — Phase 3."""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scheduler import Scheduler, TaskContract, get_fallback_policy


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


class TestRegistrySchedulerIntegration:
    """Test Registry → Scheduler integration."""

    def test_verified_model_selected(self):
        """Verified model should be selected from registry."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-verified', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-verified', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-verified', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model == "model-verified"
            assert decision.quota_state == "INTERNAL_CAPACITY_OK"
        finally:
            conn.close()
            os.remove(db)

    def test_provisional_rejected(self):
        """Provisional evidence should be rejected."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-provisional', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-provisional', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-provisional', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 1, 'PROVISIONAL')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model is None or decision.selected_model == "none"
        finally:
            conn.close()
            os.remove(db)


class TestSchedulerReservationIntegration:
    """Test Scheduler → Reservation coordination."""

    def test_reservation_created(self):
        """Reservation should be created successfully."""
        db, conn = setup_test_db()
        try:
            scheduler = Scheduler(db)
            res = scheduler.create_reservation("quota-A", "run-1", "model-1")

            assert res["status"] == "RESERVED"
            assert "reservation_id" in res
        finally:
            conn.close()
            os.remove(db)

    def test_reservation_consumed(self):
        """Reservation should be consumable."""
        db, conn = setup_test_db()
        try:
            scheduler = Scheduler(db)
            res = scheduler.create_reservation("quota-A", "run-1", "model-1")
            consumed = scheduler.consume_reservation(res["reservation_id"])

            assert consumed["status"] == "CONSUMED"
        finally:
            conn.close()
            os.remove(db)

    def test_reservation_released(self):
        """Reservation should be releasable."""
        db, conn = setup_test_db()
        try:
            scheduler = Scheduler(db)
            res = scheduler.create_reservation("quota-A", "run-1", "model-1")
            released = scheduler.release_reservation(res["reservation_id"])

            assert released["status"] == "RELEASED"
        finally:
            conn.close()
            os.remove(db)

    def test_reservation_unknown_outcome(self):
        """Reservation should support UNKNOWN_OUTCOME."""
        db, conn = setup_test_db()
        try:
            scheduler = Scheduler(db)
            res = scheduler.create_reservation("quota-A", "run-1", "model-1")
            unknown = scheduler.mark_unknown_outcome(res["reservation_id"])

            assert unknown["status"] == "UNKNOWN_OUTCOME"
        finally:
            conn.close()
            os.remove(db)

    def test_capacity_enforcement(self):
        """Capacity ceiling should be enforced."""
        db, conn = setup_test_db()
        try:
            scheduler = Scheduler(db)
            created = 0
            for i in range(15):
                try:
                    res = scheduler.create_reservation("quota-A", f"run-{i}", f"model-{i}")
                    if res["status"] == "RESERVED":
                        created += 1
                except PermissionError:
                    break

            # Should not exceed ceiling of 10
            assert created <= 10
        finally:
            conn.close()
            os.remove(db)


class TestModelProviderStateEligibility:
    """Test Model/Provider state → Route eligibility."""

    def test_active_model_eligible(self):
        """Active model should be eligible."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-active', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-active', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-active', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model == "model-active"
        finally:
            conn.close()
            os.remove(db)

    def test_retired_model_not_eligible(self):
        """Retired model should not be eligible."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-retired', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 0, 1, 'Retired')")
            conn.execute("INSERT INTO access_policy VALUES ('model-retired', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-retired', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model is None or decision.selected_model == "none"
        finally:
            conn.close()
            os.remove(db)

    def test_disabled_model_not_eligible(self):
        """Disabled model should not be eligible."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-disabled', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-disabled', 'DISABLED', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-disabled', 'ROUTINE_CODING', 'coding', 'AGENTIC', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model is None or decision.selected_model == "none"
        finally:
            conn.close()
            os.remove(db)


class TestLifecycleIntegration:
    """Test Lifecycle Coordinator → Integration Coordinator."""

    def test_execution_adapter_compatibility(self):
        """Execution adapter should be compatible with contract."""
        db, conn = setup_test_db()
        try:
            conn.execute("INSERT INTO catalog VALUES ('model-oneshot', 'provider-A', 'cred-A', 'alias', 'upstream', 'AVAILABLE', 1, 0, NULL)")
            conn.execute("INSERT INTO access_policy VALUES ('model-oneshot', 'NORMAL', 'cred-A')")
            conn.execute("INSERT INTO capability_evidence VALUES ('model-oneshot', 'ROUTINE_CODING', 'coding', 'ONE_SHOT', 'VERIFIED', 'VERIFIED', NULL, NULL, NULL, 1.5, 'LOW', 'source', 3, 'VERIFIED')")
            conn.commit()

            scheduler = Scheduler(db)
            contract = TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["ONE_SHOT"])
            decision = scheduler.schedule(contract, "run", "task")

            assert decision.selected_model == "model-oneshot"
        finally:
            conn.close()
            os.remove(db)


class TestFailureAttributionRetryFallback:
    """Test Failure classification → Retry/Fallback."""

    def test_auth_failure_no_fallback(self):
        """Auth failure should not trigger fallback."""
        policy = get_fallback_policy("auth_credential_failure")
        assert policy["fallback"] == False

    def test_rate_limit_fallback(self):
        """Rate limit should trigger fallback."""
        policy = get_fallback_policy("rpm_rate_limit")
        assert policy["fallback"] == True

    def test_server_error_fallback(self):
        """Server error should trigger fallback."""
        policy = get_fallback_policy("provider_server_error")
        assert policy["fallback"] == True

    def test_contract_incompatibility_no_fallback(self):
        """Contract incompatibility should not trigger fallback."""
        policy = get_fallback_policy("contract_incompatibility")
        assert policy["fallback"] == False


class TestAggregationReportingIntegration:
    """Test Execution data → Aggregation → Reporting."""

    def test_unknown_never_becomes_zero(self):
        """UNKNOWN should never be treated as zero."""
        from orchestrator.accounting import TokenUsage
        from orchestrator.aggregation import aggregate_token_usage
        
        # Create a fake InvocationRecord with UNKNOWN token usage
        class FakeInvocation:
            def __init__(self, token_usage):
                self.token_usage = token_usage
        
        unknown_usage = TokenUsage(value=None, provenance="unavailable")
        inv = FakeInvocation(unknown_usage)
        result = aggregate_token_usage([inv])
        
        # Should preserve UNKNOWN
        assert result.has_unknown == True
        assert result.unknown_count == 1

    def test_zero_vs_none_distinction(self):
        """Zero and None should be distinguished."""
        from orchestrator.accounting import AccountingStatus, TokenUsage
        from orchestrator.aggregation import aggregate_token_usage
        
        # Create a fake InvocationRecord with zero token usage (ACTUAL)
        class FakeInvocation:
            def __init__(self, token_usage):
                self.token_usage = token_usage
        
        zero_usage = TokenUsage(value=0, accounting_status=AccountingStatus.ACTUAL, provenance="verified")
        inv = FakeInvocation(zero_usage)
        result = aggregate_token_usage([inv])
        
        # Should preserve zero (not UNKNOWN)
        assert result.has_unknown == False
        assert result.actual_total == 0
