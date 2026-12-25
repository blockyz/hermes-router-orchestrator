"""Tests for the Orchestration Core.

All tests are deterministic and isolated.
No provider calls or live Hermes delegation.
"""

import sys
import unittest
from pathlib import Path as _ProjectPath
from typing import Any

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)

from orchestrator.acceptance import AcceptanceEvaluationResult, evaluate_acceptance
from orchestrator.accounting import (
    AccountableTotal,
    AccountingStatus,
    AccountingValidationError,
    TokenUsage,
)
from orchestrator.contracts import (
    AcceptanceCriterion,
    Artifact,
    CriterionResult,
    ExecutionMode,
    ParentRequest,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from orchestrator.dag import get_ready_tasks, topological_order, validate_dag
from orchestrator.lifecycle import (
    ConfirmationResult,
    DefinitivePreDispatchError,
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    InvocationOutcome,
    InvocationResult,
    LifecycleError,
    LifecycleState,
    ReservationAPI,
)
from orchestrator.results import (
    FailureCategory,
    InvocationRecord,
    TaskResult,
    aggregate_parent_result,
    classify_failure,
)
from orchestrator.states import (
    InvalidTransitionError,
    ParentState,
    ParentStateMachine,
    TaskState,
    TaskStateMachine,
    TerminationReason,
)

# === Contract Validation ===

class TestContractValidation(unittest.TestCase):
    def test_valid_task_contract(self):
        task = TaskContract(
            task_id="task-1",
            parent_request_id="parent-1",
            objective="Write a function",
            required_capability="ROUTINE_CODING",
            task_class="coding",
        )
        self.assertEqual(task.validate(), [])

    def test_missing_required_fields(self):
        task = TaskContract()
        errors = task.validate()
        self.assertIn("task_id is required", errors)
        self.assertIn("parent_request_id is required", errors)
        self.assertIn("objective is required", errors)

    def test_invalid_priority(self):
        task = TaskContract(
            task_id="t1", parent_request_id="p1", objective="test",
            required_capability="ROUTINE_CODING", task_class="coding", priority=0
        )
        errors = task.validate()
        self.assertTrue(any("priority" in e for e in errors))


# === DAG Validation ===

class TestDAGValidation(unittest.TestCase):
    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_valid_linear_dag(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertEqual(errors, [])

    def test_duplicate_task_ids(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="a", parent_request_id="p1", objective="a2",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("duplicate" in e for e in errors))

    def test_missing_dependency(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["nonexistent"]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("missing dependency" in e for e in errors))

    def test_self_dependency(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("self-dependency" in e for e in errors))

    def test_cycle_detection_complete_path(self):
        """Cycle detection should return complete cycle path with first=last."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["b"]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("circular" in e for e in errors))
        # Extract cycle path from error
        cycle_error = next(e for e in errors if "circular" in e)
        cycle_path = cycle_error.split("circular dependency: ")[1]
        nodes = cycle_path.split(" -> ")
        # First and last must be identical
        self.assertEqual(nodes[0], nodes[-1])

    def test_self_cycle(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        # Self-dependency is caught before cycle detection
        self.assertTrue(any("self-dependency" in e for e in errors))


# === Topological Order ===

class TestTopologicalOrder(unittest.TestCase):
    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_simple_order(self):
        tasks = [
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        order = topological_order(self._make_parent(tasks))
        self.assertEqual(order[0], "a")
        self.assertEqual(order[1], "b")

    def test_priority_ordering(self):
        """Higher priority tasks should be ordered first among ready tasks."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", priority=1),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", priority=10),
            TaskContract(task_id="c", parent_request_id="p1", objective="c",
                         required_capability="ROUTINE_CODING", task_class="coding", priority=5),
        ]
        order = topological_order(self._make_parent(tasks))
        # b (priority 10) should come first, then c (priority 5), then a (priority 1)
        self.assertEqual(order[0], "b")
        self.assertEqual(order[1], "c")
        self.assertEqual(order[2], "a")

    def test_stable_tie_breaking(self):
        """Equal priority should be broken by task_id."""
        tasks = [
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", priority=5),
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", priority=5),
        ]
        order = topological_order(self._make_parent(tasks))
        # Both priority 5, so a should come first (alphabetical)
        self.assertEqual(order[0], "a")
        self.assertEqual(order[1], "b")


# === Task Readiness ===

class TestTaskReadiness(unittest.TestCase):
    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_ready_task_no_deps(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        ready = get_ready_tasks(self._make_parent(tasks), completed=set(), failed=set(), running=set())
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0].task_id, "a")

    def test_blocked_by_failed_dependency(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        ready = get_ready_tasks(self._make_parent(tasks), completed=set(), failed={"a"}, running=set())
        self.assertEqual(len(ready), 0)

    def test_ready_after_dependency_succeeded(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        ready = get_ready_tasks(self._make_parent(tasks), completed={"a"}, failed=set(), running=set())
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0].task_id, "b")

    def test_independent_branch_after_failure(self):
        """Independent tasks should remain eligible after unrelated task fails."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="c", parent_request_id="p1", objective="c",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         dependencies=["a"]),
        ]
        # a fails, c is blocked, but b is independent and should still be ready
        ready = get_ready_tasks(self._make_parent(tasks), completed=set(), failed={"a"}, running=set())
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0].task_id, "b")

    def test_parent_cancelled_prevents_ready(self):
        """No new READY tasks after parent cancellation."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        ready = get_ready_tasks(self._make_parent(tasks), completed=set(),
                                failed=set(), running=set(), parent_cancelled=True)
        self.assertEqual(len(ready), 0)


# === State Machines ===

class TestStateMachines(unittest.TestCase):
    def test_task_valid_transitions(self):
        sm = TaskStateMachine("t1")
        self.assertEqual(sm.state, TaskState.PENDING)
        sm.transition(TaskState.READY)
        self.assertEqual(sm.state, TaskState.READY)
        sm.transition(TaskState.RUNNING)
        self.assertEqual(sm.state, TaskState.RUNNING)
        sm.transition(TaskState.SUCCEEDED)
        self.assertEqual(sm.state, TaskState.SUCCEEDED)
        self.assertTrue(sm.is_terminal())

    def test_task_illegal_transition(self):
        sm = TaskStateMachine("t1")
        sm.transition(TaskState.READY)
        sm.transition(TaskState.RUNNING)
        with self.assertRaises(InvalidTransitionError):
            sm.transition(TaskState.PENDING)

    def test_parent_valid_transitions(self):
        sm = ParentStateMachine("p1")
        self.assertEqual(sm.state, ParentState.PENDING)
        sm.transition(ParentState.RUNNING)
        self.assertEqual(sm.state, ParentState.RUNNING)
        sm.transition(ParentState.SUCCEEDED)
        self.assertEqual(sm.state, ParentState.SUCCEEDED)
        self.assertTrue(sm.is_terminal())

    def test_parent_partial_success(self):
        sm = ParentStateMachine("p1")
        sm.transition(ParentState.RUNNING)
        sm.transition(ParentState.PARTIALLY_SUCCEEDED)
        self.assertEqual(sm.state, ParentState.PARTIALLY_SUCCEEDED)

    def test_timeout_distinct_from_cancellation(self):
        """Timeout must not be recorded as user cancellation."""
        sm = TaskStateMachine("t1")
        sm.transition(TaskState.READY)
        sm.transition(TaskState.RUNNING)
        sm.transition(TaskState.FAILED, termination_reason=TerminationReason.TIMEOUT)
        self.assertEqual(sm.termination_reason, TerminationReason.TIMEOUT)

    def test_user_cancellation(self):
        """User cancellation must be recorded distinctly."""
        sm = TaskStateMachine("t1")
        sm.transition(TaskState.READY)
        sm.transition(TaskState.RUNNING)
        sm.transition(TaskState.CANCELLED, termination_reason=TerminationReason.USER_CANCELLED)
        self.assertEqual(sm.termination_reason, TerminationReason.USER_CANCELLED)


