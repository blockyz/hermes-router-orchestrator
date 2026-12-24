"""Operational multi-provider execution slice.

The production entry point that wires the real Router/Scheduler, Reservation,
Grant authorization (protected dispatch boundary), and the CLIProxyAPI
Production Adapter into one coherent execution path:

    Task Contract
      -> Scheduler (route selection, authoritative)
      -> Resource Admission / Reservation
      -> Grant Authorization (protected dispatch boundary)
      -> Production Adapter (CLIProxyAPI)
      -> Attempt / Lifecycle updates
      -> Result acceptance
      -> Aggregation / Trace / Accounting
      -> User-facing result

This replaces the LOCAL/TEST ONLY ``LocalExecutionAdapter`` in
``wp2a_entry_point.py`` with the concrete :class:`CliProxyApiAdapter`. The
adapter is passed in, so the slice is fully testable against a deterministic
mock provider (no live provider is touched).
"""
from __future__ import annotations

import importlib.util as _importlib_util
import os
import sys
from typing import Any

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def _load_router_module(module_name: str, file_name: str):
    module_path = os.path.join(_REPO_ROOT, "router", file_name)
    spec = _importlib_util.spec_from_file_location(module_name, module_path)
    if spec is None:
        raise ImportError(f"Cannot create spec for {module_name} at {module_path}")
    module = _importlib_util.module_from_spec(spec)
    sys.modules[module_name] = module
    if spec.loader is None:
        raise ImportError(f"Cannot load {module_name} (no loader)")
    spec.loader.exec_module(module)
    return module


_scheduler_mod = _load_router_module("operational_router_scheduler", "scheduler.py")
Scheduler = _scheduler_mod.Scheduler
_grants_mod = _load_router_module("operational_router_grants", "grants.py")
consume_grant = _grants_mod.consume_grant
get_grant = _grants_mod.get_grant

