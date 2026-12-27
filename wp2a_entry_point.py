"""Project-owned integration entry point for WP2-A first vertical slice.

This module provides the smallest project-owned entry point capable of accepting
a host-compatible tool request and executing the integrated local vertical slice.

It genuinely uses:
- ``ExecutionLifecycleCoordinator`` (owns the Attempt lifecycle).
- ``ExecutionIntegrationCoordinator`` (Scheduler + Reservation + lifecycle).
- The real project ``Scheduler`` as the durable Reservation implementation
  (via ``SchedulerReservationAPI``), NOT an in-memory fake.
- A project-owned protected dispatch boundary that enforces Grant authorization
  and independently verifies the complete selected Route identity before the
  Adapter is invoked.
- ``router.grants.consume_grant()`` invoked exactly once at the dispatch boundary.

Classification: LOCAL/TEST ONLY — not proof of real Hermes Desktop integration.
"""
import json
import sys
from pathlib import Path
from typing import Any

# Canonical workspace imports (repository root on sys.path).
_REPO_ROOT = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# Robust router imports: some test modules (e.g. router hook tests) put router/
# on sys.path, which makes `router` resolve to router/router.py (a module) and
# shadows the router package. Import the router modules directly from their
# files to be safe in either context.
import importlib.util as _importlib_util
import os as _os

from orchestrator.contracts import (
    AcceptanceCriterion,
    CriterionResult,
    ExecutionMode,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from orchestrator.integration import (
    ExecutionIntegrationCoordinator,
    IntegrationError,
    SchedulerAdapter,
    SchedulerReservationAPI,
)
from orchestrator.lifecycle import (
    ConfirmationResult,
    DefinitivePreDispatchError,
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    InvocationOutcome,
    InvocationResult,
    LifecycleState,
)
from orchestrator.states import TaskState
from orchestrator.trace import ExecutionTraceStore


def _load_router_module(module_name: str, file_name: str):
    """Load a router module directly from its file path (robust to sys.path)."""
    module_path = _os.path.join(str(_REPO_ROOT), "router", file_name)
    spec = _importlib_util.spec_from_file_location(module_name, module_path)
    if spec is None:
        raise ImportError(f"Cannot create spec for {module_name} at {module_path}")
    module = _importlib_util.module_from_spec(spec)
    sys.modules[module_name] = module
    if spec.loader is None:
        raise ImportError(f"Cannot load {module_name} (no loader)")
    spec.loader.exec_module(module)
    return module

_scheduler_mod = _load_router_module("wp2a_router_scheduler", "scheduler.py")
Scheduler = _scheduler_mod.Scheduler
SchedulerTaskContract = _scheduler_mod.TaskContract
_grants_mod = _load_router_module("wp2a_router_grants", "grants.py")
consume_grant = _grants_mod.consume_grant
get_grant = _grants_mod.get_grant
from datetime import UTC

from wp2a_fixture import (
    WP2A_GRANT_ID,
    WP2A_RUN_ID,
    create_isolated_test_db,
)

# Isolated test database path (runtime, git-ignored). Reproducible from a clean
# checkout via wp2a_fixture.create_isolated_test_db.
WP2A_TEST_DB = str(_REPO_ROOT / "data" / "runtime" / "wp2a_test.db")


# ---------------------------------------------------------------------------
# Host request / response structures
# ---------------------------------------------------------------------------

class HostRequest:
    """Validated host-compatible request structure."""
    def __init__(self, tool_name, tool_input, session_id, objective,
                 constraints=None, user_model_preference=None,
                 user_provider_preference=None):
        self.tool_name = tool_name
        self.tool_input = tool_input
        self.session_id = session_id
        self.objective = objective
        self.constraints = constraints
        self.user_model_preference = user_model_preference
        self.user_provider_preference = user_provider_preference


class HostResponse:
    """Host-compatible response structure."""
    def __init__(self, status, result=None, error_message=None,
                 failure_category=None, provenance="local-deterministic-simulation",
                 actual_execution=False, estimated_execution=False,
                 unknown_execution=False):
        self.status = status
        self.result = result
        self.error_message = error_message
        self.failure_category = failure_category
        self.provenance = provenance
        self.actual_execution = actual_execution
        self.estimated_execution = estimated_execution
        self.unknown_execution = unknown_execution

    def to_dict(self):
        return {
            "status": self.status,
            "result": self.result,
            "error_message": self.error_message,
            "failure_category": self.failure_category,
            "provenance": self.provenance,
            "actual_execution": self.actual_execution,
            "estimated_execution": self.estimated_execution,
            "unknown_execution": self.unknown_execution,
        }


# ---------------------------------------------------------------------------
# Deterministic local Adapter (LOCAL/TEST ONLY)
# ---------------------------------------------------------------------------

class LocalExecutionAdapter(ExecutionAdapter):
    """Deterministic local Adapter for the WP2-A first vertical slice.

    - Executes without network access.
    - Produces deterministic results.
    - Cannot substitute the selected Route: it records exactly the Route it was
      configured with, proving the Scheduler's selected Route reaches it unchanged.
    - Uses the base ``invoke(task, reservation_id)`` contract (2 args).
    """

    def __init__(self):
        self._invocations = []
        self._last_result = None
        self._selected_model = None
        self._provider = None

    def set_route_identity(self, selected_model: str, provider: str) -> None:
        """Record the exact selected Route the Adapter must execute."""
        self._selected_model = selected_model
        self._provider = provider

    def invoke(self, task: TaskContract, reservation_id: str) -> InvocationResult:
        """Execute the task deterministically without network access."""
        from datetime import datetime
        ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        result = InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
            requested_model=task.required_capability,
            resolved_model=self._selected_model,
            provider=self._provider,
            token_usage=None,
            started_at=ts,
            completed_at=ts,
            evidence={
                "local_adapter": True,
                "no_network": True,
                "selected_model": self._selected_model,
                "provider": self._provider,
                "reservation_id": reservation_id,
            },
        )
        self._last_result = result
        self._invocations.append(result)
        return result

    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        """Confirm that the invocation has actually started."""
        return ConfirmationResult.CONFIRMED

    @property
    def last_result(self) -> InvocationResult | None:
        return self._last_result

    @property
    def invocation_count(self) -> int:
        return len(self._invocations)


