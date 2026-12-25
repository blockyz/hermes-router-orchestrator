"""Tests for Phase 2.7C — Minimal Execution Trace & Failure Management.

Verifies trace recording, failure classification, and accounting provenance.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path as _ProjectPath

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)


class FakeExecutionAdapter:
    """Fake execution adapter for trace tests."""
    
    def __init__(self, outcome=None, error_message=None, failure_category=None):
        self.outcome = outcome or "COMPLETED_SUCCESSFULLY"
        self.error_message = error_message
        self.failure_category = failure_category
        self.invocations = []
    
    def invoke(self, task, reservation_id):
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        self.invocations.append((task.task_id, reservation_id))
        
        if self.outcome == "REJECTED_BEFORE_START":
            return InvocationResult(
                outcome=InvocationOutcome.REJECTED_BEFORE_START,
                task_id=task.task_id,
                error_message=self.error_message,
                failure_category=self.failure_category,
            )
        elif self.outcome == "COMPLETED_SUCCESSFULLY":
            return InvocationResult(
                outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
                task_id=task.task_id,
                started_at="2026-01-01T00:00:00Z",
                completed_at="2026-01-01T00:01:00Z",
            )
        elif self.outcome == "FAILED":
            return InvocationResult(
                outcome=InvocationOutcome.FAILED,
                task_id=task.task_id,
                error_message=self.error_message,
                failure_category=self.failure_category,
                started_at="2026-01-01T00:00:00Z",
                completed_at="2026-01-01T00:01:00Z",
            )
        else:
            return InvocationResult(
                outcome=InvocationOutcome.UNKNOWN,
                task_id=task.task_id,
            )
    
    def confirm_start(self, invocation_id):
        from orchestrator.lifecycle import ConfirmationResult
        return ConfirmationResult.CONFIRMED


class FakeReservationAPI:
    """Fake reservation API for trace tests."""
    
    def __init__(self):
        self.reservations = {}
        self._counter = 0
        self.consume_calls = []
        self.release_calls = []
        self.unknown_calls = []
    
    def create_reservation(self, quota_identity, run_id, model_id,
                          estimated_requests=1, ttl_seconds=300, idempotency_key=None):
        self._counter += 1
        reservation_id = f"res-{self._counter}"
        self.reservations[reservation_id] = {
            "reservation_id": reservation_id,
            "quota_identity": quota_identity,
            "run_id": run_id,
            "model_id": model_id,
            "status": "RESERVED",
        }
        return dict(self.reservations[reservation_id], idempotent=False)
    
    def consume_reservation(self, reservation_id):
        self.consume_calls.append(reservation_id)
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "CONSUMED"
        return {"reservation_id": reservation_id, "status": "CONSUMED"}
    
    def release_reservation(self, reservation_id):
        self.release_calls.append(reservation_id)
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "RELEASED"
        return {"reservation_id": reservation_id, "status": "RELEASED"}
    
    def mark_unknown_outcome(self, reservation_id):
        self.unknown_calls.append(reservation_id)
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "UNKNOWN_OUTCOME"
        return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
    
    def claim_dispatch(self, reservation_id):
        if reservation_id in self.reservations:
            res = self.reservations[reservation_id]
            if res.get("dispatched_at") is not None:
                return {
                    "reservation_id": reservation_id,
                    "status": res.get("status", "RESERVED"),
                    "dispatched_at": res["dispatched_at"],
                    "already_dispatched": True,
                }
            res["dispatched_at"] = "2026-01-01T00:00:00Z"
            return {
                "reservation_id": reservation_id,
                "status": res.get("status", "RESERVED"),
                "dispatched_at": res["dispatched_at"],
                "already_dispatched": False,
            }
        return None
    
    def clear_dispatch(self, reservation_id):
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["dispatched_at"] = None


def make_contract(task_id="t1"):
    from orchestrator.contracts import ExecutionMode, TaskContract
    return TaskContract(
        task_id=task_id,
        parent_request_id="p1",
        objective="test",
        required_capability="ROUTINE_CODING",
        task_class="coding",
        execution_mode_requirement=ExecutionMode.ANY,
    )


class TestExecutionTrace(unittest.TestCase):
    """Test execution trace recording."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.trace_output = os.path.join(self._tmp, "traces.jsonl")
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_coordinator(self, adapter, reservation_api, trace_output=None):
        from orchestrator.lifecycle import ExecutionLifecycleCoordinator
        from orchestrator.trace import ExecutionTraceStore
        
        trace_store = ExecutionTraceStore(output_path=trace_output or self.trace_output)
        coordinator = ExecutionLifecycleCoordinator(
            execution_adapter=adapter,
            reservation_api=reservation_api,
            trace_store=trace_store,
            run_id="run-1",
        )
        return coordinator, trace_store
    
    def test_successful_invocation_produces_trace(self):
        """Successful invocation produces a trace."""
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model", provider_id="test-provider")
        coordinator.start_execution(task)
        
        # Complete with success
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
            started_at="2026-01-01T00:00:00Z",
            completed_at="2026-01-01T00:01:00Z",
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertGreater(len(traces), 0)
        
        # Find the completion trace
        completion_traces = [t for t in traces if t.outcome == "COMPLETED_SUCCESSFULLY"]
        self.assertEqual(len(completion_traces), 1)
        trace = completion_traces[0]
        
        self.assertEqual(trace.run_id, "run-1")
        self.assertEqual(trace.task_id, "t1")
        self.assertEqual(trace.model_id, "test-model")
        self.assertEqual(trace.provider_id, "test-provider")
        self.assertEqual(trace.reservation_id, "res-1")
        self.assertIsNotNone(trace.started_at)
        self.assertIsNotNone(trace.completed_at)
        self.assertEqual(trace.duration_s, 60.0)
        self.assertEqual(trace.usage_provenance, "UNKNOWN")
    
    def test_invocation_failure_produces_trace_with_error(self):
        """Invocation failure produces a trace with preserved error evidence."""
        adapter = FakeExecutionAdapter(outcome="FAILED", error_message="Model error")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # Complete with failure
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.FAILED,
            task_id=task.task_id,
            error_message="Model error",
            failure_category=None,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        failure_traces = [t for t in traces if t.outcome == "FAILED"]
        self.assertEqual(len(failure_traces), 1)
        trace = failure_traces[0]
        
        self.assertEqual(trace.error_message, "Model error")
        self.assertEqual(trace.failure_category, "UNKNOWN")
        self.assertEqual(trace.failure_stage, "execution")
    
    def test_pre_dispatch_rejection_is_recorded(self):
        """Definitive pre-dispatch rejection is represented correctly."""
        adapter = FakeExecutionAdapter(
            outcome="REJECTED_BEFORE_START",
            error_message="No capacity",
        )
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        rejection_traces = [t for t in traces if t.outcome == "REJECTED_BEFORE_START"]
        self.assertEqual(len(rejection_traces), 1)
        trace = rejection_traces[0]
        
        self.assertEqual(trace.error_message, "No capacity")
        self.assertEqual(trace.failure_stage, "pre_dispatch")
    
    def test_ambiguous_outcome_remains_distinguishable(self):
        """Ambiguous invocation outcome remains distinguishable."""
        adapter = FakeExecutionAdapter(outcome="UNKNOWN")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # Complete with unknown
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.UNKNOWN,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        unknown_traces = [t for t in traces if t.outcome == "UNKNOWN"]
        self.assertGreater(len(unknown_traces), 0)
        trace = unknown_traces[0]
        
        self.assertEqual(trace.failure_category, "UNKNOWN")
    
    def test_reservation_failure_is_recorded(self):
        """Reservation failure is recorded."""
        adapter = FakeExecutionAdapter()
        
        class FailingReservationAPI:
            def create_reservation(self, **kwargs):
                raise PermissionError("Capacity exceeded")
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
        
        coordinator, trace_store = self._make_coordinator(adapter, FailingReservationAPI())
        
        task = make_contract()
        coordinator.prepare_task(task)
        
        try:
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        reservation_traces = [t for t in traces if t.outcome == "RESERVATION_FAILED"]
        self.assertEqual(len(reservation_traces), 1)
        trace = reservation_traces[0]
        
        # PermissionError has no structured quota code, so UNKNOWN
        self.assertEqual(trace.failure_category, "UNKNOWN")
        self.assertEqual(trace.failure_stage, "reservation")
        self.assertIn("Capacity exceeded", trace.error_message)
    
    def test_acceptance_rejection_is_recorded(self):
        """Acceptance rejection is recorded."""
        from orchestrator.contracts import (
            AcceptanceCriterion,
            CriterionResult,
            VerificationOutcome,
            VerificationType,
        )
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        task.acceptance_criteria = [
            AcceptanceCriterion(
                criterion_id="c1",
                description="test",
                mandatory=True,
                verification_type=VerificationType.AUTO,
            )
        ]
        
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        # Evaluate acceptance with failing criterion
        coordinator.evaluate_acceptance(task, [
            CriterionResult(
                criterion_id="c1",
                verification_outcome=VerificationOutcome.FAILED,
            )
        ])
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        acceptance_traces = [t for t in traces if t.outcome == "ACCEPTANCE_REJECTED"]
        self.assertEqual(len(acceptance_traces), 1)
        trace = acceptance_traces[0]
        
        self.assertEqual(trace.failure_category, "TASK_QUALITY")
        self.assertEqual(trace.failure_stage, "acceptance")
    
    def test_missing_usage_remains_unknown(self):
        """Missing usage remains UNKNOWN."""
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        completion_traces = [t for t in traces if t.outcome == "COMPLETED_SUCCESSFULLY"]
        self.assertEqual(len(completion_traces), 1)
        trace = completion_traces[0]
        
        self.assertEqual(trace.usage_provenance, "UNKNOWN")
        self.assertIsNone(trace.token_usage)
    
    def test_duplicate_trace_handling_is_deterministic(self):
        """Duplicate trace handling is deterministic."""
        from orchestrator.trace import ExecutionTrace, ExecutionTraceStore
        
        store = ExecutionTraceStore()
        
        trace1 = ExecutionTrace(run_id="run-1", task_id="t1", invocation_id="inv-1")
        trace2 = ExecutionTrace(run_id="run-1", task_id="t1", invocation_id="inv-1")
        
        self.assertTrue(store.record(trace1))
        self.assertFalse(store.record(trace2))  # Duplicate
        
        self.assertEqual(store.count(), 1)
    
    def test_distinct_invocations_get_distinct_traces(self):
        """Two distinct invocations in one task produce two traces."""
        from orchestrator.lifecycle import LifecycleState
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        
        # First invocation
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        # Reset state and clear invocation ID for second distinct invocation
        coordinator._clear_invocation_id(task.task_id)
        coordinator._task_states[task.task_id] = LifecycleState.READY
        coordinator._reservation_ids[task.task_id] = None
        
        # Second invocation - gets new invocation ID
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        # Should have at least 2 distinct traces (one per invocation)
        completion_traces = [t for t in traces if t.outcome == "COMPLETED_SUCCESSFULLY"]
        self.assertGreaterEqual(len(completion_traces), 2)
        # All invocation IDs should be distinct
        invocation_ids = [t.invocation_id for t in completion_traces]
        self.assertEqual(len(set(invocation_ids)), len(invocation_ids))
    
    def test_one_invocation_multiple_stages_same_id(self):
        """One invocation across multiple lifecycle stages retains one ID."""
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        
        # Record a trace during execution
        coordinator._record_trace(task.task_id, outcome="EXECUTION_IN_PROGRESS")
        
        # Complete the execution
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        # All traces for this invocation should have the same ID
        invocation_ids = [t.invocation_id for t in traces]
        self.assertEqual(len(set(invocation_ids)), 1)
    
    def test_two_invocations_different_ids(self):
        """Two actual invocations within the same task have different IDs."""
        from orchestrator.lifecycle import LifecycleState
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        # Reset state and clear invocation ID to simulate a new invocation
        coordinator._clear_invocation_id(task.task_id)
        coordinator._task_states[task.task_id] = LifecycleState.READY
        coordinator._reservation_ids[task.task_id] = None
        
        # Second invocation
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        completion_traces = [t for t in traces if t.outcome == "COMPLETED_SUCCESSFULLY"]
        self.assertEqual(len(completion_traces), 2)
        self.assertNotEqual(completion_traces[0].invocation_id, completion_traces[1].invocation_id)
    
    def test_pre_dispatch_failure_no_invocation_id(self):
        """Pre-dispatch reservation failure does not fabricate an actual invocation ID."""
        adapter = FakeExecutionAdapter()
        
        class FailingReservationAPI:
            def create_reservation(self, **kwargs):
                raise PermissionError("Capacity exceeded")
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
        
        coordinator, trace_store = self._make_coordinator(adapter, FailingReservationAPI())
        
        task = make_contract()
        coordinator.prepare_task(task)
        
        try:
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        reservation_traces = [t for t in traces if t.outcome == "RESERVATION_FAILED"]
        self.assertEqual(len(reservation_traces), 1)
        # Should NOT have an invocation ID (pre-dispatch failure)
        self.assertIsNone(reservation_traces[0].invocation_id)
    
    def test_concurrent_invocation_creation_no_duplicates(self):
        """Concurrent invocation creation does not generate duplicate IDs."""
        import concurrent.futures
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        # Create multiple tasks and start them concurrently
        task_ids = [f"task-{i}" for i in range(10)]
        
        def start_task(task_id):
            task = make_contract()
            task.task_id = task_id
            coordinator.prepare_task(task)
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
            coordinator.start_execution(task)
            return task_id
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(start_task, tid) for tid in task_ids]
            for f in concurrent.futures.as_completed(futures):
                f.result()
        
        # All tasks should have distinct invocation IDs
        traces = trace_store.get_traces(run_id="run-1")
        invocation_ids = [t.invocation_id for t in traces if t.invocation_id]
        self.assertEqual(len(invocation_ids), len(set(invocation_ids)))
    
    def test_capacity_code_is_unknown(self):
        """Generic CAPACITY code is classified as UNKNOWN, not QUOTA."""
        from orchestrator.trace import ExecutionTraceStore
        
        ExecutionTraceStore()
        coordinator, _ = self._make_coordinator(FakeExecutionAdapter(), FakeReservationAPI())
        
        # CAPACITY alone should be UNKNOWN
        category, provenance = coordinator._classify_failure_category(
            error_code="CAPACITY_EXCEEDED",
        )
        self.assertEqual(category, "UNKNOWN")
        self.assertEqual(provenance, "UNKNOWN")
        
        # QUOTA should still be QUOTA
        category, provenance = coordinator._classify_failure_category(
            error_code="QUOTA_EXCEEDED",
        )
        self.assertEqual(category, "QUOTA")
        self.assertEqual(provenance, "INFERRED")
        
        # Free-form message should not affect classification
        category, provenance = coordinator._classify_failure_category(
            error_code="GENERIC_ERROR",
            error_message="quota exceeded",
        )
        self.assertEqual(category, "UNKNOWN")
        self.assertEqual(provenance, "UNKNOWN")
    
    def test_reservation_failure_classification_quota(self):
        """Explicit quota failure is classified as QUOTA."""
        adapter = FakeExecutionAdapter()
        
        class QuotaError(Exception):
            def __init__(self):
                super().__init__("Capacity exceeded")
                self.code = "QUOTA_EXCEEDED"
        
        class FailingReservationAPI:
            def create_reservation(self, **kwargs):
                raise QuotaError()
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
        
        coordinator, trace_store = self._make_coordinator(adapter, FailingReservationAPI())
        
        task = make_contract()
        coordinator.prepare_task(task)
        
        try:
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        reservation_traces = [t for t in traces if t.outcome == "RESERVATION_FAILED"]
        self.assertEqual(len(reservation_traces), 1)
        trace = reservation_traces[0]
        
        self.assertEqual(trace.failure_category, "QUOTA")
        self.assertEqual(trace.failure_category_provenance, "INFERRED")
    
    def test_reservation_failure_classification_unknown(self):
        """Unclassified reservation failure is UNKNOWN."""
        adapter = FakeExecutionAdapter()
        
        class GenericReservationAPI:
            def create_reservation(self, **kwargs):
                raise RuntimeError("Something went wrong")
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
        
        coordinator, trace_store = self._make_coordinator(adapter, GenericReservationAPI())
        
        task = make_contract()
        coordinator.prepare_task(task)
        
        try:
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        reservation_traces = [t for t in traces if t.outcome == "RESERVATION_FAILED"]
        self.assertEqual(len(reservation_traces), 1)
        trace = reservation_traces[0]
        
        self.assertEqual(trace.failure_category, "UNKNOWN")
        self.assertEqual(trace.failure_category_provenance, "UNKNOWN")
    
    def test_retry_events_unknown_semantics(self):
        """Unknown retry/fallback counts remain unknown (None)."""
        from orchestrator.trace import ExecutionTrace, ExecutionTraceStore
        
        store = ExecutionTraceStore()
        
        # Unknown (default)
        trace1 = ExecutionTrace(run_id="run-1", task_id="t1", invocation_id="inv-1")
        store.record(trace1)
        
        # Known zero
        trace2 = ExecutionTrace(run_id="run-1", task_id="t2", invocation_id="inv-2", retry_events=0)
        store.record(trace2)
        
        # Known positive
        trace3 = ExecutionTrace(run_id="run-1", task_id="t3", invocation_id="inv-3", retry_events=2)
        store.record(trace3)
        
        traces = store.get_traces()
        
        self.assertIsNone(traces[0].retry_events)  # Unknown
        self.assertEqual(traces[1].retry_events, 0)  # Known zero
        self.assertEqual(traces[2].retry_events, 2)  # Known positive
        
        # Serialization preserves all three states
        d1 = traces[0].to_dict()
        d2 = traces[1].to_dict()
        d3 = traces[2].to_dict()
        
        self.assertNotIn("retry_events", d1)  # None is omitted
        self.assertEqual(d2["retry_events"], 0)
        self.assertEqual(d3["retry_events"], 2)
    
    def test_failure_classification_provenance(self):
        """Failure classification provenance is tracked."""
        from orchestrator.trace import ExecutionTrace, ExecutionTraceStore
        
        store = ExecutionTraceStore()
        
        # EXPLICIT
        trace1 = ExecutionTrace(
            run_id="run-1", task_id="t1", invocation_id="inv-1",
            failure_category="PROVIDER",
            failure_category_provenance="EXPLICIT"
        )
        store.record(trace1)
        
        # INFERRED
        trace2 = ExecutionTrace(
            run_id="run-1", task_id="t2", invocation_id="inv-2",
            failure_category="MODEL",
            failure_category_provenance="INFERRED"
        )
        store.record(trace2)
        
        # UNKNOWN
        trace3 = ExecutionTrace(
            run_id="run-1", task_id="t3", invocation_id="inv-3",
            failure_category="UNKNOWN",
            failure_category_provenance="UNKNOWN"
        )
        store.record(trace3)
        
        traces = store.get_traces()
        
        self.assertEqual(traces[0].failure_category_provenance, "EXPLICIT")
        self.assertEqual(traces[1].failure_category_provenance, "INFERRED")
        self.assertEqual(traces[2].failure_category_provenance, "UNKNOWN")
        
        # Serialization preserves provenance
        d1 = traces[0].to_dict()
        d2 = traces[1].to_dict()
        d3 = traces[2].to_dict()
        
        self.assertEqual(d1["failure_category_provenance"], "EXPLICIT")
        self.assertEqual(d2["failure_category_provenance"], "INFERRED")
        self.assertEqual(d3["failure_category_provenance"], "UNKNOWN")