# === Acceptance Criteria ===

class TestAcceptanceCriteria(unittest.TestCase):
    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()

    def _make_criteria(self, mandatory_ids, optional_ids):
        criteria = []
        for cid in mandatory_ids:
            criteria.append(AcceptanceCriterion(
                criterion_id=cid, description=f"Crit {cid}",
                verification_type=VerificationType.AUTO, mandatory=True
            ))
        for cid in optional_ids:
            criteria.append(AcceptanceCriterion(
                criterion_id=cid, description=f"Crit {cid}",
                verification_type=VerificationType.AUTO, mandatory=False
            ))
        return criteria

    def _make_result(self, criterion_id, outcome):
        return CriterionResult(
            criterion_id=criterion_id,
            verification_outcome=outcome
        )

    def test_mandatory_passed(self):
        criteria = self._make_criteria(["a"], [])
        results = [self._make_result("a", VerificationOutcome.PASSED)]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertTrue(result.success)

    def test_mandatory_failed(self):
        criteria = self._make_criteria(["a"], [])
        results = [self._make_result("a", VerificationOutcome.FAILED)]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("FAILED" in e for e in result.errors))

    def test_mandatory_pending(self):
        criteria = self._make_criteria(["a"], [])
        results = [self._make_result("a", VerificationOutcome.PENDING)]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("PENDING" in e for e in result.errors))

    def test_mandatory_skipped(self):
        criteria = self._make_criteria(["a"], [])
        results = [self._make_result("a", VerificationOutcome.SKIPPED)]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("SKIPPED" in e for e in result.errors))

    def test_optional_failed_does_not_fail_task(self):
        criteria = self._make_criteria(["a"], ["b"])
        results = [
            self._make_result("a", VerificationOutcome.PASSED),
            self._make_result("b", VerificationOutcome.FAILED),
        ]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertTrue(result.success)

    def test_optional_pending_does_not_fail_task(self):
        criteria = self._make_criteria(["a"], ["b"])
        results = [
            self._make_result("a", VerificationOutcome.PASSED),
            self._make_result("b", VerificationOutcome.PENDING),
        ]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertTrue(result.success)

    def test_missing_mandatory_result(self):
        criteria = self._make_criteria(["a"], [])
        results = []
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("missing" in e for e in result.errors))

    def test_duplicate_criterion_result(self):
        criteria = self._make_criteria(["a"], [])
        results = [
            self._make_result("a", VerificationOutcome.PASSED),
            self._make_result("a", VerificationOutcome.FAILED),
        ]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("duplicate" in e for e in result.errors))

    def test_unknown_criterion_result_id(self):
        criteria = self._make_criteria(["a"], [])
        results = [self._make_result("unknown", VerificationOutcome.PASSED)]
        result = evaluate_acceptance("t1", criteria, results)
        self.assertFalse(result.success)
        self.assertTrue(any("unknown" in e for e in result.errors))


# === Accounting ===

class TestAccounting(unittest.TestCase):
    def test_actual_with_zero(self):
        usage = TokenUsage(value=0, accounting_status=AccountingStatus.ACTUAL)
        self.assertEqual(usage.value, 0)

    def test_actual_with_null_rejected(self):
        with self.assertRaises(AccountingValidationError):
            TokenUsage(value=None, accounting_status=AccountingStatus.ACTUAL)

    def test_estimated_with_zero(self):
        usage = TokenUsage(value=0, accounting_status=AccountingStatus.ESTIMATED)
        self.assertEqual(usage.value, 0)

    def test_estimated_with_null_rejected(self):
        with self.assertRaises(AccountingValidationError):
            TokenUsage(value=None, accounting_status=AccountingStatus.ESTIMATED)

    def test_unknown_has_null_value(self):
        usage = TokenUsage(value=100, accounting_status=AccountingStatus.UNKNOWN)
        self.assertIsNone(usage.value)

    def test_negative_value_rejected(self):
        with self.assertRaises(AccountingValidationError):
            TokenUsage(value=-1, accounting_status=AccountingStatus.ACTUAL)

    def test_separate_aggregation_totals(self):
        total = AccountableTotal()
        total.add(TokenUsage(value=100, accounting_status=AccountingStatus.ACTUAL))
        total.add(TokenUsage(value=50, accounting_status=AccountingStatus.ESTIMATED))
        total.add(TokenUsage(value=None, accounting_status=AccountingStatus.UNKNOWN))
        self.assertEqual(total.actual_total, 100)
        self.assertEqual(total.estimated_total, 50)
        self.assertTrue(total.has_unknown)
        self.assertEqual(total.actual_count, 1)
        self.assertEqual(total.estimated_count, 1)
        self.assertEqual(total.unknown_count, 1)

    def test_multiple_invocation_aggregation(self):
        total = AccountableTotal()
        total.add(TokenUsage(value=10, accounting_status=AccountingStatus.ACTUAL))
        total.add(TokenUsage(value=20, accounting_status=AccountingStatus.ACTUAL))
        total.add(TokenUsage(value=5, accounting_status=AccountingStatus.ESTIMATED))
        self.assertEqual(total.actual_total, 30)
        self.assertEqual(total.estimated_total, 5)
        self.assertEqual(total.actual_count, 2)
        self.assertEqual(total.estimated_count, 1)


# === Invocation Records ===

class TestInvocationRecords(unittest.TestCase):
    def test_invocation_record(self):
        inv = InvocationRecord(
            invocation_id="inv-1",
            task_id="task-1",
            requested_model="coder flash koskon",
            resolved_model="coder flash koskon",
            physical_upstream_model=None,
        )
        self.assertIsNone(inv.physical_upstream_model)

    def test_multiple_invocations(self):
        task = TaskResult(task_id="t1", parent_request_id="p1")
        task.invocations = [
            InvocationRecord(invocation_id="inv-1", task_id="t1", sequence=1),
            InvocationRecord(invocation_id="inv-2", task_id="t1", sequence=2),
        ]
        self.assertEqual(len(task.invocations), 2)


