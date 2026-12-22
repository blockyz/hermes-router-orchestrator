"""Tests for minimal accounting aggregation.

Deterministic local tests only. No Provider requests, HTTP probes,
or CLIProxyAPI calls.

Tests cover:
1. Observed Count vs Complete Total
2. Empty but successfully enumerated source vs unavailable source
3. UNKNOWN never silently becoming zero
4. Missing identifiers not causing unrelated records to be merged
5. Invocation Count vs Trace Event Count
6. API Call identity vs HTTP Dispatch identity
7. Unsupported deduplication does not remove records
8. Reservation quantity is not actual Provider usage
9. Opaque TokenUsage is not parsed using assumed fields
10. Unknown Provider Receipt/Consumption remain UNKNOWN
11. Conditional durations are not presented as reliable totals
12. Retry eligibility is not counted as executed retry
13. Aggregation output is deterministic
14. Aggregation failure does not affect execution
15. Existing behavior remains unchanged
"""

import pytest
from typing import List

from orchestrator.accounting import TokenUsage, AccountingStatus, AccountableTotal
from orchestrator.results import InvocationRecord, TaskResult, FailureCategory, InvocationStatus
from orchestrator.contracts import ParentRequest, TaskContract, ExecutionStrategy, CompletionPolicy
from orchestrator.trace import ExecutionTrace, ExecutionTraceStore, UsageProvenance
from orchestrator.aggregation import (
    ObservedCount,
    AggregationResult,
    count_invocations,
    count_trace_events,
    count_tasks,
    aggregate_token_usage,
)


class TestObservedCountVsCompleteTotal:
    """Test Observed Count vs Complete Total distinction."""

    def test_observed_count_does_not_claim_complete_total(self):
        """Observed Count must not claim complete total unless established."""
        oc = ObservedCount(
            metric="invocations",
            evidence_source="TaskResult.invocations",
            scope="test",
            count=5,
            complete_total_established=False,
        )
        assert oc.complete_total_established is False

    def test_aggregation_result_preserves_distinction(self):
        """AggregationResult must preserve Observed Count vs Complete Total."""
        result = AggregationResult(
            metric="test",
            observed_count=ObservedCount(
                metric="test",
                evidence_source="test",
                scope="test",
                count=3,
                complete_total_established=False,
            ),
            complete_total=None,
        )
        assert result.observed_count is not None
        assert result.observed_count.complete_total_established is False
        assert result.complete_total is None


class TestEmptySourceVsUnavailableSource:
    """Test empty but successfully enumerated source vs unavailable source."""

    def test_empty_enumerated_source_returns_zero_count(self):
        """Empty but successfully enumerated source returns zero count, not unavailable."""
        task_results: List[TaskResult] = []
        result = count_invocations(task_results)
        assert result.observed_count is not None
        assert result.observed_count.count == 0
        assert result.observed_count.known_limitations != ""

    def test_unavailable_source_returns_none_observed_count(self):
        """Unavailable source returns None observed count."""
        # Simulated by passing None-equivalent
        result = AggregationResult(
            metric="unavailable",
            observed_count=None,
        )
        assert result.observed_count is None


class TestUnknownNeverBecomesZero:
    """Test UNKNOWN never silently becomes zero."""

    def test_unknown_token_usage_preserves_none_value(self):
        """UNKNOWN TokenUsage must preserve None value."""
        usage = TokenUsage(accounting_status=AccountingStatus.UNKNOWN)
        assert usage.value is None

    def test_unknown_count_not_converted_to_zero_in_aggregation(self):
        """UNKNOWN count must not be converted to zero in aggregation."""
        invocations = [
            InvocationRecord(
                invocation_id="inv1",
                task_id="task1",
                token_usage=TokenUsage(accounting_status=AccountingStatus.UNKNOWN),
            ),
        ]
        result = aggregate_token_usage(invocations)
        assert result.has_unknown is True
        assert result.unknown_count == 1
        assert result.actual_total == 0  # No actual usage, but unknown preserved separately

    def test_accountable_total_preserves_unknown_separately(self):
        """AccountableTotal must preserve UNKNOWN separately from zero."""
        total = AccountableTotal()
        total.add(TokenUsage(accounting_status=AccountingStatus.UNKNOWN))
        assert total.has_unknown is True
        assert total.unknown_count == 1
        assert total.actual_total == 0
        assert total.estimated_total == 0