class TestInvocationIdentityLifecycle(unittest.TestCase):
    """Regression tests for invocation identity lifecycle defects (Phase 2.7C.3)."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.trace_output = os.path.join(self._tmp, "traces.jsonl")
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_coordinator(self, adapter, reservation_api, trace_output=None):
        from orchestrator.lifecycle import ExecutionLifecycleCoordinator
        from orchestrator.trace import ExecutionTraceStore
        
        trace_store = ExecutionTraceStore(output_path=trace_output or self.trace_output)
        coordinator = ExecutionLifecycleCoordinator(
            execution_adapter=adapter,
            reservation_api=reservation_api,
            trace_store=trace_store,
            run_id="run-1",
        )
        return coordinator, trace_store
    
    def test_acceptance_success_preserves_invocation_id(self):
        """Successful completion followed by acceptance success: all traces have same invocation_id."""
        from orchestrator.contracts import CriterionResult, VerificationOutcome
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # Complete with success
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        # Evaluate acceptance with success
        coordinator.evaluate_acceptance(task, [
            CriterionResult(
                criterion_id="c1",
                verification_outcome=VerificationOutcome.PASSED,
            )
        ])
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertGreater(len(traces), 0)
        
        # All traces should have the same invocation_id
        invocation_ids = [t.invocation_id for t in traces if t.invocation_id]
        self.assertEqual(len(set(invocation_ids)), 1)
    
    def test_acceptance_rejection_preserves_invocation_id(self):
        """Successful completion followed by acceptance rejection: rejection trace has same invocation_id."""
        from orchestrator.contracts import (
            AcceptanceCriterion,
            CriterionResult,
            VerificationOutcome,
            VerificationType,
        )
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        task.acceptance_criteria = [
            AcceptanceCriterion(
                criterion_id="c1",
                description="test",
                mandatory=True,
                verification_type=VerificationType.AUTO,
            )
        ]
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # Complete with success
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        # Evaluate acceptance with failure
        coordinator.evaluate_acceptance(task, [
            CriterionResult(
                criterion_id="c1",
                verification_outcome=VerificationOutcome.FAILED,
            )
        ])
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        
        # Find completion and rejection traces
        completion_traces = [t for t in traces if t.outcome == "COMPLETED_SUCCESSFULLY"]
        rejection_traces = [t for t in traces if t.outcome == "ACCEPTANCE_REJECTED"]
        
        self.assertEqual(len(completion_traces), 1)
        self.assertEqual(len(rejection_traces), 1)
        
        # Both should have the same invocation_id
        self.assertEqual(completion_traces[0].invocation_id, rejection_traces[0].invocation_id)
    
    def test_predispatch_failure_gets_distinct_id_on_retry(self):
        """Pre-dispatch failure: retry receives distinct invocation ID."""
        adapter = FakeExecutionAdapter(outcome="REJECTED_BEFORE_START", error_message="No capacity")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # First invocation should have been rejected
        traces1 = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces1 if t.outcome == "REJECTED_BEFORE_START"]), 1)
        
        # Reset state for retry (simulate scheduler creating new reservation)
        from orchestrator.lifecycle import LifecycleState
        coordinator._task_states[task.task_id] = LifecycleState.RESERVED
        coordinator._reservation_ids[task.task_id] = "res-2"
        
        # Second invocation
        coordinator.start_execution(task)
        
        traces2 = trace_store.get_traces(run_id="run-1", task_id="t1")
        rejection_traces = [t for t in traces2 if t.outcome == "REJECTED_BEFORE_START"]
        self.assertEqual(len(rejection_traces), 2)
        
        # The two invocations should have distinct IDs
        self.assertNotEqual(rejection_traces[0].invocation_id, rejection_traces[1].invocation_id)
    
    def test_definitive_predispatch_exception_cleanup(self):
        """DefinitivePreDispatchError: invocation ID is cleared after trace."""
        from orchestrator.lifecycle import DefinitivePreDispatchError
        
        class FailingAdapter:
            def invoke(self, task, reservation_id):
                raise DefinitivePreDispatchError(reason="Scheduler rejected")
            def confirm_start(self, invocation_id):
                return __import__("orchestrator", fromlist=["lifecycle"]).ConfirmationResult.CONFIRMED
        
        adapter = FailingAdapter()
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "PRE_DISPATCH_REJECTED"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_unexpected_invocation_exception_cleanup(self):
        """Unexpected exception during invoke(): invocation ID is cleared after trace."""
        class FailingAdapter:
            def invoke(self, task, reservation_id):
                raise RuntimeError("Unexpected error")
            def confirm_start(self, invocation_id):
                return __import__("orchestrator", fromlist=["lifecycle"]).ConfirmationResult.CONFIRMED
        
        adapter = FailingAdapter()
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "UNKNOWN"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_rejected_before_start_cleanup(self):
        """REJECTED_BEFORE_START: invocation ID is cleared after trace."""
        adapter = FakeExecutionAdapter(outcome="REJECTED_BEFORE_START", error_message="No capacity")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "REJECTED_BEFORE_START"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_confirmation_rejection_cleanup(self):
        """ConfirmationResult.REJECTED: invocation ID is cleared after trace."""
        from orchestrator.lifecycle import ConfirmationResult
        
        class RejectingAdapter:
            def invoke(self, task, reservation_id):
                return __import__("orchestrator", fromlist=["lifecycle"]).InvocationResult(
                    outcome=__import__("orchestrator", fromlist=["lifecycle"]).InvocationOutcome.STARTED,
                    task_id=task.task_id,
                )
            def confirm_start(self, invocation_id):
                return ConfirmationResult.REJECTED
        
        adapter = RejectingAdapter()
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "REJECTED"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_confirmation_ambiguity_cleanup(self):
        """ConfirmationResult.AMBIGUOUS: invocation ID is cleared after trace."""
        from orchestrator.lifecycle import ConfirmationResult
        
        class AmbiguousAdapter:
            def invoke(self, task, reservation_id):
                return __import__("orchestrator", fromlist=["lifecycle"]).InvocationResult(
                    outcome=__import__("orchestrator", fromlist=["lifecycle"]).InvocationOutcome.STARTED,
                    task_id=task.task_id,
                )
            def confirm_start(self, invocation_id):
                return ConfirmationResult.AMBIGUOUS
        
        adapter = AmbiguousAdapter()
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "UNKNOWN"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_unknown_execution_outcome_cleanup(self):
        """InvocationOutcome.UNKNOWN: invocation ID is cleared after trace."""
        adapter = FakeExecutionAdapter(outcome="UNKNOWN")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        coordinator.start_execution(task)
        
        # Complete with unknown
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.UNKNOWN,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces(run_id="run-1", task_id="t1")
        self.assertEqual(len([t for t in traces if t.outcome == "UNKNOWN"]), 1)
        
        # Invocation ID should be cleared
        self.assertIsNone(coordinator._invocation_ids.get(task.task_id))
    
    def test_same_task_concurrent_start_attempts(self):
        """Same-task concurrent start attempts are serialized."""
        import concurrent.futures
        
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, _trace_store = self._make_coordinator(adapter, reservation_api)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.set_model_identity(task.task_id, model_id="test-model")
        
        errors = []
        def start():
            try:
                coordinator.start_execution(task)
            except Exception as e:  # noqa: BLE001 - capture any thread exception
                errors.append(e)
        
        # Try concurrent starts
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(start) for _ in range(5)]
            concurrent.futures.wait(futures)
        
        # Only one should succeed; others should get LifecycleError
        self.assertGreater(len(errors), 0)
        for e in errors:
            self.assertIsInstance(e, __import__("orchestrator", fromlist=["lifecycle"]).LifecycleError)
    
    def test_concurrent_different_task_behavior(self):
        """Concurrent different-task behavior remains correct."""
        import concurrent.futures
        
        adapter = FakeExecutionAdapter(outcome="COMPLETED_SUCCESSFULLY")
        reservation_api = FakeReservationAPI()
        coordinator, trace_store = self._make_coordinator(adapter, reservation_api)
        
        task_ids = [f"task-{i}" for i in range(10)]
        
        def start_task(task_id):
            task = make_contract()
            task.task_id = task_id
            coordinator.prepare_task(task)
            coordinator.request_reservation(task, "pool", "test-model", "run-1")
            coordinator.set_model_identity(task.task_id, model_id="test-model")
            coordinator.start_execution(task)
            return task_id
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(start_task, tid) for tid in task_ids]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        self.assertEqual(len(results), len(task_ids))
        
        # All tasks should have distinct invocation IDs
        traces = trace_store.get_traces(run_id="run-1")
        invocation_ids = [t.invocation_id for t in traces if t.invocation_id]
        self.assertEqual(len(invocation_ids), len(set(invocation_ids)))
    
    def test_no_stale_identity_after_terminated_lifecycle(self):
        """No stale invocation identity remains after fully terminated lifecycle."""
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        
        # Test all terminal paths
        terminal_scenarios = [
            ("REJECTED_BEFORE_START", FakeExecutionAdapter(outcome="REJECTED_BEFORE_START")),
            ("FAILED", FakeExecutionAdapter(outcome="FAILED", error_message="Error")),
            ("UNKNOWN", FakeExecutionAdapter(outcome="UNKNOWN")),
        ]
        
        for scenario_name, adapter in terminal_scenarios:
            with self.subTest(scenario=scenario_name):
                reservation_api = FakeReservationAPI()
                coordinator, _trace_store = self._make_coordinator(adapter, reservation_api)
                
                task = make_contract()
                coordinator.prepare_task(task)
                coordinator.request_reservation(task, "pool", "test-model", "run-1")
                coordinator.set_model_identity(task.task_id, model_id="test-model")
                coordinator.start_execution(task)
                
                # For FAILED and UNKNOWN, also complete
                if scenario_name in ("FAILED", "UNKNOWN"):
                    coordinator.complete_execution(task, InvocationResult(
                        outcome=InvocationOutcome.FAILED if scenario_name == "FAILED" else InvocationOutcome.UNKNOWN,
                        task_id=task.task_id,
                        error_message="Error" if scenario_name == "FAILED" else None,
                    ))
                
                # Invocation ID should be cleared
                self.assertIsNone(coordinator._invocation_ids.get(task.task_id))


class TestCoordinatorIdentity(unittest.TestCase):
    """Test coordinator identity and shared trace store."""
    
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.trace_output = os.path.join(self._tmp, "traces.jsonl")
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)
    
    def _make_coordinator(self, adapter, reservation_api, trace_store=None):
        from orchestrator.lifecycle import ExecutionLifecycleCoordinator
        coordinator = ExecutionLifecycleCoordinator(
            execution_adapter=adapter,
            reservation_api=reservation_api,
            trace_store=trace_store,
            run_id="run-1",
        )
        return coordinator
    
    def test_each_coordinator_has_unique_id(self):
        """Each newly constructed coordinator receives a non-empty unique ID."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        trace_store = ExecutionTraceStore()
        
        coord1 = self._make_coordinator(adapter, reservation_api, trace_store)
        coord2 = self._make_coordinator(adapter, reservation_api, trace_store)
        
        self.assertTrue(coord1.coordinator_id)
        self.assertTrue(coord2.coordinator_id)
        self.assertNotEqual(coord1.coordinator_id, coord2.coordinator_id)
    
    def test_same_coordinator_same_id_across_tasks(self):
        """The same coordinator retains the same ID across multiple tasks."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        trace_store = ExecutionTraceStore()
        
        coordinator = self._make_coordinator(adapter, reservation_api, trace_store)
        id1 = coordinator.coordinator_id
        
        # Record a trace for task 1
        coordinator._record_trace("task1", outcome="TEST")
        
        # Record a trace for task 2
        coordinator._record_trace("task2", outcome="TEST")
        
        self.assertEqual(coordinator.coordinator_id, id1)
        
        # Both traces should have the same coordinator ID
        traces = trace_store.get_traces()
        self.assertEqual(len(traces), 2)
        self.assertEqual(traces[0].coordinator_id, id1)
        self.assertEqual(traces[1].coordinator_id, id1)
    
    def test_invocation_ids_independent_from_coordinator_ids(self):
        """Invocation IDs remain independent from coordinator IDs."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        trace_store = ExecutionTraceStore()
        
        coordinator = self._make_coordinator(adapter, reservation_api, trace_store)
        
        task = make_contract()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "pool", "test-model", "run-1")
        coordinator.start_execution(task)
        
        from orchestrator.lifecycle import InvocationOutcome, InvocationResult
        coordinator.complete_execution(task, InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
        ))
        
        traces = trace_store.get_traces()
        self.assertTrue(traces)
        trace = traces[0]
        
        # Coordinator ID and invocation ID should be different
        self.assertNotEqual(trace.coordinator_id, trace.invocation_id)
        self.assertTrue(trace.coordinator_id)
        self.assertTrue(trace.invocation_id)
    
    def test_shared_store_reservation_failures(self):
        """Two coordinators sharing one store can record independent reservation failures."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        
        class FailingReservationAPI:
            def create_reservation(self, **kwargs):
                raise PermissionError("Capacity exceeded")
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
        
        trace_store = ExecutionTraceStore()
        coord1 = self._make_coordinator(adapter, FailingReservationAPI(), trace_store)
        coord2 = self._make_coordinator(adapter, FailingReservationAPI(), trace_store)
        
        task1 = make_contract("task1")
        task2 = make_contract("task1")  # Same task_id
        
        coord1.prepare_task(task1)
        try:
            coord1.request_reservation(task1, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        coord2.prepare_task(task2)
        try:
            coord2.request_reservation(task2, "pool", "test-model", "run-1")
        except Exception:  # noqa: BLE001,S110 - reservation failure is expected/ignored here
            pass
        
        traces = trace_store.get_traces(run_id="run-1", task_id="task1")
        reservation_traces = [t for t in traces if t.outcome == "RESERVATION_FAILED"]
        
        # Both reservation failures should be retained
        self.assertEqual(len(reservation_traces), 2)
        # Their coordinator IDs should differ
        self.assertNotEqual(reservation_traces[0].coordinator_id, reservation_traces[1].coordinator_id)
        # Both should have invocation_id=None
        self.assertIsNone(reservation_traces[0].invocation_id)
        self.assertIsNone(reservation_traces[1].invocation_id)
    
    def test_duplicate_event_from_same_coordinator_deduplicated(self):
        """Duplicate delivery of the same event from one coordinator is deduplicated."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        trace_store = ExecutionTraceStore()
        
        coordinator = self._make_coordinator(adapter, reservation_api, trace_store)
        
        # Record the same trace twice
        coordinator._record_trace("task1", outcome="TEST")
        coordinator._record_trace("task1", outcome="TEST")
        
        traces = trace_store.get_traces()
        self.assertEqual(len(traces), 1)
    
    def test_coordinator_id_survives_jsonl_serialization(self):
        """New coordinator IDs survive JSONL serialization and reload."""
        from orchestrator.trace import ExecutionTraceStore
        
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        trace_store = ExecutionTraceStore(output_path=self.trace_output)
        
        coordinator = self._make_coordinator(adapter, reservation_api, trace_store)
        coord_id = coordinator.coordinator_id
        
        coordinator._record_trace("task1", outcome="TEST")
        
        # Read back from JSONL
        with open(self.trace_output, "r", encoding="utf-8") as f:
            line = f.readline()
            data = json.loads(line)
        
        self.assertEqual(data.get("coordinator_id"), coord_id)