# === Failure Classification ===

class TestFailureClassification(unittest.TestCase):
    def test_explicit_category(self):
        result = classify_failure(
            error_code="PROVIDER_TIMEOUT",
            error_message="Provider timeout",
            explicit_category=FailureCategory.PROVIDER
        )
        self.assertEqual(result.category, FailureCategory.PROVIDER)

    def test_ambiguous_error_produces_unknown(self):
        result = classify_failure(
            error_code=None,
            error_message="Something went wrong",
        )
        self.assertEqual(result.category, FailureCategory.UNKNOWN)
        self.assertTrue(result.is_ambiguous)

    def test_classification_provenance(self):
        result = classify_failure(
            error_code="QUOTA_EXCEEDED",
            error_message="Quota exceeded",
            explicit_category=FailureCategory.QUOTA,
            classification_provenance="manual_review"
        )
        self.assertEqual(result.category, FailureCategory.QUOTA)
        self.assertEqual(result.evidence.classification_provenance, "manual_review")


# === Parent Aggregation ===

def _make_succeeded_result(task_id, parent_request_id="p1"):
    """Helper to create a valid SUCCEEDED TaskResult."""
    criteria = [AcceptanceCriterion(
        criterion_id="c1", description="d",
        verification_type=VerificationType.AUTO, mandatory=True
    )]
    result = TaskResult(task_id=task_id, parent_request_id=parent_request_id)
    result.criterion_results = [CriterionResult(
        criterion_id="c1", verification_outcome=VerificationOutcome.PASSED
    )]
    result.evaluate_and_transition_to_success(criteria)
    return result


class TestParentAggregation(unittest.TestCase):
    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()

    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_all_required_succeeded(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [_make_succeeded_result("a")]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.SUCCEEDED)

    def test_required_failed(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [
            TaskResult(task_id="a", parent_request_id="p1", state=TaskState.FAILED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.FAILED)

    def test_optional_failure_does_not_fail_parent(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=False),
        ]
        results = [
            _make_succeeded_result("a"),
            TaskResult(task_id="b", parent_request_id="p1", state=TaskState.FAILED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.SUCCEEDED)

    def test_partial_success(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [
            _make_succeeded_result("a"),
            TaskResult(task_id="b", parent_request_id="p1", state=TaskState.FAILED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.PARTIALLY_SUCCEEDED)

    def test_all_cancelled_parent_cancelled(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [
            TaskResult(task_id="a", parent_request_id="p1", state=TaskState.CANCELLED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.CANCELLED)


# === Artifact Ownership ===

class TestArtifactOwnership(unittest.TestCase):
    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_conflicting_artifact_producers(self):
        """Two tasks claiming the same artifact path is a conflict."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="/output/result.txt")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="/output/result.txt")]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("artifact ownership conflict" in e for e in errors))

    def test_valid_independent_outputs(self):
        """Different artifact paths are not conflicts."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="/output/a.txt")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="/output/b.txt")]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertEqual(errors, [])


# === Phase 2.7A.2 Invariant Tests ===

class TestAcceptanceEnforcement(unittest.TestCase):
    """Tests for the acceptance enforcement invariant."""

    def test_direct_construction_as_succeeded_without_evaluation_rejected(self):
        """Direct construction as SUCCEEDED without acceptance evaluation must be rejected."""
        from orchestrator.results import TaskResultError
        with self.assertRaises(TaskResultError):
            TaskResult(task_id="t1", parent_request_id="p1", state=TaskState.SUCCEEDED)

    def test_direct_mutation_to_succeeded_rejected(self):
        """Direct mutation to SUCCEEDED without valid acceptance must be rejected."""
        from orchestrator.results import TaskResultError
        result = TaskResult(task_id="t1", parent_request_id="p1")
        with self.assertRaises(TaskResultError):
            result.state = TaskState.SUCCEEDED

    def test_successful_transition_with_valid_criteria(self):
        """Transition to SUCCEEDED succeeds when all mandatory criteria pass."""
        criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="Test",
                verification_type=VerificationType.AUTO, mandatory=True
            )
        ]
        result = TaskResult(task_id="t1", parent_request_id="p1")
        result.criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)
        ]
        success = result.evaluate_and_transition_to_success(criteria)
        self.assertTrue(success)
        self.assertEqual(result.state, TaskState.SUCCEEDED)
        self.assertIsNotNone(result.acceptance_evaluation)

    def test_transition_fails_with_mandatory_failed(self):
        """Transition to SUCCEEDED fails when mandatory criterion is FAILED."""
        criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="Test",
                verification_type=VerificationType.AUTO, mandatory=True
            )
        ]
        result = TaskResult(task_id="t1", parent_request_id="p1")
        result.criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.FAILED)
        ]
        success = result.evaluate_and_transition_to_success(criteria)
        self.assertFalse(success)
        self.assertNotEqual(result.state, TaskState.SUCCEEDED)

    def test_optional_failure_does_not_prevent_success(self):
        """Optional criterion failure does not prevent SUCCEEDED transition."""
        criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="Mandatory",
                verification_type=VerificationType.AUTO, mandatory=True
            ),
            AcceptanceCriterion(
                criterion_id="c2", description="Optional",
                verification_type=VerificationType.AUTO, mandatory=False
            ),
        ]
        result = TaskResult(task_id="t1", parent_request_id="p1")
        result.criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED),
            CriterionResult(criterion_id="c2", verification_outcome=VerificationOutcome.FAILED),
        ]
        success = result.evaluate_and_transition_to_success(criteria)
        self.assertTrue(success)
        self.assertEqual(result.state, TaskState.SUCCEEDED)

    def test_repeated_transition_is_idempotent(self):
        """Repeated successful transition is idempotent."""
        criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="Test",
                verification_type=VerificationType.AUTO, mandatory=True
            )
        ]
        result = TaskResult(task_id="t1", parent_request_id="p1")
        result.criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)
        ]
        result.evaluate_and_transition_to_success(criteria)
        # Second call should also succeed
        success = result.evaluate_and_transition_to_success(criteria)
        self.assertTrue(success)