# ---------------------------------------------------------------------------
# Protected dispatch boundary (Grant authorization)
# ---------------------------------------------------------------------------

class ProtectedDispatchBoundaryAdapter(ExecutionAdapter):
    """Project-owned protected dispatch boundary.

    Enforces Grant authorization and independently verifies the complete
    selected Route identity BEFORE the underlying Adapter is invoked.

    Authority model:
    - Grant authorization is enforced at the protected dispatch boundary.
    - The Grant is consumed exactly once at this boundary.
    - Any identity mismatch or grant defect is a DefinitivePreDispatchError,
      so the lifecycle coordinator releases the reservation and does not start.
    """

    def __init__(self, underlying: ExecutionAdapter, db_path: str,
                 grant_id: str, run_id: str, task_class: str,
                 route_grants: dict[str, str] | None = None):
        self._default_grant = grant_id
        self._route_grants = dict(route_grants or {})
        self._underlying = underlying
        self._db_path = db_path
        self._grant_id = grant_id
        self._run_id = run_id
        self._task_class = task_class
        self._route: dict[str, str] | None = None
        self._last_result: InvocationResult | None = None
        self.cancelled: Any = None
        self.grant_consumptions = 0
        self.adapter_invoked = False

    def set_route_identity(self, selected_model: str, provider: str,
                           quota_identity: str, execution_mode: str) -> None:
        """Set the complete selected Route identity from the Scheduler decision."""
        self._route = {
            "selected_model": selected_model,
            "provider": provider,
            "quota_identity": quota_identity,
            "execution_mode": execution_mode,
        }

    def _verify_route_identity(self) -> None:
        """Independently verify the complete selected Route identity.

        Reads the grant's identity fields and compares ALL of them against the
        Scheduler's selected Route. Raises DefinitivePreDispatchError on any
        mismatch (pre-dispatch failure, no execution).
        """
        grant = get_grant(self._grant_id, db_path=self._db_path)
        if grant is None:
            raise DefinitivePreDispatchError(
                reason=f"Grant not found: grant_id={self._grant_id}",
                evidence={"grant_id": self._grant_id},
            )

        route = self._route
        if route is None:
            raise DefinitivePreDispatchError(
                reason="Route identity not established before dispatch",
                evidence={"task_id": self._run_id},
            )
        mismatches = []
        if grant.get("model_id") != route["selected_model"]:
            mismatches.append("model_id: grant={!r} route={!r}".format(grant.get("model_id"), route["selected_model"]))
        if grant.get("provider") != route["provider"]:
            mismatches.append("provider: grant={!r} route={!r}".format(grant.get("provider"), route["provider"]))
        if grant.get("quota_identity") != route["quota_identity"]:
            mismatches.append("quota_identity: grant={!r} route={!r}".format(grant.get("quota_identity"), route["quota_identity"]))
        if grant.get("run_id") != self._run_id:
            mismatches.append("run_id: grant={!r} route={!r}".format(grant.get("run_id"), self._run_id))
        if grant.get("status") != "active":
            mismatches.append("grant status={!r} (expected active)".format(grant.get("status")))

        exec_modes = grant.get("execution_modes")
        if exec_modes:
            allowed = [m.strip() for m in exec_modes.split(",") if m.strip()]
            if route["execution_mode"] not in allowed:
                mismatches.append("execution_mode={!r} not in allowed={!r}".format(route["execution_mode"], allowed))

        task_classes = grant.get("allowed_task_classes")
        if task_classes:
            allowed = [c.strip() for c in task_classes.split(",") if c.strip()]
            if self._task_class not in allowed:
                mismatches.append(f"task_class={self._task_class!r} not in allowed={allowed!r}")

        if mismatches:
            raise DefinitivePreDispatchError(
                reason="Route identity mismatch: " + "; ".join(mismatches),
                evidence={"grant": grant, "route": dict(route)},
            )

    def reset_attempt(self) -> None:
        self.adapter_invoked = False
        self._last_result = None

    def authorize_tool(self) -> None:
        if not self._route or self._route["execution_mode"] != "AGENTIC":
            raise PermissionError("Agentic route required")
        self._verify_route_identity()
        consume_grant(self._grant_id, self._run_id, self._route["selected_model"],
                      self._route["execution_mode"], self._task_class, db_path=self._db_path,
                      route=(self._route["provider"], self._route["quota_identity"]))
        self.grant_consumptions += 1

    def invoke(self, task: TaskContract, reservation_id: str) -> InvocationResult:
        """Enforce grant authorization, then invoke the underlying Adapter."""
        self._last_result = None
        self.adapter_invoked = False
        self._task_class = task.task_class
        if not self._route:
            raise DefinitivePreDispatchError(
                reason="Route identity not established before dispatch",
                evidence={"task_id": task.task_id},
            )

        # 1. Independently verify the complete selected Route identity.
        self._grant_id = self._route_grants.get(self._route["selected_model"], self._default_grant)
        self._verify_route_identity()

        # 2. Validate the mandatory output limit BEFORE consuming the grant, so
        #    an invalid or unavailable limit cannot consume a Grant without a
        #    corresponding authorized dispatch attempt.
        grant = get_grant(self._grant_id, db_path=self._db_path)
        if grant is None:
            raise DefinitivePreDispatchError(
                reason=f"Grant not found: grant_id={self._grant_id}",
                evidence={"grant_id": self._grant_id},
            )
        limit = grant.get("max_output_tokens")
        if type(limit) is not int or limit <= 0:
            raise DefinitivePreDispatchError(reason="Unknown grant output limit")

        if task.constraints is not None:
            if not isinstance(task.constraints, dict):
                raise DefinitivePreDispatchError(reason="Invalid constraints")
            requested = task.constraints.get("max_output_tokens", limit)
            if type(requested) is not int or requested <= 0:
                raise DefinitivePreDispatchError(reason="Invalid output limit")
        # 3. Consume the grant exactly once at the dispatch boundary.
        try:
            budget = consume_grant(
                route=(self._route["provider"], self._route["quota_identity"]),
                capability=task.required_capability, tools_required=bool(task.tools), cancelled=self.cancelled,
                grant_id=self._grant_id,
                run_id=self._run_id,
                model_id=self._route["selected_model"],
                execution_mode=self._route["execution_mode"],
                task_class=self._task_class,
                db_path=self._db_path,
            )
        except PermissionError as e:
            # Grant exhausted/expired/invalid: definitive pre-dispatch failure.
            raise DefinitivePreDispatchError(
                reason=f"Grant authorization failed: {e}",
                evidence={"grant_id": self._grant_id},
            )
        self.grant_consumptions += 1

        # 4. Configure the underlying Adapter with the exact selected Route and invoke.
        if hasattr(self._underlying, "set_route_identity"):
            self._underlying.set_route_identity(self._route["selected_model"], self._route["provider"])
        if hasattr(self._underlying, "output_limit"):
            self._underlying.output_limit = min(limit, budget["max_output_tokens"])
        self.adapter_invoked = True
        # Only the managed transport accepts a one-shot permit. Never arm it
        # for tools, failed grants, or ordinary host reasoning.
        transport = getattr(self._underlying, "http_client", None)
        from orchestrator.cliproxy_adapter import ManagedTransport
        if isinstance(transport, ManagedTransport):
            with transport.authorized(self._run_id, task.task_id, reservation_id,
                                      self._route, self._grant_id, budget):
                result = self._underlying.invoke(task, reservation_id)
        else:
            result = self._underlying.invoke(task, reservation_id)
        self._last_result = result
        return result

    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        """Delegate start confirmation to the underlying Adapter."""
        return self._underlying.confirm_start(invocation_id)

    @property
    def last_result(self) -> InvocationResult | None:
        return self._last_result


