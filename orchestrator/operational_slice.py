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

        # Missing evidence must never produce PASS. If there is no
        # invocation result at all, every criterion is PENDING.
        if invocation_result is None:
            for criterion in task_contract.acceptance_criteria:
                results.append(CriterionResult(
                    criterion_id=criterion.criterion_id,
                    verification_outcome=VerificationOutcome.PENDING,
                    actual_result=None,
                    verification_provenance="no-evidence",
                ))
            return results

        actual_content = getattr(invocation_result, "content", None)
        actual_finish = getattr(invocation_result, "finish_reason", None)
        actual_tool_calls = getattr(invocation_result, "tool_calls", None)

        for criterion in task_contract.acceptance_criteria:
            if criterion.verification_type == VerificationType.AUTO:
                if criterion.expected_result is not None:
                    if isinstance(criterion.expected_result, str):
                        # Missing actual content is not a pass.
                        if actual_content is None:
                            passed = False
                        else:
                            passed = (actual_content.strip()
                                      == criterion.expected_result.strip())
                    elif isinstance(criterion.expected_result, dict):
                        actual_data = {
                            "content": actual_content,
                            "finish_reason": actual_finish,
                            "tool_calls": actual_tool_calls,
                        }
                        passed = self._compare_structured(
                            criterion.expected_result, actual_data)
                    elif isinstance(criterion.expected_result, list):
                        # Lists are not supported for structured comparison.
                        passed = False
                    else:
                        # Unsupported expected_result type.
                        passed = False
                    outcome = (VerificationOutcome.PASSED if passed
                               else VerificationOutcome.FAILED)
                else:
                    outcome = VerificationOutcome.PENDING
            elif criterion.verification_type == VerificationType.MANUAL:
                # Manual verification cannot be automated.
                outcome = VerificationOutcome.PENDING
            elif criterion.verification_type == VerificationType.HYBRID:
                # HYBRID criteria have a non-automated verification component.
                # That component cannot be verified deterministically, so the
                # criterion must never become PASSED. The auto portion is
                # still evaluated to detect failures; if it passes, the
                # criterion remains PENDING (non-automated portion unverified).
                if criterion.expected_result is not None:
                    if isinstance(criterion.expected_result, str):
                        if actual_content is None:
                            auto_passed = False
                        else:
                            auto_passed = (actual_content.strip()
                                           == criterion.expected_result.strip())
                    elif isinstance(criterion.expected_result, dict):
                        actual_data = {
                            "content": actual_content,
                            "finish_reason": actual_finish,
                            "tool_calls": actual_tool_calls,
                        }
                        auto_passed = self._compare_structured(
                            criterion.expected_result, actual_data)
                    else:
                        auto_passed = False
                    # If the auto portion fails, the criterion fails.
                    # If it passes, the criterion is still PENDING because
                    # the non-automated component is unverified.
                    outcome = (VerificationOutcome.FAILED if not auto_passed
                               else VerificationOutcome.PENDING)
                else:
                    outcome = VerificationOutcome.PENDING
            else:
                # Unknown verification type: PENDING.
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
        - If expected has a 'tool_calls' key, compare tool-call names and arguments.

        Unknown or unsupported keys are rejected (return False) to prevent
        silent passes.
        """
        if not isinstance(expected, dict):
            return False
        supported_keys = {"content", "finish_reason", "tool_calls"}
        for key, expected_val in expected.items():
            if key not in supported_keys:
                # Unknown or unsupported key: reject, do not silently pass.
                return False
            actual_val = actual.get(key)
            if key == "content":
                if not isinstance(expected_val, str):
                    return False
                # Missing actual content is not a pass.
                if actual_val is None:
                    return False
                if actual_val.strip() != expected_val.strip():
                    return False
            elif key == "finish_reason":
                if not isinstance(expected_val, str):
                    return False
                if (actual_val or "") != expected_val:
                    return False
            elif key == "tool_calls":
                if not isinstance(expected_val, list):
                    return False
                actual_tcs = actual_val or []
                if len(expected_val) != len(actual_tcs):
                    return False
                for exp_tc, act_tc in zip(expected_val, actual_tcs):
                    if not OperationalMultiProviderSlice._compare_tool_call(
                            exp_tc, act_tc):
                        return False
        return True

    @staticmethod
    def _compare_tool_call(expected_tc: Any, actual_tc: dict) -> bool:
        """Compare a single expected tool call against an actual tool call.

        Compares both the function name and the required arguments.
        A response containing tool_calls alone is not proof of successful
        tool execution; this only verifies the requested call was emitted
        with the required arguments.
        """
        if isinstance(expected_tc, str):
            # Compare by name only (no arguments specified).
            act_name = (actual_tc.get("function") or {}).get("name", "")
            return expected_tc == act_name
        if isinstance(expected_tc, dict):
            if "name" not in expected_tc:
                return False
            act_name = (actual_tc.get("function") or {}).get("name", "")
            if expected_tc["name"] != act_name:
                return False
            # Compare arguments if specified.
            if "arguments" in expected_tc:
                expected_args = expected_tc["arguments"]
                actual_args = (actual_tc.get("function") or {}).get("arguments")
                if isinstance(expected_args, dict):
                    # Compare each expected argument value.
                    if not isinstance(actual_args, dict):
                        return False
                    for k, v in expected_args.items():
                        if k not in actual_args:
                            return False
                        if actual_args[k] != v:
                            return False
                elif isinstance(expected_args, list):
                    # List of argument names that must be present.
                    if not isinstance(actual_args, dict):
                        return False
                    for k in expected_args:
                        if k not in actual_args:
                            return False
                else:
                    # Unknown argument format: reject.
                    return False
        else:
            # Unknown tool-call expectation format: reject.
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
                    "execution_outcome": "succeeded",
                    "acceptance_outcome": "passed",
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
                "execution_outcome": "failed",
                "acceptance_outcome": "not-evaluated",
            }
        if state == LifecycleState.UNKNOWN_OUTCOME:
            # The Provider side effect may or may not have completed. To
            # avoid repeating a possibly-completed dispatch, the outcome is
            # cached; a repeated delivery returns this without re-dispatching.
            response = {
                "status": "failed",
                "task_id": task_id,
                "error_message": "Unknown execution outcome",
                "failure_category": "unknown-outcome",
                "unknown_execution": True,
                "actual_execution": False,
                "execution_outcome": "unknown",
                "acceptance_outcome": "not-evaluated",
            }
            self._result_cache[idempotency_key] = response
            return response
        if state == LifecycleState.ACCEPTANCE_REJECTED:
            # Execution succeeded but acceptance failed. The actual model
            # output is preserved and the execution is reported as having
            # occurred; acceptance failure is not execution failure.
            response = {
                "status": "failed",
                "task_id": task_id,
                "error_message": "Acceptance rejected",
                "failure_category": "contract-incompatible",
                "actual_execution": True,
                "execution_outcome": "succeeded",
                "acceptance_outcome": "rejected",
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
                    "success": acceptance.success if acceptance else False,
                    "errors": list(acceptance.errors)
                    if acceptance else ["acceptance not evaluated"],
                },
                "provenance": "operational-slice",
            }
            # The Provider side effect completed; cache so a repeated
            # delivery/reporting does not repeat it.
            self._result_cache[idempotency_key] = response
            return response
        return {
            "status": "failed",
            "task_id": task_id,
            "error_message": f"Unexpected lifecycle state: {state.value}",
            "failure_category": "unexpected",
            "actual_execution": False,
            "execution_outcome": "unknown",
            "acceptance_outcome": "not-evaluated",
        }

    # -- parent request (root/child delegation) ----------------------------
    def execute_parent_request(self, parent_request: ParentRequest) -> dict[str, Any]:
        """Execute a parent request's tasks and aggregate the result.

        Each task is executed through the full operational path. The parent
        state is determined by the ALL_REQUIRED policy via
        :func:`aggregate_parent_result`.

        Each task's actual output (content, finish reason, tool calls) is
        captured from the return value of :meth:`execute_task` and included in
        the parent response, associated with its task ID.
        """
        task_results = []
        task_outputs: dict[str, Any] = {}
        any_executed = False
        for task in parent_request.tasks:
            if self._cancelled:
                from .results import TaskResult
                task_results.append(TaskResult(
                    task_id=task.task_id, state=TaskState.CANCELLED,
                    result_summary=self._cancel_reason or "cancelled"))
                continue
            task_response = self.execute_task(task)
            # Preserve the actual task output, associated with its task ID.
            task_outputs[task.task_id] = {
                "status": task_response.get("status"),
                "content": task_response.get("content"),
                "finish_reason": task_response.get("finish_reason"),
                "tool_calls": task_response.get("tool_calls"),
                "actual_execution": task_response.get("actual_execution"),
                "execution_outcome": task_response.get("execution_outcome"),
                "acceptance_outcome": task_response.get("acceptance_outcome"),
            }
            if task_response.get("actual_execution"):
                any_executed = True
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
            "task_outputs": task_outputs,
            "actual_execution": any_executed,
            "provenance": "operational-slice",
        }