class TestParentCompletionPolicy(unittest.TestCase):
    """Tests for parent completion policy truth table."""

    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()

    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def test_all_required_succeeded(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1")]
        # Need valid acceptance to set SUCCEEDED
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                        verification_type=VerificationType.AUTO, mandatory=True)]
        results[0].criterion_results = [CriterionResult(criterion_id="c1",
                                                         verification_outcome=VerificationOutcome.PASSED)]
        results[0].evaluate_and_transition_to_success(criteria)
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.SUCCEEDED)

    def test_required_failed(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1", state=TaskState.FAILED)]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.FAILED)

    def test_required_blocked(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1", state=TaskState.BLOCKED)]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.FAILED)

    def test_required_pending_returns_running(self):
        """PENDING required task must not convert to FAILED."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1", state=TaskState.PENDING)]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.RUNNING)

    def test_required_running_returns_running(self):
        """RUNNING required task must not convert to FAILED."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1", state=TaskState.RUNNING)]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.RUNNING)

    def test_mixed_required_success_and_failure(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        # a succeeds, b fails
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                        verification_type=VerificationType.AUTO, mandatory=True)]
        a_result = TaskResult(task_id="a", parent_request_id="p1")
        a_result.criterion_results = [CriterionResult(criterion_id="c1",
                                                       verification_outcome=VerificationOutcome.PASSED)]
        a_result.evaluate_and_transition_to_success(criteria)
        b_result = TaskResult(task_id="b", parent_request_id="p1", state=TaskState.FAILED)
        state = aggregate_parent_result(self._make_parent(tasks), [a_result, b_result])
        self.assertEqual(state, ParentState.PARTIALLY_SUCCEEDED)

    def test_all_cancelled(self):
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [TaskResult(task_id="a", parent_request_id="p1", state=TaskState.CANCELLED)]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.CANCELLED)


class TestCancellationSemantics(unittest.TestCase):
    """Tests for parent cancellation semantics."""

    def test_cancellation_with_only_pending_tasks(self):
        """Cancellation with pending tasks: no new READY tasks."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        parent = ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)
        ready = get_ready_tasks(parent, completed=set(), failed=set(),
                                running=set(), parent_cancelled=True)
        self.assertEqual(len(ready), 0)

    def test_cancellation_with_running_tasks(self):
        """Cancellation with running tasks: running tasks are not made READY."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        parent = ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)
        # a is running, b is pending
        ready = get_ready_tasks(parent, completed=set(), failed=set(),
                                running={"a"}, parent_cancelled=True)
        self.assertEqual(len(ready), 0)

    def test_repeated_cancellation_is_idempotent(self):
        """Repeated cancellation does not change behavior."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding"),
        ]
        parent = ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)
        ready1 = get_ready_tasks(parent, completed=set(), failed=set(),
                                  running=set(), parent_cancelled=True)
        ready2 = get_ready_tasks(parent, completed=set(), failed=set(),
                                  running=set(), parent_cancelled=True)
        self.assertEqual(ready1, ready2)


class TestArtifactNormalization(unittest.TestCase):
    """Tests for artifact path normalization."""

    def test_case_insensitive_conflict(self):
        """Paths differing only in case should be detected as conflicts on Windows."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="/Output/Result.TXT")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="/output/result.txt")]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("artifact ownership conflict" in e for e in errors))

    def test_dot_segments_normalized(self):
        """Paths with '.' segments should be normalized."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="output/./result.txt")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="output/result.txt")]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertTrue(any("artifact ownership conflict" in e for e in errors))

    def test_different_paths_no_conflict(self):
        """Different normalized paths should not conflict."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="/output/a.txt")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="/output/b.txt")]),
        ]
        errors = validate_dag(self._make_parent(tasks))
        self.assertEqual(errors, [])

    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)


# === Phase 2.7A.4 Defect Closure Tests ===