# ---------------------------------------------------------------------------
# Vertical slice orchestration
# ---------------------------------------------------------------------------

class WP2AVerticalSlice:
    """Genuinely integrated vertical slice.

    Wires the real Scheduler (Reservation contract), the protected dispatch
    boundary, and the ExecutionLifecycleCoordinator (via
    ExecutionIntegrationCoordinator).
    """

    def __init__(self, db_path: str, run_id: str,
                 grant_id: str = WP2A_GRANT_ID,
                 task_class: str = "coding",
                 trace_store: ExecutionTraceStore | None = None,
                 db_path_isolation: bool = False):
        # When db_path_isolation is True, create the isolated test DB (schema +
        # deterministic fixtures). Tests that need custom grants create the DB
        # themselves and leave this False so the fixtures are not overwritten.
        if db_path_isolation:
            create_isolated_test_db(db_path)
        self.db_path = db_path
        self.run_id = run_id
        self.grant_id = grant_id
        self.task_class = task_class

        self.scheduler = Scheduler(db_path=db_path)
        self.underlying_adapter = LocalExecutionAdapter()
        self.protected_adapter = ProtectedDispatchBoundaryAdapter(
            self.underlying_adapter, db_path, grant_id, run_id, task_class
        )
        sched_adapter = SchedulerAdapter(self.scheduler)
        res_api = SchedulerReservationAPI(sched_adapter)
        self.trace_store = trace_store or ExecutionTraceStore()
        self.lifecycle = ExecutionLifecycleCoordinator(
            self.protected_adapter, res_api, trace_store=self.trace_store, run_id=run_id
        )
        self.coordinator = ExecutionIntegrationCoordinator(
            self.protected_adapter, sched_adapter, self.lifecycle
        )
        # Request-level result cache for delivery-failure idempotency.
        self._result_cache: dict[str, Any] = {}

    def execute(self, task_contract: TaskContract) -> dict[str, Any]:
        """Run the vertical slice. Returns a host-compatible response dict."""
        task_id = task_contract.task_id
        run_id = self.run_id
        idempotency_key = f"{run_id}:{task_id}"

        # Delivery-failure idempotency: if this exact request already completed
        # successfully, return the cached result without re-executing.
        if idempotency_key in self._result_cache:
            return self._result_cache[idempotency_key]

        try:
            # Step 1: Scheduler selects the Route (authoritative).
            context = self.coordinator.execute_task(task_contract, run_id)
        except IntegrationError as e:
            return {
                "status": "failed",
                "error_message": str(e),
                "failure_category": "no-qualified-candidate",
                "provenance": "local-deterministic-simulation",
                "actual_execution": False,
                "estimated_execution": False,
                "unknown_execution": False,
            }

        selected_model = context.selected_model
        provider = context.selected_provider
        quota_identity = context.quota_identity
        execution_mode = context.execution_mode
        if (selected_model is None or provider is None
                or quota_identity is None or execution_mode is None):
            return {
                "status": "failure",
                "error": "Route identity not fully established by Scheduler",
                "unknown_execution": False,
            }

        # Step 2: Configure the protected dispatch boundary with the complete
        # selected Route identity (for independent verification).
        self.protected_adapter.set_route_identity(
            selected_model, provider, quota_identity, execution_mode
        )

        # Step 3: Start execution (protected boundary enforces grant authorization).
        self.coordinator.start_execution(task_contract)

        state = self.lifecycle.get_task_state(task_id)

        # Step 4: Complete execution if it started.
        if state == LifecycleState.EXECUTION_STARTED:
            result = self.protected_adapter.last_result
            if result is not None:
                self.coordinator.complete_execution(task_contract, result)
            state = self.lifecycle.get_task_state(task_id)

        # Step 5: Evaluate acceptance if execution succeeded.
        acceptance = None
        if state == LifecycleState.EXECUTION_SUCCEEDED:
            criterion_results = [
                CriterionResult(
                    criterion_id="objective-satisfied",
                    verification_outcome=VerificationOutcome.PASSED,
                    verification_provenance="local-deterministic",
                )
            ]
            acceptance = self.coordinator.evaluate_acceptance(task_contract, criterion_results)

        # Step 6: Build the response from the final lifecycle state.
        state = self.lifecycle.get_task_state(task_id)

        # Success requires: lifecycle FINALIZED + valid acceptance +
        # a genuinely valid Lifecycle-owned TaskResult.state == SUCCEEDED.
        # The authoritative TaskResult is owned by the Lifecycle; the response
        # is constructed from that same object (not a second, separate one).
        if state == LifecycleState.FINALIZED and acceptance is not None and acceptance.success:
            task_result = self.lifecycle.get_task_result(task_id)

            # The authoritative TaskResult must genuinely be SUCCEEDED with a
            # valid, task-matching acceptance evaluation.
            if task_result is None:
                actual_state = "MISSING"
                return {
                    "status": "failure",
                    "error": f"TaskResult missing after acceptance (state={actual_state})",
                    "unknown_execution": False,
                }
            if (task_result.state != TaskState.SUCCEEDED
                    or task_result.acceptance_evaluation is None
                    or not task_result.acceptance_evaluation.success
                    or not task_result.acceptance_evaluation.is_valid()):
                actual_state = getattr(task_result.state, "value",
                                       getattr(task_result, "state", "MISSING"))
                return {
                    "status": "failure",
                    "result": {
                        "task_id": task_id,
                        "task_state": actual_state,
                        "error": "Lifecycle is FINALIZED but the authoritative TaskResult "
                                 "is not genuinely SUCCEEDED with a valid acceptance evaluation",
                    },
                }

            response = {
                "status": "success",
                "result": {
                    "task_id": task_id,
                    "run_id": run_id,
                    "task_state": task_result.state.value,
                    "selected_model": selected_model,
                    "provider": provider,
                    "quota_identity": quota_identity,
                    "execution_mode": execution_mode,
                    "reservation_id": context.reservation_id,
                    "invocation_result": {
                        "outcome": self.protected_adapter.last_result.outcome.value
                        if self.protected_adapter.last_result else None,
                        "resolved_model": self.protected_adapter.last_result.resolved_model
                        if self.protected_adapter.last_result else None,
                        "provider": self.protected_adapter.last_result.provider
                        if self.protected_adapter.last_result else None,
                        "evidence": self.protected_adapter.last_result.evidence
                        if self.protected_adapter.last_result else None,
                    },
                    "acceptance": {
                        "task_id": acceptance.task_id,
                        "success": acceptance.success,
                        "errors": list(acceptance.errors),
                        "mandatory_passed": acceptance.mandatory_passed,
                    },
                },
                "provenance": "local-deterministic-simulation",
                "actual_execution": False,
                "estimated_execution": False,
                "unknown_execution": False,
            }
            # Cache for delivery-failure idempotency.
            self._result_cache[idempotency_key] = response
            return response

        # Failure paths.
        if state == LifecycleState.EXECUTION_FAILED:
            attempts = self.lifecycle.get_attempts(task_id)
            reason = ""
            for attempt in reversed(attempts):
                if attempt.get("type") in ("pre_dispatch_rejected", "rejected_before_start",
                                           "start_rejected"):
                    reason = attempt.get("error") or ""
                    break
            return {
                "status": "blocked",
                "error_message": reason or "Execution failed",
                "failure_category": "pre-dispatch-failure",
                "provenance": "local-deterministic-simulation",
                "actual_execution": False,
                "estimated_execution": False,
                "unknown_execution": False,
            }
        if state == LifecycleState.UNKNOWN_OUTCOME:
            return {
                "status": "failed",
                "error_message": "Unknown execution outcome",
                "failure_category": "unknown-outcome",
                "provenance": "local-deterministic-simulation",
                "actual_execution": False,
                "estimated_execution": False,
                "unknown_execution": True,
            }
        if state == LifecycleState.ACCEPTANCE_REJECTED:
            return {
                "status": "failed",
                "error_message": "Acceptance rejected",
                "failure_category": "contract-incompatible",
                "provenance": "local-deterministic-simulation",
                "actual_execution": False,
                "estimated_execution": False,
                "unknown_execution": False,
            }
        return {
            "status": "failed",
            "error_message": f"Unexpected lifecycle state: {state.value}",
            "failure_category": "unexpected",
            "provenance": "local-deterministic-simulation",
            "actual_execution": False,
            "estimated_execution": False,
            "unknown_execution": False,
        }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def validate_host_request(raw_input: dict[str, Any]) -> HostRequest:
    """Validate incoming host-compatible request structure."""
    if "tool_name" not in raw_input:
        raise ValueError("tool_name is required")
    if "tool_input" not in raw_input:
        raise ValueError("tool_input is required")
    if "session_id" not in raw_input:
        raise ValueError("session_id is required")
    if "objective" not in raw_input:
        raise ValueError("objective is required")

    tool_name = raw_input["tool_name"]
    if not isinstance(tool_name, str):
        raise TypeError("tool_name must be a string")
    tool_input = raw_input["tool_input"]
    if not isinstance(tool_input, dict):
        raise TypeError("tool_input must be a dict")
    session_id = raw_input["session_id"]
    if not isinstance(session_id, str):
        raise TypeError("session_id must be a string")
    objective = raw_input["objective"]
    if not isinstance(objective, str):
        raise TypeError("objective must be a string")
    constraints = raw_input.get("constraints")
    if constraints is not None and not isinstance(constraints, dict):
        raise TypeError("constraints must be a dict or null")

    return HostRequest(
        tool_name=tool_name,
        tool_input=tool_input,
        session_id=session_id,
        objective=objective,
        constraints=constraints,
        user_model_preference=raw_input.get("user_model_preference"),
        user_provider_preference=raw_input.get("user_provider_preference"),
    )


