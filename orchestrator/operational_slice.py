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
import json
import math
import os
import sqlite3
import sys
import time
from dataclasses import asdict
from pathlib import Path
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

from router.recovery import next_scheduler
from router.scheduler import IdempotencyConflictError

from .agentic import Conversation, Tool
from .artifacts import materialize, relative
from .contracts import (
    CriterionResult,
    ParentRequest,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from .dag import normalize_artifact_path, topological_order, validate_dag
from .integration import (
    ExecutionIntegrationCoordinator,
    IntegrationError,
    SchedulerAdapter,
    SchedulerReservationAPI,
)
from .lifecycle import (
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    LifecycleError,
    LifecycleState,
)
from .results import ParentResult, TaskResult, aggregate_parent_result
from .states import ParentState, TaskState, TerminationReason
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
                 trace_store: ExecutionTraceStore | None = None,
                 route_grants: dict[str, str] | None = None):
        self.route_grants = dict(route_grants or {})
        self.db_path = db_path
        self.run_id = run_id
        self.grant_id = grant_id
        self.task_class = task_class
        self.underlying_adapter = execution_adapter
        self.protected_adapter = ProtectedDispatchBoundaryAdapter(
            execution_adapter, db_path, grant_id, run_id, task_class, route_grants
        )
        self.protected_adapter.cancelled = self.is_cancelled
        self.retry_schedule: dict[str, list[float]] = {}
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
        self._final_results: dict[str, TaskResult] = {}
        self.tools: dict[str, Tool] = {}
        self.workspace_verifier: Any = None
        self.artifact_root: Path | None = None
        self.inputs: list[dict] = []
        self.task_observer: Any = None
        self.checkpoints: Any = None
        self.deadline: float | None = None
        self.token_limit: int | None = None
        self.known_tokens = 0
        self.unknown_usage = False
        self._cancelled = False
        self._cancel_reason: str | None = None
        self._termination_reason: TerminationReason | None = None

    # -- cancellation ------------------------------------------------------
    def cancel(self, reason: str = "user-cancelled") -> None:
        """Request cancellation. Stops further task processing and marks the
        parent request CANCELLED. Already-running adapters are not forcibly
        killed (no live provider is touched).

        The first cancellation wins and sets ``termination_reason`` so a
        deadline exhaustion (TIMEOUT) is never silently represented as a user
        cancellation (USER_CANCELLED). Token-limit / unknown-usage
        cancellations are classified as EXECUTION_FAILURE so they do not turn
        a successful Parent into CANCELLED."""
        if self._cancelled:
            return
        self._cancelled = True
        self._cancel_reason = reason
        if "deadline" in reason:
            self._termination_reason = TerminationReason.TIMEOUT
        elif "token limit" in reason or "usage unknown" in reason:
            self._termination_reason = TerminationReason.EXECUTION_FAILURE
        else:
            self._termination_reason = TerminationReason.USER_CANCELLED

    def is_cancelled(self) -> bool:
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.cancel("deadline exceeded")
        if self.token_limit is not None and (self.unknown_usage or self.known_tokens >= self.token_limit):
            self.cancel("token limit reached or usage unknown")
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
            if (criterion.verification_type == VerificationType.AUTO
                    and criterion.criterion_id == "workspace-cases"
                    and self.workspace_verifier is not None):
                passed = False
                try:
                    if not self.is_cancelled():
                        passed = self.workspace_verifier(task_contract, actual_content) is True
                except Exception:  # noqa: BLE001 - Never replay uncertain filesystem effects.
                    passed = False
                results.append(CriterionResult(
                    criterion_id=criterion.criterion_id,
                    verification_outcome=VerificationOutcome.PASSED if passed else VerificationOutcome.FAILED,
                    verification_provenance="host-workspace-tests"))
                continue
            if criterion.verification_type == VerificationType.AUTO:
                if criterion.expected_result is not None:
                    if criterion.criterion_id == "output-shape":
                        passed = isinstance(actual_content, str) and bool(actual_content.strip())
                        if passed and isinstance(actual_content, str) and criterion.expected_result == "json-object":
                            import json

                            from router.liveness import _unique

                            try:
                                value = json.loads(actual_content, object_pairs_hook=_unique)
                                json.dumps(value, allow_nan=False)
                                passed = isinstance(value, dict) and bool(value)
                            except (ValueError, RecursionError):
                                passed = False
                        elif criterion.expected_result != "text":
                            passed = False
                    elif isinstance(criterion.expected_result, str):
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
                    elif criterion.criterion_id == "csv-row" and isinstance(criterion.expected_result, list):
                        import csv
                        import io

                        try:
                            passed = isinstance(actual_content, str) and list(csv.reader(
                                io.StringIO(actual_content, newline=""), strict=True)) == [criterion.expected_result]
                        except csv.Error:
                            passed = False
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
        silent passes. An empty expected dict ({}) is rejected because there
        are no keys to compare; it must never produce PASS.

        Missing actual evidence is never normalized into a successful match:
        - finish_reason: None actual value does not match any expected value.
        - tool_calls: None actual value does not match an empty expected list;
          only an actual empty list matches an expected empty list.
        """
        if not isinstance(expected, dict):
            return False
        if not expected:
            # Empty expected object: no keys to compare, must not produce PASS.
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
                # Missing actual finish_reason is not a pass, even if the
                # expected value is an empty string.
                if actual_val is None:
                    return False
                if actual_val != expected_val:
                    return False
            elif key == "tool_calls":
                if not isinstance(expected_val, list):
                    return False
                # Missing actual tool-call evidence (None) is not a pass,
                # even if the expected list is empty. Only an actual empty
                # list matches an expected empty list.
                if actual_val is None:
                    return False
                if not isinstance(actual_val, list):
                    return False
                if len(expected_val) != len(actual_val):
                    return False
                for exp_tc, act_tc in zip(expected_val, actual_val):
                    if not OperationalMultiProviderSlice._compare_tool_call(
                            exp_tc, act_tc):
                        return False
        return True

    @staticmethod
    def _compare_tool_call(expected_tc: Any, actual_tc: dict) -> bool:
        """Compare a single expected tool call against an actual tool call.

        A response containing tool_calls alone is not proof of successful
        tool execution; this only verifies the requested call was emitted
        with the required arguments.

        Explicit policy:
        - Name-only matching is permitted ONLY for a plain non-empty string
          expectation. The actual tool-call structure and tool name are
          validated; argument comparison is intentionally not performed.
        - A dictionary expectation requires an explicit, valid "name" AND an
          explicit "arguments" key. Any other key is rejected. There is no
          implicit name-only dictionary syntax.
        - Expected arguments must be either a dictionary (subset match:
          every expected argument present in the parsed actual arguments
          with a type-identical value; extra actual keys allowed) or a list
          of non-empty argument-name strings (every listed name must be
          present in the parsed actual arguments). Any other type is
          rejected.
        - Argument values are compared with a recursive, type-aware JSON
          comparator (``_json_values_equal``): booleans match only
          booleans (``true`` never matches ``1``, ``false`` never matches
          ``0``), numbers match only finite numbers (``1`` and ``1.0`` are
          equal but never booleans), strings by exact value, null matches
          only null, objects use the expected-subset policy recursively,
          and arrays require equal length and matching order.
        - Actual arguments must be present and parse into a valid JSON
          object; malformed or absent actual arguments never match, even
          when the expected arguments are empty. They are never converted
          to {}.
        - The entire actual argument payload must be valid JSON-compatible
          data before comparison, including surplus keys not present in the
          expected subset: object keys must be strings, floats must be
          finite (NaN/Infinity/-Infinity rejected at parse time for JSON
          strings and recursively for normalized dicts), and tuples/sets/
          bytes/custom objects are rejected. A surplus key cannot bypass
          this validation.
        - The actual tool call must be a dict whose "function" is a dict
          with a non-empty string "name". Malformed structures (function
          missing, a string, a list, or null; name missing, empty, or
          whitespace-only) return False and never raise.
        - Names are compared exactly; no normalization of distinct names.
        """
        if isinstance(expected_tc, str):
            # Name-only matching: plain non-empty string expectation.
            if not expected_tc.strip():
                # Empty or whitespace-only expected name: reject.
                return False
            return OperationalMultiProviderSlice._actual_tool_name(
                actual_tc) == expected_tc
        if not isinstance(expected_tc, dict):
            # Unknown tool-call expectation format: reject.
            return False
        # Dictionary expectation: explicit name and arguments required;
        # no unsupported keys.
        if set(expected_tc.keys()) != {"name", "arguments"}:
            return False
        expected_name = expected_tc["name"]
        if not isinstance(expected_name, str) or not expected_name.strip():
            # Invalid or empty expected name: reject.
            return False
        act_name = OperationalMultiProviderSlice._actual_tool_name(actual_tc)
        if act_name != expected_name:
            return False
        expected_args = expected_tc["arguments"]
        # _actual_tool_name already validated that actual_tc["function"]
        # exists and is a dict with a valid name.
        actual_args = OperationalMultiProviderSlice._parse_tool_args(
            actual_tc["function"].get("arguments"))
        if actual_args is None:
            # Missing or malformed actual arguments: not a pass, even when
            # the expected arguments are empty.
            return False
        # The entire actual argument payload must be valid JSON-compatible
        # data before subset comparison, including surplus keys not present
        # in the expected subset. A surplus key cannot bypass JSON
        # validation.
        if not OperationalMultiProviderSlice._is_json_compatible(actual_args):
            return False
        if isinstance(expected_args, dict):
            for k, v in expected_args.items():
                if k not in actual_args:
                    return False
                if not OperationalMultiProviderSlice._json_values_equal(
                        v, actual_args[k]):
                    return False
        elif isinstance(expected_args, list):
            # List of argument names that must be present; every entry must
            # be a non-empty argument-name string.
            for k in expected_args:
                if not isinstance(k, str) or not k.strip():
                    return False
                if k not in actual_args:
                    return False
        else:
            # Unsupported argument type (None, string, number, boolean...):
            # reject.
            return False
        return True

    @staticmethod
    def _actual_tool_name(actual_tc: Any) -> str | None:
        """Return the actual tool-call function name if structurally valid.

        A valid actual tool call is a dict whose "function" field exists,
        is a dict, and has a "name" that is a non-empty, non-whitespace
        string. Any malformed structure returns None (never raises).
        """
        if not isinstance(actual_tc, dict):
            return None
        function = actual_tc.get("function")
        if not isinstance(function, dict):
            return None
        name = function.get("name")
        if not isinstance(name, str) or not name.strip():
            return None
        return name

    @staticmethod
    def _parse_tool_args(actual_args_raw: Any) -> dict | None:
        """Parse tool-call arguments defensively.

        Returns a dict if the arguments are a valid JSON string or an
        already-normalized dict. Returns None if the arguments are missing
        or malformed JSON. Malformed or absent arguments are never silently
        treated as an empty object.

        JSON strings are parsed with a ``parse_constant`` that rejects the
        non-standard numeric constants ``NaN``, ``Infinity``, and
        ``-Infinity``; they are not valid JSON and must never yield a
        parsed value.
        """
        if isinstance(actual_args_raw, dict):
            return actual_args_raw
        if isinstance(actual_args_raw, str):
            try:
                parsed = json.loads(
                    actual_args_raw,
                    parse_constant=OperationalMultiProviderSlice._reject_constant)
            except (json.JSONDecodeError, ValueError):
                return None
            if isinstance(parsed, dict):
                return parsed
            return None
        # None or unknown type: missing arguments.
        return None

    @staticmethod
    def _reject_constant(constant: str) -> Any:
        """``json.loads`` parse_constant: reject non-standard constants.

        Python's json module accepts ``NaN``, ``Infinity``, and
        ``-Infinity`` by default. They are not valid JSON; raise so
        ``json.loads`` propagates the error and the arguments fail.
        """
        raise ValueError(
            f"Non-standard JSON constant not allowed: {constant!r}")

    @staticmethod
    def _is_json_compatible(value: Any) -> bool:
        """Recursively validate that a value is valid JSON-compatible data.

        JSON objects require string keys; floating-point values must be
        finite (NaN, Infinity, and -Infinity are rejected); booleans,
        integers, strings, and null are accepted; arrays require
        JSON-compatible elements. Tuples, sets, bytes, and custom objects
        are rejected.

        This check must cover the ENTIRE actual argument payload, including
        keys that are not present in the expected subset; a surplus key
        cannot bypass JSON validation merely because subset comparison does
        not inspect it.
        """
        if value is None or isinstance(value, (bool, str)):
            return True
        if isinstance(value, int):
            # Python ints are always finite; bool is excluded above.
            return True
        if isinstance(value, float):
            return math.isfinite(value)
        if isinstance(value, dict):
            return all(
                isinstance(key, str)
                and OperationalMultiProviderSlice._is_json_compatible(val)
                for key, val in value.items())
        if isinstance(value, list):
            return all(
                OperationalMultiProviderSlice._is_json_compatible(item)
                for item in value)
        # tuple, set, bytes, custom object, etc.: not JSON-compatible.
        return False

    @staticmethod
    def _json_values_equal(expected: Any, actual: Any) -> bool:
        """Recursively compare two JSON values with strict type-awareness.

        Python's ``==`` is unsafe for JSON validation because ``bool`` is a
        subclass of ``int``: ``True == 1`` and ``False == 0``. This
        comparator enforces that JSON booleans, numbers, strings, and nulls
        never match across types:

        - A boolean matches only a boolean of the same value. ``true``
          never matches ``1`` and ``false`` never matches ``0``.
        - A JSON number matches only a JSON number (never a boolean) and
          compares numerically (``1`` and ``1.0`` are equivalent JSON
          numbers). Non-finite values (NaN, Infinity) never match.
        - A string matches only a string of the exact same value.
        - JSON null matches only JSON null.
        - An object matches only an object; every expected key must be
          present (expected-subset policy, extra actual keys allowed) and
          each expected value must match recursively.
        - An array matches only an array of equal length and matching
          order, compared element-by-element recursively.
        - Any other or unsupported value never produces a match.

        Used only for tool-call argument values, both at the top level and
        nested inside objects and arrays.
        """
        # Boolean must be tested before int/float: bool is a subclass of
        # int, so the boolean check must run first or ``True`` would
        # compare numerically against ``1``.
        if isinstance(expected, bool) or isinstance(actual, bool):
            return (isinstance(expected, bool)
                    and isinstance(actual, bool)
                    and expected == actual)
        if (isinstance(expected, (int, float))
                or isinstance(actual, (int, float))):
            if not (isinstance(expected, (int, float))
                    and isinstance(actual, (int, float))):
                return False
            # Check float finiteness only for floats: Python ints are always
            # finite, and converting an arbitrary-size int to float can
            # raise OverflowError.
            if isinstance(expected, float) and not math.isfinite(expected):
                return False
            if isinstance(actual, float) and not math.isfinite(actual):
                return False
            return expected == actual
        if isinstance(expected, str) or isinstance(actual, str):
            return (isinstance(expected, str)
                    and isinstance(actual, str)
                    and expected == actual)
        if expected is None or actual is None:
            return expected is None and actual is None
        if isinstance(expected, dict) or isinstance(actual, dict):
            if not (isinstance(expected, dict) and isinstance(actual, dict)):
                return False
            for key, value in expected.items():
                if key not in actual:
                    return False
                if not OperationalMultiProviderSlice._json_values_equal(
                        value, actual[key]):
                    return False
            return True
        if isinstance(expected, list) or isinstance(actual, list):
            if not (isinstance(expected, list) and isinstance(actual, list)):
                return False
            if len(expected) != len(actual):
                return False
            for exp_item, act_item in zip(expected, actual):
                if not OperationalMultiProviderSlice._json_values_equal(
                        exp_item, act_item):
                    return False
            return True
        # Unsupported or non-JSON value: never match.
        return False

    def execute_task(self, task_contract: TaskContract) -> dict[str, Any]:
        """Run one task through the full operational path.

        The response preserves the actual model content and distinguishes
        between successful execution and successful acceptance.

        Metadata provenance per response path:
        - Route metadata (selected_model, provider, quota_identity,
          execution_mode, reservation_id) is present on every response after
          a route was selected by the Scheduler (success, acceptance
          rejection, execution failure, unknown outcome, unexpected state).
          It is absent only when the Scheduler produced no route
          (IntegrationError: no qualified candidate).
        - Invocation metadata (invocation_result.outcome, resolved_model,
          token_usage, content, finish_reason, tool_calls) is present only
          when an invocation result exists. ``resolved_model`` is the model
          ID dispatched to the adapter (the selected route), not evidence of
          which model the Provider internally served.
        - Absent metadata is None; it is never fabricated from reservation
          state.
        """
        task_id = task_contract.task_id
        run_id = self.run_id
        idempotency_key = f"{run_id}:{task_id}"

        # Delivery-failure idempotency: return cached success without re-running.
        if idempotency_key in self._result_cache:
            return self._result_cache[idempotency_key]
        if self.checkpoints:
            saved = self.checkpoints.load(task_contract)
            if saved:
                response, result = saved
                self._final_results[task_id] = result
                self._result_cache[idempotency_key] = response
                for attempt in response["attempts"]:
                    usage = attempt.get("token_usage") or {}
                    if usage.get("accounting") == "ACTUAL" and type(usage.get("total_tokens")) is int:
                        self.known_tokens += usage["total_tokens"]
                    else:
                        self.unknown_usage = True
                return response

        if not any(c.mandatory for c in task_contract.acceptance_criteria):
            return {"status": "failed", "attempts": [], "actual_execution": False,
                    "error_message": "Mandatory acceptance evidence required"}
        try:
            conversation = Conversation(task_contract, self.tools, self.inputs)
            if self.underlying_adapter is not None and hasattr(self.underlying_adapter, "conversation"):
                self.underlying_adapter.conversation = conversation
            elif self.inputs or task_contract.tools:
                raise ValueError("Adapter cannot carry context")
        except (ValueError, KeyError, TypeError):
            return {"status": "failed", "attempts": [], "actual_execution": False,
                    "error_message": "Unsupported tool, budget or context"}
        coordinator = self.coordinator
        prior = None
        previous = None
        attempts: list[dict[str, Any]] = []
        progress = self.checkpoints.load_progress(task_contract) if self.checkpoints else None
        retry_delay = None
        if progress:
            attempts = progress["attempts"]
            prior = progress["response"]
            # Re-run existing Router policy, not a persisted model decision.
            scheduler, retry_delay = next_scheduler(
                self.db_path, task_contract.fallback_policy, attempts, self.retry_schedule)
            if scheduler is None or any("tools" in a for a in attempts):
                raise ValueError("Unsafe continuation checkpoint")
            scheduler.main_model = self.scheduler.main_model
            scheduler.inventory_order = self.scheduler.inventory_order
            scheduler.rejected_pools = self.scheduler.rejected_pools | {
                a["quota_identity"] for a in attempts
                if retry_delay is None or a["quota_identity"] != attempts[-1]["quota_identity"]
                if a["execution_outcome"] == "failed" or a["acceptance_outcome"] == "rejected"}
            previous = prior["reservation_id"]
            adapter = SchedulerAdapter(scheduler)
            lifecycle = ExecutionLifecycleCoordinator(
                self.protected_adapter, SchedulerReservationAPI(adapter), self.trace_store, run_id)
            coordinator = ExecutionIntegrationCoordinator(self.protected_adapter, adapter, lifecycle)
            for attempt in attempts:
                usage = attempt.get("token_usage") or {}
                if usage.get("accounting") == "ACTUAL" and type(usage.get("total_tokens")) is int:
                    self.known_tokens += usage["total_tokens"]
                else:
                    self.unknown_usage = True
        initial_history = conversation.history.copy()
        while True:
            if self.token_limit is not None:
                conversation.remaining = self.token_limit - self.known_tokens
            is_retry = retry_delay is not None
            if retry_delay is not None:
                if self.is_cancelled() or (self.deadline is not None and
                                           time.monotonic() + retry_delay >= self.deadline):
                    response = prior
                    break
                time.sleep(retry_delay)
                retry_delay = None
                if self.is_cancelled():
                    response = prior
                    break
            before = self.protected_adapter.grant_consumptions
            active_scheduler = coordinator.scheduler_adapter.scheduler
            started = time.monotonic()
            delay = 0.05
            while True:
                response = self._execute_attempt(task_contract, coordinator, previous, conversation)
                if (response.get("reservation_id") or not active_scheduler.waitable
                        or self.deadline is None or self.is_cancelled()):
                    break
                # No reservation or send: re-evaluate all eligible routes after contention.
                time.sleep(min(delay, max(0.0, self.deadline - time.monotonic())))
                if self.is_cancelled():
                    break
                delay = min(1.0, delay * 2)
            if not response.get("reservation_id"):
                if prior is not None:
                    prior["recovery_routing"] = active_scheduler.receipt
                    prior["recovery_error"] = response["error_message"]
                    response = prior
                break
            result = coordinator.lifecycle.get_task_result(task_id)
            if result is not None:
                self._final_results[task_id] = result
            invocation = self.protected_adapter.last_result
            attempt = {key: response.get(key) for key in (
                "reservation_id", "selected_model", "provider", "quota_identity",
                "execution_mode", "execution_outcome", "acceptance_outcome", "failure_category")}
            attempt.update(task_id=task_id, run_id=run_id, number=len(attempts) + 1,
                           managed_receipt=bool(invocation and invocation.evidence.get("managed_receipt")),
                           http_status=invocation.evidence.get("http_status") if invocation else None,
                           invocation_outcome=invocation.outcome.value if invocation else None,
                           token_usage=invocation.token_usage if invocation else None)
            attempt.update(attempt_id=attempt["reservation_id"], invocation_id=attempt["reservation_id"])
            # Recovery may have a durable historical dispatch claim without a
            # new adapter call. No replay does not establish provider non-receipt.
            attempt.update(grant_consumed=self.protected_adapter.grant_consumptions > before,
                           adapter_invoked=self.protected_adapter.adapter_invoked,
                           provider_acceptance="UNKNOWN" if (
                               self.protected_adapter.adapter_invoked
                               or response.get("recovered_without_dispatch")) else "NOT_SENT")
            attempt.update(duration_s=round(time.monotonic() - started, 6),
                           dispatched_alias=invocation.requested_model if invocation and
                           invocation.evidence.get("http_status") else None)
            attempt.update(transport=invocation.evidence.get("error_class") if invocation else None,
                           reported_model=invocation.evidence.get("reported_model") if invocation else None,
                           routing=active_scheduler.receipt,
                           role="main_worker" if attempt["selected_model"] == self.scheduler.main_model else "specialist",
                           kind="initial" if not attempts else "retry" if is_retry else "continuation" if (
                               "tools" in attempts[-1] or attempts[-1].get("length_continuation")) else "fallback")
            if active_scheduler.inventory_order and not response.get("recovered_without_dispatch"):
                active_scheduler.finish_call(attempt["reservation_id"], attempt["http_status"],
                                             attempt["adapter_invoked"])
            attempts.append(attempt)
            usage = attempt["token_usage"] or {}
            if usage.get("accounting") == "ACTUAL" and type(usage.get("total_tokens")) is int:
                self.known_tokens += usage["total_tokens"]
            else:
                self.unknown_usage = True
            if response["status"] == "length-continuation":
                attempt["length_continuation"] = True
                attempt["failure_category"] = "output-truncated"
                conversation.truncated = True
                if invocation.content:
                    conversation.history.append({"role": "assistant", "content": invocation.content})
                conversation.history.append({"role": "user", "content": (
                    "The previous generation reached its output limit. No action from that round ran. "
                    "Continue the same task using the existing observations. Return a complete tool call "
                    "or the required complete final result, not a fragment. Avoid repeating analysis.")})
                response.update(status="failed", error_message="Truncated; continuation not completed")
                scheduler = Scheduler(db_path=self.db_path)
                scheduler.pinned_route = (attempt["selected_model"], attempt["provider"],
                                          attempt["quota_identity"], attempt["execution_mode"])
            elif response["status"] == "continuation":
                attempt["failure_category"] = "tool-blocked"
                events: list[dict] = []
                attempt["tools"] = events
                response.update(status="failed", error_message="Tool execution blocked or failed")
                if sum("tools" in a or a.get("length_continuation", False) for a in attempts) >= conversation.limit or self.is_cancelled():
                    response["error_message"] = "Iteration limit or cancellation"
                    break
                try:
                    conversation.execute(invocation, self.protected_adapter, self.is_cancelled, events)
                except Exception:  # noqa: BLE001 - A failed tool may have had effects; never replay it.
                    break
                attempt["failure_category"] = None
                scheduler = Scheduler(db_path=self.db_path)
                scheduler.pinned_route = (attempt["selected_model"], attempt["provider"],
                                          attempt["quota_identity"], attempt["execution_mode"])
            else:
                if (not conversation.seen and attempt["execution_mode"] == "AGENTIC"
                        and response.get("finish_reason") == "length"
                        and not response.get("tool_calls") and not response.get("recovered_without_dispatch")):
                    attempt["pre_effect_rejection"] = response.get("acceptance_outcome") == "rejected"
                # Never migrate an active tool session or carry a draft to another route.
                scheduler, retry_delay = (None, None) if conversation.seen else next_scheduler(
                    self.db_path, task_contract.fallback_policy, attempts, self.retry_schedule)
                if scheduler is not None:
                    conversation.history = initial_history.copy()
                    conversation.truncated = False
            if scheduler is None or self.is_cancelled():
                break
            if self.checkpoints and not conversation.seen and not attempt.get("length_continuation"):
                self.checkpoints.save_progress(task_contract, response, attempts)
            # Terminal lifecycle records stay immutable. A fresh attempt shares the
            # original task, run, trace store, protected boundary and reservation DB.
            scheduler.main_model = self.scheduler.main_model
            scheduler.inventory_order = self.scheduler.inventory_order
            if task_contract.fallback_policy == "exhaust" and attempt["failure_category"] in ("quota_exhausted", "rpm_rate_limit"):
                self.scheduler.rejected_pools.add(attempt["quota_identity"])
            scheduler.rejected_pools = self.scheduler.rejected_pools | {
                a["quota_identity"] for a in attempts
                if retry_delay is None or a["quota_identity"] != attempts[-1]["quota_identity"]
                if a["execution_outcome"] == "failed" or a["acceptance_outcome"] == "rejected"
            }
            prior = response
            previous = response["reservation_id"]
            adapter = SchedulerAdapter(scheduler)
            lifecycle = ExecutionLifecycleCoordinator(
                self.protected_adapter, SchedulerReservationAPI(adapter), self.trace_store, run_id)
            coordinator = ExecutionIntegrationCoordinator(self.protected_adapter, adapter, lifecycle)

        if any(item["execution_outcome"] == "succeeded" for item in attempts):
            response["actual_execution"] = True
        response["attempts"] = attempts
        if attempts:
            self._result_cache[idempotency_key] = response
            if self.checkpoints:
                self.checkpoints.save(task_contract, response, self._final_results.get(task_id))
        return response

    def _execute_attempt(self, task_contract: TaskContract,
                         coordinator: ExecutionIntegrationCoordinator,
                         previous: str | None, conversation: Conversation) -> dict[str, Any]:
        task_id = task_contract.task_id
        run_id = self.run_id
        try:
            context = coordinator.execute_task(task_contract, run_id, previous_reservation=previous)
        except (IntegrationError, PermissionError, sqlite3.Error, IdempotencyConflictError, _scheduler_mod.IdempotencyConflictError) as e:
            scheduler = coordinator.scheduler_adapter.scheduler
            existing = scheduler.get_reservation_by_idempotency_key(
                f"recovery/{previous}" if previous else f"{run_id}:{task_id}") if hasattr(scheduler, "dispatch_state") else None
            if existing:
                state = scheduler.dispatch_state(existing["reservation_id"])
                if state and (state["dispatched_at"] or state["status"] == "UNKNOWN_OUTCOME"):
                    return {"status": "failed", "error_message": "Incomplete durable result; reconcile without replay",
                            "failure_category": "unknown-outcome", "execution_outcome": "unknown",
                            "recovered_without_dispatch": True,
                            "acceptance_outcome": "not-evaluated", "actual_execution": False,
                            "reservation_id": existing["reservation_id"], "selected_model": state["model_id"],
                            "quota_identity": state["quota_identity"], "task_id": task_id}
            return {
                "status": "failed",
                "error_message": str(e),
                "failure_category": "no-qualified-candidate",
                "routing": coordinator.scheduler_adapter.scheduler.receipt,
                "task_id": task_id,
                "actual_execution": False,
            }

        # Configure the protected dispatch boundary with the selected route.
        self.protected_adapter.set_route_identity(
            context.selected_model, context.selected_provider,
            context.quota_identity, context.execution_mode
        )

        self.protected_adapter.reset_attempt()
        try:
            coordinator.start_execution(task_contract)
            state = coordinator.lifecycle.get_task_state(task_id)
            invocation_result = None
            if state == LifecycleState.EXECUTION_STARTED:
                invocation_result = self.protected_adapter.last_result
                if invocation_result is not None:
                    coordinator.complete_execution(task_contract, invocation_result)
        except (sqlite3.Error, ValueError) as exc:
            # After invocation, even writing UNKNOWN may fail. The durable claim
            # still fences dispatch. Never reclassify this as pre-dispatch.
            return {"status": "failed", "actual_execution": False,
                    "error_message": f"Dispatch or settlement failed: {exc}",
                    "failure_category": "settlement" if self.protected_adapter.adapter_invoked else "dispatch-claim",
                    "execution_outcome": "unknown" if self.protected_adapter.adapter_invoked else "not-started",
                    "acceptance_outcome": "not-evaluated", "reservation_id": context.reservation_id,
                    "selected_model": context.selected_model, "provider": context.selected_provider,
                    "quota_identity": context.quota_identity, "execution_mode": context.execution_mode}
        except LifecycleError as exc:
            return {"status": "failed", "actual_execution": False,
                    "error_message": str(exc), "failure_category": "dispatch-claim"}
        state = coordinator.lifecycle.get_task_state(task_id)

        acceptance = None
        if state == LifecycleState.EXECUTION_SUCCEEDED and invocation_result is not None:
            over_limit = invocation_result.evidence.get("output_overrun", False)
            if (not over_limit and conversation.tools and not conversation.truncated
                    and context.execution_mode == "AGENTIC" and conversation.limit > 1
                    and not conversation.seen
                    and invocation_result.finish_reason == "length" and not invocation_result.tool_calls
                    and isinstance(invocation_result.content, (str, type(None)))
                    and invocation_result.evidence.get("managed_receipt") is True
                    and invocation_result.evidence.get("http_status") == 200):
                return {"status": "length-continuation", "actual_execution": True,
                        "execution_outcome": "succeeded", "acceptance_outcome": "not-evaluated",
                        "selected_model": context.selected_model, "provider": context.selected_provider,
                        "execution_mode": context.execution_mode, "quota_identity": context.quota_identity,
                        "reservation_id": context.reservation_id}
            if not over_limit and conversation.executable(invocation_result):
                return {"status": "continuation", "actual_execution": True,
                        "execution_outcome": "succeeded", "acceptance_outcome": "not-evaluated",
                        "selected_model": context.selected_model, "provider": context.selected_provider,
                        "execution_mode": context.execution_mode, "quota_identity": context.quota_identity,
                        "reservation_id": context.reservation_id}
            # Genuine acceptance: evaluate criteria against actual evidence.
            evidence = None if over_limit or invocation_result.tool_calls is not None or invocation_result.finish_reason != "stop" else invocation_result
            criterion_results = self._evaluate_criteria(task_contract, evidence)
            # A newly admitted answer is a different evaluation, never a revision
            # of the rejected answer within its original reservation.
            if previous and task_contract.fallback_policy == "exhaust":
                from .acceptance import _request_scope

                token = _request_scope.set(f"{_request_scope.get()}:{context.reservation_id}")
                try:
                    acceptance = coordinator.evaluate_acceptance(task_contract, criterion_results)
                finally:
                    _request_scope.reset(token)
            else:
                acceptance = coordinator.evaluate_acceptance(task_contract, criterion_results)

        state = coordinator.lifecycle.get_task_state(task_id)

        # Build the response. The actual model content is preserved from the
        # invocation result and included in every response that has it.
        content = getattr(invocation_result, "content", None) if invocation_result else None
        finish_reason = getattr(invocation_result, "finish_reason", None) if invocation_result else None
        tool_calls = getattr(invocation_result, "tool_calls", None) if invocation_result else None
        token_usage = getattr(invocation_result, "token_usage", None) if invocation_result else None

        if state == LifecycleState.FINALIZED and acceptance is not None and acceptance.success:
            task_result = coordinator.lifecycle.get_task_result(task_id)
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
                # Route metadata is known from the Scheduler decision; the
                # execution did not produce invocation evidence, so token
                # usage and invocation provenance remain absent.
                "selected_model": context.selected_model,
                "provider": context.selected_provider,
                "quota_identity": context.quota_identity,
                "execution_mode": context.execution_mode,
                "reservation_id": context.reservation_id,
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
                # Route metadata is known from the Scheduler decision; the
                # Provider side effect is unconfirmed, so invocation
                # evidence remains absent.
                "selected_model": context.selected_model,
                "provider": context.selected_provider,
                "quota_identity": context.quota_identity,
                "execution_mode": context.execution_mode,
                "reservation_id": context.reservation_id,
            }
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
                # Route metadata is known from the Scheduler decision and
                # the invocation completed; it is preserved so the parent
                # result can attribute the rejected execution.
                "selected_model": context.selected_model,
                "provider": context.selected_provider,
                "quota_identity": context.quota_identity,
                "execution_mode": context.execution_mode,
                "reservation_id": context.reservation_id,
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
            return response
        return {
            "status": "failed",
            "task_id": task_id,
            "error_message": f"Unexpected lifecycle state: {state.value}",
            "failure_category": "unexpected",
            "actual_execution": False,
            "execution_outcome": "unknown",
            "acceptance_outcome": "not-evaluated",
            "selected_model": context.selected_model,
            "provider": context.selected_provider,
            "quota_identity": context.quota_identity,
            "execution_mode": context.execution_mode,
            "reservation_id": context.reservation_id,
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
        errors = parent_request.validate() + validate_dag(parent_request)
        if errors:
            raise ValueError("; ".join(errors))
        if self.checkpoints:
            self.checkpoints.bind(parent_request)
        limits = parent_request.resource_constraints
        for count in (limits.max_concurrent_children, limits.max_total_tokens):
            if count is not None and (type(count) is not int or count < 0):
                raise ValueError("Invalid resource budget")
        duration = limits.max_duration_s
        if duration is not None and (type(duration) not in (float, int) or not math.isfinite(duration) or duration < 0):
            raise ValueError("Invalid duration")
        if limits.max_concurrent_children is not None and limits.max_concurrent_children < 1:
            self.cancel("no available child capacity")
        if limits.max_duration_s is not None:
            self.deadline = time.monotonic() + limits.max_duration_s
        self.token_limit = limits.max_total_tokens
        artifacts: dict[str, dict] = {}
        owners = set()
        for child in parent_request.tasks:
            for artifact in child.expected_artifacts:
                key = artifact.artifact_id or artifact.path
                if not key or key in owners or not normalize_artifact_path(artifact.path or key):
                    raise ValueError("Invalid or conflicting artifact")
                if self.artifact_root is not None:
                    relative(artifact.path or key)
                owners.add(key)
        if owners and self.artifact_root is not None and not self.is_cancelled():
            self.artifact_root = self.artifact_root.absolute()
            if self.checkpoints:
                self.artifact_root = self.checkpoints.artifact_root(self.artifact_root, parent_request.tasks)
            else:
                self.artifact_root.mkdir(exist_ok=False)
                self.artifact_root = self.artifact_root.resolve()
        tasks = {t.task_id: t for t in parent_request.tasks}
        succeeded: set[str] = set()
        task_results = []
        task_outputs: dict[str, Any] = {}
        any_executed = False
        from concurrent.futures import ThreadPoolExecutor
        from contextvars import copy_context

        order = topological_order(parent_request)
        width = 1
        prepared: dict[str, dict] = {}
        fork = getattr(self.underlying_adapter, "fork", None)
        slots = min(8, limits.max_concurrent_children or 1) if (
            callable(fork) and self.token_limit is None and self.artifact_root is None
            and parent_request.execution_strategy in ("PARALLEL", "HYBRID")) else 1

        def isolated(t):
            engine = OperationalMultiProviderSlice(self.db_path, self.run_id, self.grant_id,
                execution_adapter=fork(self.run_id), route_grants=self.route_grants)
            engine.retry_schedule = self.retry_schedule
            engine.scheduler.main_model = self.scheduler.main_model
            engine.scheduler.inventory_order = self.scheduler.inventory_order
            engine.scheduler.rejected_pools = self.scheduler.rejected_pools.copy()
            engine.checkpoints = self.checkpoints
            engine.protected_adapter.cancelled = self.is_cancelled
            engine.deadline = self.deadline
            engine.inputs = [a for a in artifacts.values() if a["producer"] in t.dependencies]
            response = engine.execute_task(t)
            if self.task_observer:
                self.task_observer(t, response)
            return engine, response

        for index, task_id in enumerate(order):
            task = tasks[task_id]
            metadata = {"objective": task.objective, "dependencies": list(task.dependencies),
                        "expected_artifacts": [asdict(a) for a in task.expected_artifacts]}
            if task_id not in prepared and (self.is_cancelled() or not succeeded.issuperset(task.dependencies)):
                state = TaskState.CANCELLED if self._cancelled else TaskState.BLOCKED
                reason = self._cancel_reason if self._cancelled else "prerequisite not accepted"
                task_results.append(TaskResult(task_id=task_id, state=state, result_summary=reason or "cancelled"))
                task_outputs[task_id] = {**metadata, "status": state.value.lower(),
                                         "actual_execution": False, "error_message": reason,
                                         "attempts": []}
                continue
            self.inputs = [a for a in artifacts.values() if a["producer"] in task.dependencies]
            if slots > 1 and task_id not in prepared:
                batch = []
                for key in order[index:index+slots]:
                    candidate = tasks[key]
                    if (candidate.tools or candidate.execution_mode_requirement != "ONE_SHOT"
                            or not succeeded.issuperset(candidate.dependencies)
                            or (candidate.constraints or {}).get("workspace") is not None):
                        break
                    batch.append(candidate)
                if len(batch) > 1:
                    width = max(width, len(batch))
                    with ThreadPoolExecutor(len(batch)) as pool:
                        futures = {t.task_id: pool.submit(copy_context().run, isolated, t) for t in batch}
                        for key, future in futures.items():
                            engine, prepared[key] = future.result()
                            self.scheduler.rejected_pools.update(engine.scheduler.rejected_pools)
                            self._final_results.update(engine._final_results)
                            self.known_tokens += engine.known_tokens
                            self.unknown_usage |= engine.unknown_usage
            parallel_result = task_id in prepared
            task_response = prepared.pop(task_id) if parallel_result else self.execute_task(task)
            if self.task_observer and not parallel_result:
                self.task_observer(task, task_response)
            if task_response["status"] == "success" and task.expected_artifacts:
                try:
                    if self.checkpoints:
                        artifacts.update(materialize(task, task_response, self.artifact_root, recover=True))
                    else:
                        artifacts.update(materialize(task, task_response, self.artifact_root))
                except (KeyError, ValueError, TypeError, OSError):
                    task_response.update(status="failed", error_message="Missing artifact content")
            # Preserve the actual task output, associated with its task ID.
            # Includes execution metadata: token usage, invocation provenance,
            # execution outcome, acceptance outcome, content, tool calls.
            invocation_result = task_response.get("invocation_result") or {}
            task_outputs[task.task_id] = {
                **metadata,
                "attempts": task_response["attempts"],
                "recovery_routing": task_response.get("recovery_routing"),
                "failure_category": task_response.get("failure_category"),
                "routing": task_response.get("routing"),
                "recovery_error": task_response.get("recovery_error"),
                "error_message": task_response.get("error_message"),
                "status": task_response.get("status"),
                "content": task_response.get("content"),
                "finish_reason": task_response.get("finish_reason"),
                "tool_calls": task_response.get("tool_calls"),
                "actual_execution": task_response.get("actual_execution"),
                "execution_outcome": task_response.get("execution_outcome"),
                "acceptance_outcome": task_response.get("acceptance_outcome"),
                "token_usage": invocation_result.get("token_usage"),
                "invocation_outcome": invocation_result.get("outcome"),
                "resolved_model": invocation_result.get("resolved_model"),
                "provider": task_response.get("provider"),
                "selected_model": task_response.get("selected_model"),
                "quota_identity": task_response.get("quota_identity"),
                "execution_mode": task_response.get("execution_mode"),
                "reservation_id": task_response.get("reservation_id"),
            }
            if task_response.get("actual_execution"):
                any_executed = True
            # Use the authoritative TaskResult owned by the Lifecycle (it has
            # the valid acceptance evaluation when SUCCEEDED).
            tr = self._final_results.get(task_id)
            if tr is None:
                tr = TaskResult(task_id=task_id, state=TaskState.FAILED,
                                result_summary=task_response.get("error_message") or "failed")
            elif tr.state == TaskState.SUCCEEDED and task_response["status"] == "success":
                succeeded.add(task_id)
            else:
                tr.state = TaskState.FAILED
            task_results.append(tr)

        # Cancellation turns the Parent CANCELLED when it was a genuine
        # user cancellation or deadline exhaustion. A token-limit or unknown-usage
        # cancellation after the final completed task must not turn a successful
        # Parent into CANCELLED — UNKNOWN accounting is preserved separately in
        # the usage field below.
        self.is_cancelled()
        genuine_cancellation = any(t.state == TaskState.CANCELLED for t in task_results) or (self._cancelled
                                and self._termination_reason in (
                                    TerminationReason.USER_CANCELLED,
                                    TerminationReason.TIMEOUT))
        parent_state = (ParentState.CANCELLED
                        if genuine_cancellation
                        else aggregate_parent_result(parent_request, task_results))
        joined_parts = None
        joined_output = None
        if parent_state == ParentState.SUCCEEDED and parent_request.expected_joined is not None:
            joined_parts = [
                task_outputs[t.task_id]["content"].strip()
                if any(c.criterion_id == "exact" and isinstance(c.expected_result, str)
                       for c in t.acceptance_criteria)
                else task_outputs[t.task_id]["content"]
                for t in parent_request.tasks]
            combined = "\n".join(joined_parts)
            if combined != parent_request.expected_joined:
                parent_state = ParentState.FAILED
            else:
                joined_output = combined
        parent_result = ParentResult(
            parent_request_id=parent_request.parent_request_id,
            state=parent_state,
            termination_reason=(self._termination_reason
                                if parent_state == ParentState.CANCELLED else None),
            objective=parent_request.objective,
            task_results=task_results,
        )
        return {
            "status": parent_state.value,
            "parallel_width": width,
            "parent_accepted": parent_state == ParentState.SUCCEEDED,
            "parent_request_id": parent_request.parent_request_id,
            "objective": parent_request.objective,
            "task_count": len(parent_request.tasks),
            "task_results": parent_result.to_dict(),
            "task_outputs": task_outputs,
            "joined_output": joined_output,
            "joined_parts": ([[t.task_id, part] for t, part in zip(parent_request.tasks, joined_parts)]
                             if joined_output is not None and joined_parts is not None else None),
            "artifacts": artifacts,
            "usage": {"accounting": "UNKNOWN" if self.unknown_usage or not any_executed else "ACTUAL",
                      "known_tokens": self.known_tokens,
                      "total_tokens": None if self.unknown_usage or not any_executed else self.known_tokens},
            "actual_execution": any_executed,
            "provenance": "operational-slice",
        }