class TestArtifactPathContainment(unittest.TestCase):
    """Tests for path-component-aware artifact containment."""

    def test_root_relative_valid(self):
        """Root-relative path should be valid."""
        from orchestrator.dag import normalize_artifact_path
        result = normalize_artifact_path("output/result.txt")
        self.assertIsNotNone(result)
        from orchestrator.dag import ARTIFACT_ROOT
        self.assertEqual(result, ARTIFACT_ROOT.replace("\\", "/").lower().lstrip("/") + "/output/result.txt")

    def test_equivalent_absolute_valid(self):
        """Equivalent absolute path should resolve to same canonical identity."""
        from orchestrator.dag import normalize_artifact_path
        rel = normalize_artifact_path("output/result.txt")
        abs_path = normalize_artifact_path(_PROJECT + "/orchestrator/output/result.txt")
        self.assertIsNotNone(rel)
        self.assertIsNotNone(abs_path)
        self.assertEqual(rel, abs_path)

    def test_case_variation(self):
        """Case differences should normalize to same identity."""
        from orchestrator.dag import normalize_artifact_path
        a = normalize_artifact_path("Output/Result.TXT")
        b = normalize_artifact_path("output/result.txt")
        self.assertEqual(a, b)

    def test_separator_variation(self):
        """Backslash and forward slash should normalize to same identity."""
        from orchestrator.dag import normalize_artifact_path
        a = normalize_artifact_path("output\\result.txt")
        b = normalize_artifact_path("output/result.txt")
        self.assertEqual(a, b)

    def test_dot_segments(self):
        """Dot segments should be resolved."""
        from orchestrator.dag import normalize_artifact_path
        a = normalize_artifact_path("output/./result.txt")
        b = normalize_artifact_path("output/result.txt")
        self.assertEqual(a, b)

    def test_parent_traversal_rejected(self):
        """Path traversal outside root should be rejected."""
        from orchestrator.dag import normalize_artifact_path
        result = normalize_artifact_path("../../etc/passwd")
        self.assertIsNone(result)

    def test_sibling_prefix_rejected(self):
        """Sibling-prefix path like orchestrator2 should be rejected."""
        from orchestrator.dag import normalize_artifact_path
        result = normalize_artifact_path(_PROJECT + "/orchestrator2/file.txt")
        self.assertIsNone(result)

    def test_different_drive_rejected(self):
        """Different drive should be rejected."""
        from orchestrator.dag import normalize_artifact_path
        result = normalize_artifact_path("C:/hermes/orchestrator/file.txt")
        self.assertIsNone(result)

    def test_unc_path_rejected(self):
        """UNC paths should be rejected."""
        from orchestrator.dag import normalize_artifact_path
        result = normalize_artifact_path("//server/share/file.txt")
        self.assertIsNone(result)

    def test_duplicate_canonical_identity(self):
        """Duplicate canonical paths should be detected as conflicts."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-1", path="output/result.txt")]),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding",
                         expected_artifacts=[Artifact(artifact_id="art-2", path="output/RESULT.TXT")]),
        ]
        parent = ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)
        errors = validate_dag(parent)
        self.assertTrue(any("artifact ownership conflict" in e for e in errors))


class TestAcceptanceRegistryLifecycle(unittest.TestCase):
    """Tests for acceptance registry bounded retention and lifecycle."""

    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()

    def test_fabricated_evaluation_rejected(self):
        """Manually constructed evaluation should not authorize success."""
        from orchestrator.results import TaskResultError
        # Fabricate an evaluation (not from evaluate_acceptance)
        fake_eval = AcceptanceEvaluationResult(task_id="t1", success=True)
        with self.assertRaises(TaskResultError):
            TaskResult(task_id="t1", parent_request_id="p1",
                       state=TaskState.SUCCEEDED, acceptance_evaluation=fake_eval)

    def test_wrong_task_id_rejected(self):
        """Evaluation for different task should not authorize success."""
        from orchestrator.acceptance import evaluate_acceptance
        from orchestrator.results import TaskResult, TaskResultError
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                         verification_type=VerificationType.AUTO, mandatory=True)]
        results = [CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)]
        # Evaluate for task "t1"
        evaluate_acceptance("t1", criteria, results)
        # Try to use it for task "t2"
        result = TaskResult(task_id="t2", parent_request_id="p1")
        result.criterion_results = results
        with self.assertRaises(TaskResultError):
            result.state = TaskState.SUCCEEDED

    def test_identical_repeated_evaluation(self):
        """Identical repeated evaluation should have deterministic behavior."""
        from orchestrator.acceptance import evaluate_acceptance
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                         verification_type=VerificationType.AUTO, mandatory=True)]
        results = [CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)]
        eval1 = evaluate_acceptance("t1", criteria, results)
        eval2 = evaluate_acceptance("t1", criteria, results)
        self.assertEqual(eval1.success, eval2.success)

    def test_conflicting_repeated_evaluation(self):
        """Conflicting repeated evaluation should be rejected."""
        from orchestrator.acceptance import evaluate_acceptance
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                         verification_type=VerificationType.AUTO, mandatory=True)]
        results_pass = [CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)]
        results_fail = [CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.FAILED)]
        eval1 = evaluate_acceptance("t1", criteria, results_pass)
        self.assertTrue(eval1.success)
        eval2 = evaluate_acceptance("t1", criteria, results_fail)
        self.assertFalse(eval2.success)

    def test_registry_bounded(self):
        """Registry should have bounded retention."""
        from orchestrator.acceptance import (
            clear_valid_evaluations,
            evaluate_acceptance,
            registry_size,
        )
        clear_valid_evaluations()
        # Create many evaluations
        for i in range(1100):
            criteria = [AcceptanceCriterion(criterion_id=f"c{i}", description="d",
                                             verification_type=VerificationType.AUTO, mandatory=True)]
            results = [CriterionResult(criterion_id=f"c{i}", verification_outcome=VerificationOutcome.PASSED)]
            evaluate_acceptance(f"task{i}", criteria, results)
        # Registry should not exceed max
        self.assertLessEqual(registry_size(), 1000)

    def test_release_evaluation(self):
        """Releasing evaluation should remove it from registry."""
        from orchestrator.acceptance import (
            clear_valid_evaluations,
            evaluate_acceptance,
            registry_size,
            release_evaluation,
        )
        clear_valid_evaluations()
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                         verification_type=VerificationType.AUTO, mandatory=True)]
        results = [CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)]
        evaluate_acceptance("t1", criteria, results)
        self.assertEqual(registry_size(), 1)
        release_evaluation("t1", frozenset(["c1"]))
        self.assertEqual(registry_size(), 0)

    def test_repeated_cleanup_idempotent(self):
        """Repeated cleanup should be idempotent."""
        from orchestrator.acceptance import (
            clear_valid_evaluations,
            registry_size,
            release_evaluation,
        )
        clear_valid_evaluations()
        release_evaluation("nonexistent", frozenset(["c1"]))
        self.assertEqual(registry_size(), 0)


class TestAllRequiredPolicy(unittest.TestCase):
    """Tests for ALL_REQUIRED parent completion policy."""

    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()

    def _make_parent(self, tasks):
        return ParentRequest(parent_request_id="p1", objective="test", tasks=tasks)

    def _make_succeeded_result(self, task_id):
        criteria = [AcceptanceCriterion(criterion_id="c1", description="d",
                                         verification_type=VerificationType.AUTO, mandatory=True)]
        result = TaskResult(task_id=task_id, parent_request_id="p1")
        result.criterion_results = [CriterionResult(criterion_id="c1",
                                                     verification_outcome=VerificationOutcome.PASSED)]
        result.evaluate_and_transition_to_success(criteria)
        return result

    def test_optional_success_alone_never_partially_succeeded(self):
        """Optional success alone must never produce PARTIALLY_SUCCEEDED."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=False),
        ]
        # Required task fails, optional succeeds
        results = [
            TaskResult(task_id="a", parent_request_id="p1", state=TaskState.FAILED),
            self._make_succeeded_result("b"),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.FAILED)

    def test_required_failure_with_optional_failure(self):
        """Required failure with optional failure should be FAILED."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=False),
        ]
        results = [
            TaskResult(task_id="a", parent_request_id="p1", state=TaskState.FAILED),
            TaskResult(task_id="b", parent_request_id="p1", state=TaskState.FAILED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.FAILED)

    def test_mixed_required_success_and_failure(self):
        """At least one required succeeds and another required fails → PARTIALLY_SUCCEEDED."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
            TaskContract(task_id="b", parent_request_id="p1", objective="b",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        results = [
            self._make_succeeded_result("a"),
            TaskResult(task_id="b", parent_request_id="p1", state=TaskState.FAILED),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), results)
        self.assertEqual(state, ParentState.PARTIALLY_SUCCEEDED)

    def test_empty_parent_with_tasks(self):
        """Empty results with tasks should be PENDING."""
        tasks = [
            TaskContract(task_id="a", parent_request_id="p1", objective="a",
                         required_capability="ROUTINE_CODING", task_class="coding", required=True),
        ]
        state = aggregate_parent_result(self._make_parent(tasks), [])
        self.assertEqual(state, ParentState.PENDING)

    def test_empty_parent_no_tasks(self):
        """No tasks at all should be FAILED."""
        state = aggregate_parent_result(self._make_parent([]), [])
        self.assertEqual(state, ParentState.FAILED)


# === Phase 2.7B.1 Lifecycle Tests ===

class FakeExecutionAdapter(ExecutionAdapter):
    """Fake execution adapter for testing."""
    
    def __init__(self, outcomes: dict[str, InvocationOutcome] | None = None,
                 confirmations: dict[str, ConfirmationResult] | None = None):
        self.outcomes = outcomes or {}
        self.confirmations = confirmations or {}
        self.invocations: list[dict] = []
        self.confirmations_called: list[str] = []
    
    def invoke(self, task: TaskContract, reservation_id: str) -> InvocationResult:
        self.invocations.append({
            "task_id": task.task_id,
            "reservation_id": reservation_id,
        })
        outcome = self.outcomes.get(task.task_id, InvocationOutcome.COMPLETED_SUCCESSFULLY)
        return InvocationResult(
            outcome=outcome,
            task_id=task.task_id,
            requested_model="test-model",
            resolved_model="test-model",
            provider="test-provider",
        )
    
    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        self.confirmations_called.append(invocation_id)
        return self.confirmations.get(invocation_id, ConfirmationResult.CONFIRMED)