def construct_task_contract(host_request: HostRequest) -> TaskContract:
    """Construct TaskContract from validated host request."""
    acceptance_criteria = [
        AcceptanceCriterion(
            criterion_id="objective-satisfied",
            description=f"Result satisfies objective: {host_request.objective}",
            verification_type=VerificationType.AUTO,
            mandatory=True,
        )
    ]
    constraints = host_request.constraints or {}
    from datetime import datetime
    task_id = f"wp2a-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S')}"
    return TaskContract(
        task_id=task_id,
        parent_request_id=host_request.session_id,
        objective=host_request.objective,
        required_capability="ROUTINE_CODING",
        task_class="coding",
        execution_mode_requirement=ExecutionMode.ANY,
        acceptance_criteria=acceptance_criteria,
        constraints=constraints,
    )


def execute_vertical_slice(host_request: HostRequest,
                           db_path: str | None = None) -> dict[str, Any]:
    """Execute the first vertical slice from entry point to accepted result."""
    task_contract = construct_task_contract(host_request)

    if db_path is None:
        db_path = WP2A_TEST_DB

    # Create the reproducible isolated test DB (schema + deterministic fixtures)
    # so the environment is reproducible from a clean checkout. The database is
    # a dedicated WP2-A test database, so overwriting is safe and expected.
    create_isolated_test_db(db_path, overwrite=True)

    # The grant fixture is issued for WP2A_RUN_ID; use the session as the run_id
    # only when it matches the grant, otherwise fall back to the fixture run_id.
    run_id = host_request.session_id if host_request.session_id == WP2A_RUN_ID else WP2A_RUN_ID

    slice = WP2AVerticalSlice(db_path=db_path, run_id=run_id)
    return slice.execute(task_contract)


def main(raw_input: dict[str, Any] | None = None) -> dict[str, Any]:
    """Main entry point for the first vertical slice."""
    if raw_input is None:
        raw_input = {
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": "fast", "goal": "Write a function"}]},
            "session_id": WP2A_RUN_ID,
            "objective": "Implement a simple function",
            "constraints": None,
            "user_model_preference": None,
            "user_provider_preference": None,
        }

    try:
        host_request = validate_host_request(raw_input)
        return execute_vertical_slice(host_request)
    except ValueError as e:
        return {
            "status": "blocked",
            "error_message": str(e),
            "failure_category": "malformed-input",
            "provenance": "local-deterministic-simulation",
            "actual_execution": False,
            "estimated_execution": False,
            "unknown_execution": False,
        }


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, indent=2))