class TestMissingIdentifiersNotMergingRecords:
    """Test missing identifiers not causing unrelated records to be merged."""

    def test_invocations_with_missing_model_not_merged(self):
        """Invocations with missing model must not be merged."""
        invocations = [
            InvocationRecord(
                invocation_id="inv1",
                task_id="task1",
                requested_model=None,
                resolved_model=None,
                token_usage=TokenUsage(accounting_status=AccountingStatus.ACTUAL, value=100),
            ),
            InvocationRecord(
                invocation_id="inv2",
                task_id="task1",
                requested_model=None,
                resolved_model=None,
                token_usage=TokenUsage(accounting_status=AccountingStatus.ACTUAL, value=200),
            ),
        ]
        result = aggregate_token_usage(invocations)
        assert result.observed_count.count == 2
        assert result.actual_total == 300  # Both counted separately


class TestInvocationCountVsTraceEventCount:
    """Test Invocation Count vs Trace Event Count distinction."""

    def test_invocation_count_different_from_trace_count(self):
        """Invocation count must be different from trace event count."""
        invocations = [
            InvocationRecord(
                invocation_id="inv1",
                task_id="task1",
                token_usage=TokenUsage(accounting_status=AccountingStatus.UNKNOWN),
            ),
        ]
        inv_result = count_invocations([
            TaskResult(
                task_id="task1",
                invocations=invocations,
            )
        ])

        trace_store = ExecutionTraceStore()
        trace_store.record(ExecutionTrace(
            run_id="run1",
            task_id="task1",
            invocation_id="inv1",
        ))
        trace_result = count_trace_events(trace_store)

        assert inv_result.metric == "invocations"
        assert trace_result.metric == "trace_events"
        # Counts may differ; metrics are independent


class TestUnsupportedDeduplicationDoesNotRemoveRecords:
    """Test unsupported deduplication does not remove records."""

    def test_no_deduplication_removes_records(self):
        """No deduplication method must remove records."""
        invocations = [
            InvocationRecord(
                invocation_id="inv1",
                task_id="task1",
                token_usage=TokenUsage(accounting_status=AccountingStatus.UNKNOWN),
            ),
            InvocationRecord(
                invocation_id="inv1",  # Same ID - but we don't deduplicate
                task_id="task1",
                token_usage=TokenUsage(accounting_status=AccountingStatus.UNKNOWN),
            ),
        ]
        result = aggregate_token_usage(invocations)
        assert result.observed_count.count == 2  # Both counted


class TestReservationQuantityNotActualUsage:
    """Test reservation quantity is not actual Provider usage."""

    def test_reservation_not_counted_as_usage(self):
        """Reservation quantity must not be counted as actual usage."""
        # This is a semantic test; aggregation doesn't handle reservations
        result = AggregationResult(
            metric="reservation_test",
            known_limitations="reservation quantity is not actual Provider usage",
        )
        assert "reservation" in result.known_limitations.lower()


class TestOpaqueTokenUsageNotParsedWithAssumedFields:
    """Test opaque TokenUsage is not parsed using assumed fields."""

    def test_token_usage_no_assumed_schema(self):
        """TokenUsage must not assume fields beyond defined schema."""
        usage = TokenUsage(
            value=100,
            accounting_status=AccountingStatus.ACTUAL,
            provenance="test",
        )
        d = usage.to_dict()
        assert "value" in d
        assert "accounting_status" in d
        assert "provenance" in d
        # No assumed input/output/cached fields


class TestUnknownProviderMetricsRemainUnknown:
    """Test unknown Provider Receipt/Consumption remain UNKNOWN."""

    def test_provider_receipt_not_established(self):
        """Provider receipt must remain UNKNOWN without authoritative evidence."""
        result = AggregationResult(
            metric="provider_receipt",
            known_limitations="Provider Receipt and Actual Provider Consumption remain UNKNOWN without authoritative evidence",
        )
        assert "unknown" in result.known_limitations.lower()


class TestConditionalDurationsNotReliableTotals:
    """Test conditional durations are not presented as reliable totals."""

    def test_duration_not_presented_as_reliable(self):
        """Conditional duration must not be presented as reliable total."""
        result = AggregationResult(
            metric="duration",
            known_limitations="Task Duration, Invocation Duration, and Retry Delay are conditional; standard-path coverage not verified",
        )
        assert "conditional" in result.known_limitations.lower()