class FakeReservationAPI(ReservationAPI):
    """Fake reservation API for testing."""
    
    def __init__(self):
        self.reservations: dict[str, dict] = {}
        self._next_id = 1
    
    def create_reservation(self, quota_identity: str, run_id: str, model_id: str,
                          estimated_requests: int = 1, ttl_seconds: int = 300) -> dict[str, Any]:
        reservation_id = f"res-{self._next_id}"
        self._next_id += 1
        self.reservations[reservation_id] = {
            "reservation_id": reservation_id,
            "quota_identity": quota_identity,
            "run_id": run_id,
            "model_id": model_id,
            "status": "RESERVED",
        }
        return self.reservations[reservation_id]
    
    def consume_reservation(self, reservation_id: str) -> dict[str, Any]:
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "CONSUMED"
        return {"reservation_id": reservation_id, "status": "CONSUMED"}
    
    def release_reservation(self, reservation_id: str) -> dict[str, Any]:
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "RELEASED"
        return {"reservation_id": reservation_id, "status": "RELEASED"}
    
    def mark_unknown_outcome(self, reservation_id: str) -> dict[str, Any]:
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "UNKNOWN_OUTCOME"
        return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
    
    def claim_dispatch(self, reservation_id: str) -> dict[str, Any] | None:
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
    
    def clear_dispatch(self, reservation_id: str) -> None:
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["dispatched_at"] = None