from .contracts import (
    CriterionResult,
    ParentRequest,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from .integration import (
    ExecutionIntegrationCoordinator,
    IntegrationError,
    SchedulerAdapter,
    SchedulerReservationAPI,
)
from .lifecycle import (
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    LifecycleState,
)
from .results import ParentResult, aggregate_parent_result
from .states import ParentState, TaskState
from .trace import ExecutionTraceStore

# Reuse the protected dispatch boundary (Grant enforcement) from the WP2-A
# entry point so the grant control is not duplicated.
_wp2a = _importlib_util.spec_from_file_location(
    "operational_wp2a", os.path.join(_REPO_ROOT, "wp2a_entry_point.py"))
if _wp2a is None:
    raise ImportError("Cannot create spec for operational_wp2a")
_wp2a_mod = _importlib_util.module_from_spec(_wp2a)
sys.modules["operational_wp2a"] = _wp2a_mod
if _wp2a.loader is None:
    raise ImportError("Cannot load operational_wp2a (no loader)")
_wp2a.loader.exec_module(_wp2a_mod)
ProtectedDispatchBoundaryAdapter = _wp2a_mod.ProtectedDispatchBoundaryAdapter


class OperationalMultiProviderSlice:
    """Coherent operational execution path through the real components."""

    def __init__(self, db_path: str, run_id: str,
                 grant_id: str, task_class: str = "coding",
                 execution_adapter: ExecutionAdapter | None = None,
                 trace_store: ExecutionTraceStore | None = None):
        self.db_path = db_path
        self.run_id = run_id
        self.grant_id = grant_id
        self.task_class = task_class
        self.underlying_adapter = execution_adapter
        self.protected_adapter = ProtectedDispatchBoundaryAdapter(
            execution_adapter, db_path, grant_id, run_id, task_class
        )
        self.scheduler = Scheduler(db_path=db_path)
        sched_adapter = SchedulerAdapter(self.scheduler)
        res_api = SchedulerReservationAPI(sched_adapter)
        self.trace_store = trace_store or ExecutionTraceStore()
        self.lifecycle = ExecutionLifecycleCoordinator(
            self.protected_adapter, res_api,
            trace_store=self.trace_store, run_id=run_id
        )
        self.coordinator = ExecutionIntegrationCoordinator(
            self.protected_adapter, sched_adapter, self.lifecycle
        )
        self._result_cache: dict[str, Any] = {}
        self._cancelled = False
        self._cancel_reason: str | None = None

    # -- cancellation ------------------------------------------------------
    def cancel(self, reason: str = "user-cancelled") -> None:
        """Request cancellation. Stops further task processing and marks the
        parent request CANCELLED. Already-running adapters are not forcibly
        killed (no live provider is touched)."""
        self._cancelled = True
        self._cancel_reason = reason

    def is_cancelled(self) -> bool:
        return self._cancelled

    # -- single task -------------------------------------------------------
    def _evaluate_criteria(self, task_contract: TaskContract,
                            invocation_result: Any) -> list[CriterionResult]:
        """Evaluate acceptance criteria using deterministic evidence.

        Never manufactures a passing result from execution status alone.
        Each criterion is evaluated against the actual model output and the
        criterion's expected_result. When a criterion cannot genuinely be
        verified (no expected_result, or verification type is MANUAL/HYBRID),
        it is represented as PENDING (unverified), not PASSED.
        """
        results = []
        actual_content = getattr(invocation_result, "content", None) or ""
        actual_finish = getattr(invocation_result, "finish_reason", None)
        actual_tool_calls = getattr(invocation_result, "tool_calls", None)

        for criterion in task_contract.acceptance_criteria:
            if criterion.verification_type == VerificationType.AUTO:
                if criterion.expected_result is not None:
                    # Deterministic comparison against expected result.
                    if isinstance(criterion.expected_result, str):
                        passed = actual_content.strip() == criterion.expected_result.strip()
                    elif isinstance(criterion.expected_result, (dict, list)):
                        # For structured expectations, compare against the
                        # actual response data (content + tool_calls).
                        actual_data = {
                            "content": actual_content,
                            "finish_reason": actual_finish,
                            "tool_calls": actual_tool_calls,
                        }
                        passed = self._compare_structured(
                            criterion.expected_result, actual_data)
                    else:
                        passed = False
                    outcome = VerificationOutcome.PASSED if passed else VerificationOutcome.FAILED
                else:
                    # No expected_result: cannot be verified deterministically.
                    outcome = VerificationOutcome.PENDING
            elif criterion.verification_type == VerificationType.MANUAL:
                # Manual verification cannot be automated.
                outcome = VerificationOutcome.PENDING
            elif criterion.verification_type == VerificationType.HYBRID:
                # Hybrid: auto-verify the deterministic portion; mark PENDING
                # if the auto portion cannot be fully verified.
                if criterion.expected_result is not None:
                    if isinstance(criterion.expected_result, str):
                        passed = actual_content.strip() == criterion.expected_result.strip()
                    else:
                        actual_data = {
                            "content": actual_content,
                            "finish_reason": actual_finish,
                            "tool_calls": actual_tool_calls,
                        }
                        passed = self._compare_structured(
                            criterion.expected_result, actual_data)
                    outcome = VerificationOutcome.PASSED if passed else VerificationOutcome.FAILED
                else:
                    outcome = VerificationOutcome.PENDING
            else:
                outcome = VerificationOutcome.PENDING

            results.append(CriterionResult(
                criterion_id=criterion.criterion_id,
                verification_outcome=outcome,
                actual_result=actual_content[:500] if actual_content else None,
                verification_provenance="deterministic-evaluation",
            ))
        return results

    @staticmethod
    def _compare_structured(expected: Any, actual: dict) -> bool:
        """Compare a structured expected result against actual response data.

        Supports a subset of structured comparisons:
        - If expected has a 'content' key, compare against actual content.
        - If expected has a 'finish_reason' key, compare against actual finish_reason.
        - If expected has a 'tool_calls' key, compare tool-call names.
        """
        if not isinstance(expected, dict):
            return False
        for key, expected_val in expected.items():
            actual_val = actual.get(key)
            if key == "content" and isinstance(expected_val, str):
                if (actual_val or "").strip() != expected_val.strip():
                    return False
            elif key == "finish_reason" and isinstance(expected_val, str):
                if (actual_val or "") != expected_val:
                    return False
            elif key == "tool_calls":
                if not isinstance(expected_val, list):
                    return False
                actual_tcs = actual_val or []
                if len(expected_val) != len(actual_tcs):
                    return False
                for exp_tc, act_tc in zip(expected_val, actual_tcs):
                    if isinstance(exp_tc, str):
                        # Compare by name
                        act_name = (act_tc.get("function") or {}).get("name", "")
                        if exp_tc != act_name:
                            return False
                    elif isinstance(exp_tc, dict) and "name" in exp_tc:
                        act_name = (act_tc.get("function") or {}).get("name", "")
                        if exp_tc["name"] != act_name:
                            return False
        return True

    def execute_task(self, task_contract: TaskContract) -> dict[str, Any]:
        """Run one task through the full operational path.

        The response preserves the actual model content and distinguishes
        between successful execution and successful acceptance.
        """
        task_id = task_contract.task_id
        run_id = self.run_id
        idempotency_key = f"{run_id}:{task_id}"

        # Delivery-failure idempotency: return cached success without re-running.
        if idempotency_key in self._result_cache:
            return self._result_cache[idempotency_key]

        try:
            context = self.coordinator.execute_task(task_contract, run_id)
        except IntegrationError as e:
            return {
                "status": "failed",
                "error_message": str(e),
                "failure_category": "no-qualified-candidate",
                "task_id": task_id,
                "actual_execution": False,
            }

        # Configure the protected dispatch boundary with the selected route.
        self.protected_adapter.set_route_identity(
            context.selected_model, context.selected_provider,
            context.quota_identity, context.execution_mode
        )

        self.coordinator.start_execution(task_contract)
        state = self.lifecycle.get_task_state(task_id)

        invocation_result = None
        if state == LifecycleState.EXECUTION_STARTED:
            invocation_result = self.protected_adapter.last_result
            if invocation_result is not None:
                self.coordinator.complete_execution(task_contract, invocation_result)
            state = self.lifecycle.get_task_state(task_id)

        acceptance = None
        if state == LifecycleState.EXECUTION_SUCCEEDED:
            # Genuine acceptance: evaluate criteria against actual evidence.
            criterion_results = self._evaluate_criteria(task_contract, invocation_result)
            acceptance = self.coordinator.evaluate_acceptance(task_contract, criterion_results)

        state = self.lifecycle.get_task_state(task_id)

        # Build the response. The actual model content is preserved from the
        # invocation result and included in every response that has it.
        content = getattr(invocation_result, "content", None) if invocation_result else None
        finish_reason = getattr(invocation_result, "finish_reason", None) if invocation_result else None
        tool_calls = getattr(invocation_result, "tool_calls", None) if invocation_result else None
        token_usage = getattr(invocation_result, "token_usage", None) if invocation_result else None

        if state == LifecycleState.FINALIZED and acceptance is not None and acceptance.success:
            task_result = self.lifecycle.get_task_result(task_id)
            if (task_result is not None
                    and task_result.state == TaskState.SUCCEEDED
                    and task_result.acceptance_evaluation is not None
                    and task_result.acceptance_evaluation.success):
                response = {
                    "status": "success",
                    "task_id": task_id,
                    "run_id": run_id,
                    "task_state": task_result.state.value,
                    "selected_model": context.selected_model,
                    "provider": context.selected_provider,
                    "quota_identity": context.quota_identity,
                    "execution_mode": context.execution_mode,
                    "reservation_id": context.reservation_id,
                    "content": content,
                    "finish_reason": finish_reason,
                    "tool_calls": tool_calls,
                    "invocation_result": {
                        "outcome": self.protected_adapter.last_result.outcome.value
                        if self.protected_adapter.last_result else None,
                        "resolved_model": self.protected_adapter.last_result.resolved_model
                        if self.protected_adapter.last_result else None,
                        "provider": self.protected_adapter.last_result.provider
                        if self.protected_adapter.last_result else None,
                        "token_usage": token_usage,
                        "content": content,
                        "finish_reason": finish_reason,
                        "tool_calls": tool_calls,
                    },
                    "acceptance": {
                        "success": acceptance.success,
                        "errors": list(acceptance.errors),
                    },
                    "actual_execution": True,
                    "provenance": "operational-slice",
                }
                self._result_cache[idempotency_key] = response
                return response

        # Failure paths.
        if state == LifecycleState.EXECUTION_FAILED:
            return {
                "status": "blocked",
                "task_id": task_id,
                "error_message": "Execution failed",
                "failure_category": "execution-failed",
                "actual_execution": False,
            }
        if state == LifecycleState.UNKNOWN_OUTCOME:
            return {
                "status": "failed",
                "task_id": task_id,
                "error_message": "Unknown execution outcome",
                "failure_category": "unknown-outcome",
                "unknown_execution": True,
                "actual_execution": False,
            }
        if state == LifecycleState.ACCEPTANCE_REJECTED:
            return {
                "status": "failed",
                "task_id": task_id,
                "error_message": "Acceptance rejected",
                "failure_category": "contract-incompatible",
                "actual_execution": False,
            }
        return {
            "status": "failed",
            "task_id": task_id,
            "error_message": f"Unexpected lifecycle state: {state.value}",
            "failure_category": "unexpected",
            "actual_execution": False,
        }

    # -- parent request (root/child delegation) ----------------------------
    def execute_parent_request(self, parent_request: ParentRequest) -> dict[str, Any]:
        """Execute a parent request's tasks and aggregate the result.

        Each task is executed through the full operational path. The parent
        state is determined by the ALL_REQUIRED policy via
        :func:`aggregate_parent_result`.
        """
        task_results = []
        for task in parent_request.tasks:
            if self._cancelled:
                from .results import TaskResult
                task_results.append(TaskResult(
                    task_id=task.task_id, state=TaskState.CANCELLED,
                    result_summary=self._cancel_reason or "cancelled"))
                continue
            self.execute_task(task)
            # Use the authoritative TaskResult owned by the Lifecycle (it has
            # the valid acceptance evaluation when SUCCEEDED).
            tr = self.lifecycle.get_task_result(task.task_id)
            if tr is not None:
                task_results.append(tr)
            else:
                from .results import TaskResult
                task_results.append(TaskResult(
                    task_id=task.task_id, state=TaskState.FAILED,
                    result_summary="no task result"))

        if self._cancelled:
            parent_state = ParentState.CANCELLED
        else:
            parent_state = aggregate_parent_result(parent_request, task_results)
        parent_result = ParentResult(
            parent_request_id=parent_request.parent_request_id,
            state=parent_state,
            objective=parent_request.objective,
            task_results=task_results,
        )
        return {
            "status": parent_state.value,
            "parent_request_id": parent_request.parent_request_id,
            "objective": parent_request.objective,
            "task_count": len(parent_request.tasks),
            "task_results": parent_result.to_dict(),
            "actual_execution": any(
                tr.state == TaskState.SUCCEEDED for tr in task_results
            ),
            "provenance": "operational-slice",
        }