class TestPositionalCompatibility(unittest.TestCase):
    """Test that the original positional constructor contract is preserved."""
    
    def test_original_positional_args_map_correctly(self):
        """Original positional constructor call maps to the correct fields."""
        from orchestrator.trace import ExecutionTrace
        
        # Use the original field order (before coordinator_id was added)
        # Positional args: run_id, task_id, invocation_id, model_id, provider_id, execution_mode,
        #                   reservation_id, started_at, completed_at, duration_s, outcome,
        #                   failure_category, failure_category_provenance, error_message,
        #                   error_type, failure_stage, usage_provenance, token_usage,
        #                   retry_events, fallback_events, recorded_at, trace_source
        
        trace = ExecutionTrace(
            "run-1",           # run_id
            "task-1",          # task_id
            "inv-1",           # invocation_id
            "model-1",         # model_id
            "provider-1",      # provider_id
            "ONE_SHOT",        # execution_mode
            "res-1",           # reservation_id
            "2026-01-01T00:00:00Z",  # started_at
            "2026-01-01T00:00:01Z",  # completed_at
            1.0,               # duration_s
            "TEST",            # outcome
            "UNKNOWN",         # failure_category
            "UNKNOWN",         # failure_category_provenance
            "error msg",       # error_message
            "ErrorType",       # error_type
            "PRE_DISPATCH",    # failure_stage
            "UNKNOWN",         # usage_provenance
            {"input": 10},     # token_usage
            0,                 # retry_events
            0,                 # fallback_events
            "2026-01-01T00:00:02Z",  # recorded_at
            "lifecycle",       # trace_source
        )
        
        # Verify all positional args mapped correctly
        self.assertEqual(trace.run_id, "run-1")
        self.assertEqual(trace.task_id, "task-1")
        self.assertEqual(trace.invocation_id, "inv-1")
        self.assertEqual(trace.model_id, "model-1")
        self.assertEqual(trace.provider_id, "provider-1")
        self.assertEqual(trace.execution_mode, "ONE_SHOT")
        self.assertEqual(trace.reservation_id, "res-1")
        self.assertEqual(trace.started_at, "2026-01-01T00:00:00Z")
        self.assertEqual(trace.completed_at, "2026-01-01T00:00:01Z")
        self.assertEqual(trace.duration_s, 1.0)
        self.assertEqual(trace.outcome, "TEST")
        self.assertEqual(trace.failure_category, "UNKNOWN")
        self.assertEqual(trace.failure_category_provenance, "UNKNOWN")
        self.assertEqual(trace.error_message, "error msg")
        self.assertEqual(trace.error_type, "ErrorType")
        self.assertEqual(trace.failure_stage, "PRE_DISPATCH")
        self.assertEqual(trace.usage_provenance, "UNKNOWN")
        self.assertEqual(trace.token_usage, {"input": 10})
        self.assertEqual(trace.retry_events, 0)
        self.assertEqual(trace.fallback_events, 0)
        self.assertEqual(trace.recorded_at, "2026-01-01T00:00:02Z")
        self.assertEqual(trace.trace_source, "lifecycle")
        # coordinator_id should be None by default
        self.assertIsNone(trace.coordinator_id)
    
    def test_coordinator_id_keyword_only(self):
        """coordinator_id can be provided by keyword."""
        from orchestrator.trace import ExecutionTrace
        
        trace = ExecutionTrace(
            run_id="run-1",
            task_id="task-1",
            invocation_id="inv-1",
            coordinator_id="coord-1",
        )
        
        self.assertEqual(trace.coordinator_id, "coord-1")
    
    def test_coordinator_id_default_none(self):
        """Omitting coordinator_id produces None."""
        from orchestrator.trace import ExecutionTrace
        
        trace = ExecutionTrace(
            run_id="run-1",
            task_id="task-1",
            invocation_id="inv-1",
        )
        
        self.assertIsNone(trace.coordinator_id)
    
    def test_deduplication_key_unchanged(self):
        """The deduplication key includes coordinator_id."""
        from orchestrator.trace import ExecutionTrace, ExecutionTraceStore
        
        store = ExecutionTraceStore()
        
        trace1 = ExecutionTrace(run_id="run-1", task_id="task-1", invocation_id="inv-1")
        trace2 = ExecutionTrace(run_id="run-1", task_id="task-1", invocation_id="inv-1")
        
        self.assertTrue(store.record(trace1))
        self.assertFalse(store.record(trace2))  # Duplicate
    
    def test_jsonl_serialization_with_coordinator_id(self):
        """JSONL serialization and deserialization preserve coordinator ID."""
        import json

        from orchestrator.trace import ExecutionTrace
        
        trace = ExecutionTrace(
            run_id="run-1",
            task_id="task-1",
            invocation_id="inv-1",
            coordinator_id="coord-123",
        )
        
        data = trace.to_dict()
        self.assertEqual(data.get("coordinator_id"), "coord-123")
        
        # Round-trip through JSON
        json_str = json.dumps(data)
        loaded = json.loads(json_str)
        self.assertEqual(loaded.get("coordinator_id"), "coord-123")


if __name__ == "__main__":
    unittest.main()