class TestLifecycleCoordinator(unittest.TestCase):
    """Tests for ExecutionLifecycleCoordinator."""
    
    def setUp(self):
        from orchestrator.acceptance import clear_valid_evaluations
        clear_valid_evaluations()
    
    def _make_task(self, task_id="t1", required=True):
        return TaskContract(
            task_id=task_id,
            parent_request_id="p1",
            objective="test",
            required_capability="ROUTINE_CODING",
            task_class="coding",
            required=required,
        )
    
    def _make_coordinator(self, adapter=None, reservation_api=None):
        adapter = adapter or FakeExecutionAdapter()
        reservation_api = reservation_api or FakeReservationAPI()
        return ExecutionLifecycleCoordinator(adapter, reservation_api), adapter, reservation_api
    
    def test_prepare_task(self):
        """Task preparation sets state to READY."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.READY)
    
    def test_request_reservation_success(self):
        """Successful reservation sets state to RESERVED."""
        coordinator, _, reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.RESERVED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "RESERVED")
    
    def test_start_execution(self):
        """Starting execution sets state to EXECUTION_STARTED."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_STARTED)
    
    def test_complete_execution_success(self):
        """Successful execution sets state to EXECUTION_SUCCEEDED."""
        coordinator, _, reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        result = InvocationResult(outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY, task_id="t1")
        coordinator.complete_execution(task, result)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_SUCCEEDED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "CONSUMED")
    
    def test_complete_execution_failure(self):
        """Failed execution sets state to EXECUTION_FAILED."""
        coordinator, _, reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        result = InvocationResult(outcome=InvocationOutcome.FAILED, task_id="t1")
        coordinator.complete_execution(task, result)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_FAILED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_complete_execution_unknown(self):
        """Unknown outcome sets state to UNKNOWN_OUTCOME."""
        coordinator, _, reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        result = InvocationResult(outcome=InvocationOutcome.UNKNOWN, task_id="t1")
        coordinator.complete_execution(task, result)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_evaluate_acceptance_success(self):
        """Successful acceptance sets state to FINALIZED."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        task.acceptance_criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="d",
                verification_type=VerificationType.AUTO, mandatory=True
            )
        ]
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        coordinator.complete_execution(task, InvocationResult(outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY, task_id="t1"))
        
        criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.PASSED)
        ]
        evaluation = coordinator.evaluate_acceptance(task, criterion_results)
        self.assertTrue(evaluation.success)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.FINALIZED)
    
    def test_evaluate_acceptance_rejected(self):
        """Failed acceptance sets state to ACCEPTANCE_REJECTED."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        task.acceptance_criteria = [
            AcceptanceCriterion(
                criterion_id="c1", description="d",
                verification_type=VerificationType.AUTO, mandatory=True
            )
        ]
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        coordinator.complete_execution(task, InvocationResult(outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY, task_id="t1"))
        
        criterion_results = [
            CriterionResult(criterion_id="c1", verification_outcome=VerificationOutcome.FAILED)
        ]
        evaluation = coordinator.evaluate_acceptance(task, criterion_results)
        self.assertFalse(evaluation.success)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.ACCEPTANCE_REJECTED)
    
    def test_release_reservation_before_start(self):
        """Releasing reservation before start sets state to FINALIZED."""
        coordinator, _, reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.release_reservation_before_start(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.FINALIZED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "RELEASED")
    
    def test_no_execution_without_reservation(self):
        """Cannot start execution without reservation."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        with self.assertRaises(LifecycleError):
            coordinator.start_execution(task)
    
    def test_duplicate_prepare_rejected(self):
        """Duplicate prepare is rejected."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        with self.assertRaises(LifecycleError):
            coordinator.prepare_task(task)
    
    def test_duplicate_reservation_rejected(self):
        """Duplicate reservation request is rejected."""
        coordinator, _, _ = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        with self.assertRaises(LifecycleError):
            coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
    
    # === Phase 2.7B.1.1 Invocation Boundary Tests ===
    
    def test_confirm_start_called(self):
        """confirm_start() is actually called through the coordinator."""
        adapter = FakeExecutionAdapter()
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(len(adapter.confirmations_called), 1)
        self.assertEqual(adapter.confirmations_called[0], "t1")
    
    def test_no_execution_started_without_confirmation(self):
        """Execution cannot enter EXECUTION_STARTED without adapter confirmation."""
        adapter = FakeExecutionAdapter(confirmations={"t1": ConfirmationResult.REJECTED})
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertNotEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_STARTED)
    
    def test_rejected_before_start_releases_reservation(self):
        """Definitive REJECTED_BEFORE_START releases the reservation."""
        adapter = FakeExecutionAdapter(outcomes={"t1": InvocationOutcome.REJECTED_BEFORE_START})
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_FAILED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "RELEASED")
    
    def test_ambiguous_confirmation_produces_unknown(self):
        """Ambiguous start confirmation produces UNKNOWN_OUTCOME."""
        adapter = FakeExecutionAdapter(confirmations={"t1": ConfirmationResult.AMBIGUOUS})
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_confirmation_failure_definitive_releases(self):
        """Confirmation failure with definitive pre-start evidence releases reservation."""
        adapter = FakeExecutionAdapter(confirmations={"t1": ConfirmationResult.REJECTED})
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_FAILED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "RELEASED")
    
    def test_duplicate_terminal_event_rejected(self):
        """Duplicate terminal events cannot overwrite the first terminal outcome."""
        coordinator, _adapter, _reservation_api = self._make_coordinator()
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        coordinator.complete_execution(task, InvocationResult(outcome=InvocationOutcome.FAILED, task_id="t1"))
        # Try to complete again with a different outcome
        with self.assertRaises(LifecycleError):
            coordinator.complete_execution(task, InvocationResult(outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY, task_id="t1"))
    
    # === Phase 2.7B.1.2 Exception Safety Tests ===
    
    def test_invoke_raises_untyped_exception_unknown_outcome(self):
        """invoke() raises unexpected exception: UNKNOWN_OUTCOME, reservation marked."""
        class RaisingAdapter(FakeExecutionAdapter):
            def invoke(self, task, reservation_id):
                raise RuntimeError("network failure")
        
        adapter = RaisingAdapter()
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_invoke_definitive_pre_dispatch_error_released(self):
        """invoke() raises DefinitivePreDispatchError: RELEASED."""
        class DefinitiveAdapter(FakeExecutionAdapter):
            def invoke(self, task, reservation_id):
                raise DefinitivePreDispatchError(reason="model not available")
        
        adapter = DefinitiveAdapter()
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.EXECUTION_FAILED)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "RELEASED")
    
    def test_confirm_start_raises_unknown_outcome(self):
        """confirm_start() raises: UNKNOWN_OUTCOME."""
        class RaisingConfirmAdapter(FakeExecutionAdapter):
            def confirm_start(self, invocation_id):
                raise RuntimeError("timeout")
        
        adapter = RaisingConfirmAdapter()
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertEqual(reservation_api.reservations[reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_no_ambiguous_path_releases_reservation(self):
        """No ambiguous invocation path releases a reservation."""
        # Test all ambiguous paths
        for confirmation in [ConfirmationResult.AMBIGUOUS]:
            adapter = FakeExecutionAdapter(confirmations={"t1": confirmation})
            reservation_api = FakeReservationAPI()
            coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
            task = self._make_task()
            coordinator.prepare_task(task)
            reservation_id = coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
            coordinator.start_execution(task)
            self.assertNotEqual(reservation_api.reservations[reservation_id]["status"], "RELEASED")
    
    def test_attempt_evidence_preserved(self):
        """Attempt evidence preserves the failure classification."""
        class RaisingAdapter(FakeExecutionAdapter):
            def invoke(self, task, reservation_id):
                raise RuntimeError("network failure")
        
        adapter = RaisingAdapter()
        reservation_api = FakeReservationAPI()
        coordinator = ExecutionLifecycleCoordinator(adapter, reservation_api)
        task = self._make_task()
        coordinator.prepare_task(task)
        coordinator.request_reservation(task, "quota-1", "model-1", "run-1")
        coordinator.start_execution(task)
        attempts = coordinator.get_attempts("t1")
        self.assertTrue(len(attempts) > 0)
        self.assertEqual(attempts[0]["type"], "unknown_outcome")
        self.assertIn("network failure", attempts[0]["reason"])


class FakeScheduler:
    """Fake Scheduler for integration tests."""
    
    def __init__(self, selected_model="test-model", quota_identity="quota-1",
                 provider="test-provider", execution_mode="AGENTIC"):
        self.selected_model = selected_model
        self.quota_identity = quota_identity
        self.provider = provider
        self.execution_mode = execution_mode
        self.reservations: dict[str, dict] = {}
        self._counter = 0
    
    def schedule(self, contract, run_id, task_id):
        """Return a simple namespace with the required fields."""
        class Decision:
            pass
        d = Decision()
        d.task_id = task_id
        d.run_id = run_id
        d.task_class = contract.task_class
        d.execution_mode = self.execution_mode
        d.candidates = []
        d.rejected = []
        d.selected_model = self.selected_model
        d.provider = self.provider
        d.quota_identity = self.quota_identity
        d.capability_evidence = "VERIFIED"
        d.capability_group = getattr(contract, 'required_capability', None) or "coding"
        d.selection_reason = "test"
        d.quota_state = "OK"
        d.budget_reservations = {}
        d.usage_state = "UNKNOWN"
        d.fallback_eligible = True
        d.decision_timestamp = "2026-01-01T00:00:00Z"
        return d
    
    def create_reservation(self, quota_identity, run_id, model_id, estimated_requests=1, ttl_seconds=300, idempotency_key=None):
        # If idempotency_key is provided and we have an existing reservation with that key,
        # return it (idempotent)
        if idempotency_key:
            for res in self.reservations.values():
                if res.get("idempotency_key") == idempotency_key:
                    res_copy = dict(res)
                    res_copy["idempotent"] = True
                    return res_copy
        
        self._counter += 1
        reservation_id = f"res-{self._counter}"
        self.reservations[reservation_id] = {
            "reservation_id": reservation_id,
            "quota_identity": quota_identity,
            "run_id": run_id,
            "model_id": model_id,
            "status": "RESERVED",
        }
        if idempotency_key:
            self.reservations[reservation_id]["idempotency_key"] = idempotency_key
        return dict(self.reservations[reservation_id], idempotent=False)
    
    def get_reservation_by_idempotency_key(self, idempotency_key):
        for res_id, res in self.reservations.items():
            if res.get("idempotency_key") == idempotency_key:
                return {
                    "reservation_id": res_id,
                    "quota_identity": res["quota_identity"],
                    "run_id": res["run_id"],
                    "model_id": res["model_id"],
                    "status": res["status"],
                }
        return None
    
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
    
    def consume_reservation(self, reservation_id):
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "CONSUMED"
        return {"reservation_id": reservation_id, "status": "CONSUMED"}
    
    def release_reservation(self, reservation_id):
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "RELEASED"
        return {"reservation_id": reservation_id, "status": "RELEASED"}
    
    def mark_unknown_outcome(self, reservation_id):
        if reservation_id in self.reservations:
            self.reservations[reservation_id]["status"] = "UNKNOWN_OUTCOME"
        return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}


class TestIntegrationCoordinator(unittest.TestCase):
    """Tests for Phase 2.7B.2 Scheduler & Reservation Integration."""
    
    def _make_contract(self):
        return TaskContract(
            task_id="t1",
            parent_request_id="p1",
            required_capability="coding",
            task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
            acceptance_criteria=[
                AcceptanceCriterion(criterion_id="c1", description="d", verification_type=VerificationType.AUTO, mandatory=True)
            ]
        )
    
    def _make_fake_adapter(self):
        class FakeExecAdapter(ExecutionAdapter):
            def invoke(self, task, reservation_id):
                return InvocationResult(
                    outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
                    task_id=task.task_id
                )
            
            def confirm_start(self, invocation_id):
                return ConfirmationResult.CONFIRMED
        
        return FakeExecAdapter()
    
    def test_successful_flow(self):
        """Successful schedule -> route -> reservation -> lifecycle flow."""
        scheduler = FakeScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context = coordinator.execute_task(contract, "run-1")
        self.assertIsNotNone(context.reservation_id)
        self.assertEqual(context.selected_model, "test-model")
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.RESERVED)
    
    def test_scheduler_rejection_prevents_invocation(self):
        """Scheduler rejection prevents invocation."""
        scheduler = FakeScheduler(selected_model=None)
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            IntegrationError,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        with self.assertRaises(IntegrationError):
            coordinator.execute_task(contract, "run-1")
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.PENDING)
    
    def test_duplicate_reservation_prevented(self):
        """Duplicate coordinator requests do not create duplicate reservations."""
        scheduler = FakeScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context1 = coordinator.execute_task(contract, "run-1")
        
        # Test that _get_or_create_reservation prevents duplicates
        reservation_id = coordinator._get_or_create_reservation(
            "run-1:t1", "quota-1", "run-1", "test-model"
        )
        self.assertEqual(reservation_id, context1.reservation_id)
        self.assertEqual(len(scheduler.reservations), 1)
    
    def test_invocation_exception_safety_unchanged(self):
        """Invocation exception safety remains unchanged."""
        class RaisingAdapter(FakeExecutionAdapter):
            def invoke(self, task, reservation_id):
                raise RuntimeError("network failure")
        
        scheduler = FakeScheduler()
        adapter = RaisingAdapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context = coordinator.execute_task(contract, "run-1")
        coordinator.start_execution(contract)
        
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertEqual(scheduler.reservations[context.reservation_id]["status"], "UNKNOWN_OUTCOME")
    
    def test_ambiguous_outcome_never_releases(self):
        """Ambiguous outcomes never release reservations."""
        class AmbiguousAdapter(FakeExecutionAdapter):
            def confirm_start(self, invocation_id):
                return ConfirmationResult.AMBIGUOUS
        
        scheduler = FakeScheduler()
        adapter = AmbiguousAdapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        context = coordinator.execute_task(contract, "run-1")
        coordinator.start_execution(contract)
        
        self.assertEqual(coordinator.get_task_state("t1"), LifecycleState.UNKNOWN_OUTCOME)
        self.assertNotEqual(scheduler.reservations[context.reservation_id]["status"], "RELEASED")
    
    # === Phase 2.7B.2.1 Remediation Tests ===
    
    def test_preparation_failure_releases_reservation(self):
        """Preparation failure after successful reservation creation releases reservation."""
        class FailingLifecycle(ExecutionLifecycleCoordinator):
            def prepare_task(self, task):
                raise RuntimeError("preparation failed")
        
        scheduler = FakeScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
            SchedulerReservationAPI,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        failing_lifecycle = FailingLifecycle(adapter, SchedulerReservationAPI(sched_adapter))
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter, failing_lifecycle)
        contract = self._make_contract()
        
        with self.assertRaises(RuntimeError):
            coordinator.execute_task(contract, "run-1")
        
        # Reservation should be released
        self.assertEqual(len(scheduler.reservations), 1)
        res_id = next(iter(scheduler.reservations.keys()))
        self.assertEqual(scheduler.reservations[res_id]["status"], "RELEASED")
        
        # Should not be able to start execution
        from orchestrator.integration import IntegrationError
        with self.assertRaises(IntegrationError):
            coordinator.start_execution(contract)
    
    def test_route_mismatch_blocks_invocation(self):
        """Route/contract mismatch blocks invocation."""
        scheduler = FakeScheduler(execution_mode="ONE_SHOT")
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            IntegrationError,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = TaskContract(
            task_id="t1",
            parent_request_id="p1",
            required_capability="coding",
            task_class="coding",
            execution_mode_requirement=ExecutionMode.AGENTIC,
        )
        
        with self.assertRaises(IntegrationError):
            coordinator.execute_task(contract, "run-1")
    
    def test_capability_mismatch_blocks_invocation(self):
        """Non-VERIFIED capability evidence blocks invocation."""
        class UnverifiedScheduler(FakeScheduler):
            def schedule(self, contract, run_id, task_id):
                d = super().schedule(contract, run_id, task_id)
                d.capability_evidence = "PROVISIONAL"
                return d
        
        scheduler = UnverifiedScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            IntegrationError,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        with self.assertRaises(IntegrationError):
            coordinator.execute_task(contract, "run-1")
    
    def test_concurrent_same_run_task(self):
        """Concurrent requests for the same run_id:task_id create only one reservation."""
        scheduler = FakeScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        self._make_contract()
        
        import threading
        results = []
        errors = []
        
        def run():
            try:
                ctx = coordinator._get_or_create_reservation(
                    "run-1:t1", "quota-1", "run-1", "test-model"
                )
                results.append(ctx)
            except Exception as e:  # noqa: BLE001 - capture any thread exception
                errors.append(e)
        
        threads = [threading.Thread(target=run) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(results), 5)
        # All should get the same reservation
        self.assertEqual(len(set(results)), 1)
        self.assertEqual(len(scheduler.reservations), 1)
    
    def test_different_runs_same_task(self):
        """Same task_id under two different run_id values creates separate reservations."""
        scheduler = FakeScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        
        # Create reservations for different runs
        res1 = coordinator._get_or_create_reservation("run-1:t1", "quota-1", "run-1", "test-model")
        res2 = coordinator._get_or_create_reservation("run-2:t1", "quota-1", "run-2", "test-model")
        
        self.assertNotEqual(res1, res2)
        self.assertEqual(len(scheduler.reservations), 2)
    
    def test_reservation_failure_allows_retry(self):
        """Reservation creation failure allows retry."""
        class FailingThenWorkingScheduler(FakeScheduler):
            def __init__(self):
                super().__init__()
                self.call_count = 0

            def create_reservation(self, quota_identity, run_id, model_id, estimated_requests=1, ttl_seconds=300, idempotency_key=None):
                self.call_count += 1
                if self.call_count == 1:
                    raise RuntimeError("first call fails")
                return super().create_reservation(quota_identity, run_id, model_id, idempotency_key=idempotency_key)
        
        scheduler = FailingThenWorkingScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        
        # First call fails
        with self.assertRaises(RuntimeError):
            coordinator._get_or_create_reservation("run-1:t1", "quota-1", "run-1", "test-model")
        
        # Second call succeeds (retry allowed)
        res = coordinator._get_or_create_reservation("run-1:t1", "quota-1", "run-1", "test-model")
        self.assertIsNotNone(res)
        self.assertEqual(len(scheduler.reservations), 1)
    
    def test_reservation_failure_blocks_invocation(self):
        """Reservation failure blocks invocation."""
        class FailingReservationScheduler(FakeScheduler):
            def create_reservation(self, quota_identity, run_id, model_id, estimated_requests=1, ttl_seconds=300, idempotency_key=None):
                raise RuntimeError("reservation failed")
        
        scheduler = FailingReservationScheduler()
        adapter = self._make_fake_adapter()
        
        from orchestrator.integration import (
            ExecutionIntegrationCoordinator,
            SchedulerAdapter,
        )
        sched_adapter = SchedulerAdapter(scheduler)
        
        coordinator = ExecutionIntegrationCoordinator(adapter, sched_adapter)
        contract = self._make_contract()
        
        with self.assertRaises(RuntimeError):
            coordinator.execute_task(contract, "run-1")


if __name__ == "__main__":
    unittest.main()