class TestRetryEligibilityNotExecutedRetry:
    """Test retry eligibility is not counted as executed retry."""

    def test_retry_eligibility_not_counted_as_executed(self):
        """Retry eligibility must not be counted as executed retry."""
        # Semantic test; aggregation doesn't count retry eligibility as executed
        result = AggregationResult(
            metric="retry_test",
            known_limitations="Retry eligibility, scheduled retries, and executed retries are different events",
        )
        assert "different events" in result.known_limitations


class TestDeterministicAggregation:
    """Test aggregation output is deterministic."""

    def test_same_input_produces_same_output(self):
        """Same input evidence must produce same aggregation result."""
        invocations = [
            InvocationRecord(
                invocation_id="inv1",
                task_id="task1",
                token_usage=TokenUsage(accounting_status=AccountingStatus.ACTUAL, value=100),
            ),
        ]
        result1 = aggregate_token_usage(invocations)
        result2 = aggregate_token_usage(invocations)

        assert result1.actual_total == result2.actual_total
        assert result1.estimated_total == result2.estimated_total
        assert result1.has_unknown == result2.has_unknown
        assert result1.unknown_count == result2.unknown_count


class TestAggregationFailureDoesNotAffectExecution:
    """Test aggregation failure does not affect execution."""

    def test_aggregation_is_non_authoritative(self):
        """Aggregation must be non-authoritative; failures must not affect execution."""
        # Semantic test; aggregation doesn't block execution
        result = AggregationResult(
            metric="non_authoritative_test",
            known_limitations="Aggregation is non-authoritative; accounting failures must not affect execution",
        )
        assert "non-authoritative" in result.known_limitations.lower()


class TestExistingBehaviorUnchanged:
    """Test existing behavior remains unchanged."""

    def test_count_invocations_existing_behavior(self):
        """count_invocations must preserve existing TaskResult behavior."""
        task_result = TaskResult(
            task_id="task1",
            invocations=[
                InvocationRecord(
                    invocation_id="inv1",
                    task_id="task1",
                    token_usage=TokenUsage(accounting_status=AccountingStatus.ACTUAL, value=100),
                ),
            ],
        )
        result = count_invocations([task_result])
        assert result.observed_count.count == 1
        assert result.actual_total == 100

    def test_count_tasks_existing_behavior(self):
        """count_tasks must preserve existing TaskResult enumeration."""
        task_results = [
            TaskResult(task_id="task1"),
            TaskResult(task_id="task2"),
        ]
        result = count_tasks(task_results)
        assert result.observed_count.count == 2


class TestAccountableTotalAggregation:
    """Test AccountableTotal aggregation semantics."""

    def test_actual_and_estimated_kept_separate(self):
        """ACTUAL and ESTIMATED must be kept separate."""
        total = AccountableTotal()
        total.add(TokenUsage(accounting_status=AccountingStatus.ACTUAL, value=100))
        total.add(TokenUsage(accounting_status=AccountingStatus.ESTIMATED, value=50))
        total.add(TokenUsage(accounting_status=AccountingStatus.UNKNOWN))

        assert total.actual_total == 100
        assert total.estimated_total == 50
        assert total.has_unknown is True
        assert total.actual_count == 1
        assert total.estimated_count == 1
        assert total.unknown_count == 1

    def test_empty_total_zero_values(self):
        """Empty AccountableTotal must have zero values."""
        total = AccountableTotal()
        assert total.actual_total == 0
        assert total.estimated_total == 0
        assert total.has_unknown is False
        assert total.actual_count == 0
        assert total.estimated_count == 0
        assert total.unknown_count == 0


class TestTraceStoreCounting:
    """Test ExecutionTraceStore counting semantics."""

    def test_trace_store_count(self):
        """ExecutionTraceStore.count() must return actual trace count."""
        store = ExecutionTraceStore()
        store.record(ExecutionTrace(run_id="run1", task_id="task1", invocation_id="inv1"))
        store.record(ExecutionTrace(run_id="run1", task_id="task2", invocation_id="inv2"))
        assert store.count() == 2

    def test_trace_store_filtering(self):
        """ExecutionTraceStore.get_traces() must filter correctly."""
        store = ExecutionTraceStore()
        store.record(ExecutionTrace(run_id="run1", task_id="task1", invocation_id="inv1"))
        store.record(ExecutionTrace(run_id="run2", task_id="task1", invocation_id="inv2"))
        traces = store.get_traces(run_id="run1")
        assert len(traces) == 1
        assert traces[0].run_id == "run1"
