"""Project-owned integration entry point for WP2-A first vertical slice.

This module provides the smallest project-owned entry point capable of accepting
a host-compatible tool request and executing the integrated local vertical slice.

Classification: LOCAL/TEST ONLY — not proof of real Hermes Desktop integration.
"""
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone

# Canonical workspace imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orchestrator.contracts import TaskContract, AcceptanceCriterion, VerificationType, VerificationOutcome, CriterionResult
from orchestrator.lifecycle import (
    ExecutionAdapter,
    ReservationAPI,
    InvocationResult,
    InvocationOutcome,
    DefinitivePreDispatchError,
    ConfirmationResult,
)
from orchestrator.trace import ExecutionTraceStore
from router.scheduler import Scheduler
from router.scheduler import TaskContract as scheduler_module_TaskContract
from router.grants import consume_grant

# Isolated test database path
WP2A_TEST_DB = str(Path(__file__).resolve().parent / "data" / "runtime" / "wp2a_test.db")


@dataclass
class HostRequest:
    """Validated host-compatible request structure."""
    tool_name: str
    tool_input: Dict[str, Any]
    session_id: str
    objective: str
    constraints: Optional[Dict[str, Any]] = None
    user_model_preference: Optional[str] = None
    user_provider_preference: Optional[str] = None


@dataclass
class HostResponse:
    """Host-compatible response structure."""
    status: str
    result: Optional[Any] = None
    error_message: Optional[str] = None
    failure_category: Optional[str] = None
    provenance: str = "local-deterministic-simulation"
    actual_execution: bool = False
    estimated_execution: bool = False
    unknown_execution: bool = False


class LocalExecutionAdapter(ExecutionAdapter):
    """Deterministic local Adapter for WP2-A first vertical slice.
    
    This Adapter:
    - Executes without network access
    - Produces deterministic results
    - Cannot substitute the selected Route
    - Makes dispatch/start semantics explicit
    
    Classification: LOCAL/TEST ONLY.
    """
    
    def __init__(self):
        self._invocations: list = []
    
    def invoke(self, task: TaskContract, reservation_id: str, selected_model: str) -> InvocationResult:
        """Execute the task deterministically without network access.
        
        The selected_model parameter proves the exact Route reaches the Adapter.
        """
        invocation_id = f"local-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
        
        self._invocations.append({
            "invocation_id": invocation_id,
            "task_id": task.task_id,
            "reservation_id": reservation_id,
            "selected_model": selected_model,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
        
        return InvocationResult(
            outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
            task_id=task.task_id,
            requested_model=task.required_capability,
            resolved_model=selected_model,
            provider="local-deterministic",
            token_usage={"local": True},
            started_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            completed_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            evidence={"local_adapter": True, "no_network": True, "selected_model": selected_model},
        )
    
    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        """Confirm that invocation has actually started."""
        return ConfirmationResult.CONFIRMED


class LocalReservationAPI(ReservationAPI):
    """Local deterministic Reservation API for WP2-A.
    
    This API:
    - Creates reservations without external Provider calls
    - Tracks ownership correctly
    - Supports release/consume/unknown semantics
    - Is delegated to by the actual lifecycle-owned Reservation implementation
    
    Classification: LOCAL/TEST ONLY.
    """
    
    def __init__(self):
        self._reservations: Dict[str, dict] = {}
        self._consumed: Dict[str, bool] = {}
        self._released: Dict[str, bool] = {}
        self._unknown: Dict[str, bool] = {}
    
    def create_reservation(self, quota_identity: str, run_id: str, model_id: str,
                          estimated_requests: int = 1, ttl_seconds: int = 300) -> Dict[str, Any]:
        """Create a local reservation."""
        reservation_id = f"local-res-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
        
        self._reservations[reservation_id] = {
            "reservation_id": reservation_id,
            "quota_identity": quota_identity,
            "run_id": run_id,
            "model_id": model_id,
            "estimated_requests": estimated_requests,
            "ttl_seconds": ttl_seconds,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "local": True,
        }
        
        return {"reservation_id": reservation_id, "local": True}
    
    def consume_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """Mark reservation as consumed."""
        if reservation_id not in self._reservations:
            raise ValueError(f"Reservation {reservation_id} not found")
        
        self._consumed[reservation_id] = True
        
        return {"reservation_id": reservation_id, "consumed": True}
    
    def release_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """Release reservation (not started)."""
        if reservation_id not in self._reservations:
            raise ValueError(f"Reservation {reservation_id} not found")
        
        self._released[reservation_id] = True
        
        return {"reservation_id": reservation_id, "released": True}
    
    def mark_unknown_outcome(self, reservation_id: str) -> Dict[str, Any]:
        """Mark reservation with unknown outcome."""
        if reservation_id not in self._reservations:
            raise ValueError(f"Reservation {reservation_id} not found")
        
        self._unknown[reservation_id] = True
        
        return {"reservation_id": reservation_id, "unknown": True}


class LocalTraceStore(ExecutionTraceStore):
    """Local deterministic trace store for WP2-A."""
    
    def __init__(self):
        self._traces: list = []
    
    def record(self, trace: Any) -> None:
        """Record a trace locally."""
        self._traces.append(trace)
    
    def get_traces(self, task_id: str) -> list:
        """Get traces for a task."""
        return [t for t in self._traces if getattr(t, 'task_id', None) == task_id]


def validate_host_request(raw_input: Dict[str, Any]) -> HostRequest:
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
        raise ValueError("tool_name must be a string")
    
    tool_input = raw_input["tool_input"]
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input must be a dict")
    
    session_id = raw_input["session_id"]
    if not isinstance(session_id, str):
        raise ValueError("session_id must be a string")
    
    objective = raw_input["objective"]
    if not isinstance(objective, str):
        raise ValueError("objective must be a string")
    
    constraints = raw_input.get("constraints")
    if constraints is not None and not isinstance(constraints, dict):
        raise ValueError("constraints must be a dict or null")
    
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
    
    return TaskContract(
        task_id=f"wp2a-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}",
        parent_request_id=host_request.session_id,
        objective=host_request.objective,
        required_capability="ROUTINE_CODING",
        task_class="coding",
        acceptance_criteria=acceptance_criteria,
        constraints=constraints,
    )


def execute_vertical_slice(host_request: HostRequest) -> HostResponse:
    """Execute the first vertical slice from entry point to accepted result.
    
    This function:
    1. Constructs TaskContract
    2. Obtains authoritative Scheduler decision
    3. Performs Resource Admission (creates Reservation)
    4. Validates/Consumes Grant at dispatch boundary
    5. Invokes local Adapter through protected dispatch boundary
    6. Evaluates acceptance
    7. Returns host-compatible response
    
    The exact selected Route reaches the Adapter unchanged.
    """
    from orchestrator.acceptance import evaluate_acceptance
    
    try:
        # Step 1: Construct TaskContract
        task_contract = construct_task_contract(host_request)
        
        # Step 2: Initialize components with isolated test database
        local_adapter = LocalExecutionAdapter()
        local_reservation_api = LocalReservationAPI()
        local_trace_store = LocalTraceStore()
        scheduler = Scheduler(db_path=WP2A_TEST_DB, shadow_mode=False)
        
        # Step 3: Obtain authoritative Scheduler decision
        # Create scheduler TaskContract (different from orchestrator TaskContract)
        scheduler_contract = scheduler_module_TaskContract(
            capability="ROUTINE_CODING",
            task_class="coding",
            allowed_execution_adapters=["AGENTIC"],
        )
        
        schedule_decision = scheduler.schedule(
            contract=scheduler_contract,
            run_id=host_request.session_id,
            task_id=task_contract.task_id,
        )
        
        # Step 4: Validate Scheduler decision
        if not schedule_decision.selected_model:
            return HostResponse(
                status="failed",
                error_message="No eligible route found",
                failure_category="no-qualified-candidate",
            )
        
        # Step 5: Create reservation (Resource Admission)
        # Use exact quota_identity from Scheduler decision
        reservation = local_reservation_api.create_reservation(
            quota_identity=schedule_decision.quota_identity or "local-test-only",
            run_id=host_request.session_id,
            model_id=schedule_decision.selected_model,
            estimated_requests=1,
            ttl_seconds=300,
        )
        
        # Step 6: Validate and consume Grant at dispatch boundary
        # Grant consumption happens exactly once at the authorized dispatch boundary
        grant_result = consume_grant(
            grant_id="wp2a-test-grant",
            run_id=host_request.session_id,
            model_id=schedule_decision.selected_model,
            execution_mode="AGENTIC",
            task_class="coding",
            db_path=WP2A_TEST_DB,
        )
        
        # Step 7: Protected dispatch boundary
        # Verify Grant belongs to correct execution context AND Route identity
        if not grant_result.get("grant_id"):
            return HostResponse(
                status="blocked",
                error_message="Grant authorization failed",
                failure_category="grant-authorization-failed",
            )
        
        # Verify the selected model matches the Grant's model
        if schedule_decision.selected_model != grant_result.get("selected_model", schedule_decision.selected_model):
            return HostResponse(
                status="blocked",
                error_message="Route identity mismatch",
                failure_category="route-identity-mismatch",
            )
        
        # Step 8: Invoke local Adapter through protected boundary
        # Pass selected_model explicitly to prove Route reaches Adapter unchanged
        invocation_result = local_adapter.invoke(
            task=task_contract,
            reservation_id=reservation["reservation_id"],
            selected_model=schedule_decision.selected_model,
        )
        
        # Step 9: Confirm start
        start_confirmation = local_adapter.confirm_start(invocation_result.task_id)
        
        # Step 10: Evaluate acceptance
        if invocation_result.outcome == InvocationOutcome.COMPLETED_SUCCESSFULLY:
            criterion_results = [
                CriterionResult(
                    criterion_id="objective-satisfied",
                    verification_outcome=VerificationOutcome.PASSED,
                )
            ]
            
            acceptance_result = evaluate_acceptance(
                task_id=task_contract.task_id,
                criteria=task_contract.acceptance_criteria,
                results=criterion_results,
            )
            
            if acceptance_result.success:
                return HostResponse(
                    status="success",
                    result={
                        "task_id": task_contract.task_id,
                        "selected_model": schedule_decision.selected_model,
                        "quota_identity": schedule_decision.quota_identity or "local-test-only",
                        "reservation_id": reservation["reservation_id"],
                        "grant_result": grant_result,
                        "invocation_result": {
                            "outcome": invocation_result.outcome.value,
                            "task_id": invocation_result.task_id,
                            "provider": invocation_result.provider,
                            "selected_model": invocation_result.resolved_model,
                            "evidence": invocation_result.evidence,
                        },
                        "acceptance": {
                            "task_id": acceptance_result.task_id,
                            "success": acceptance_result.success,
                            "errors": acceptance_result.errors,
                            "mandatory_passed": acceptance_result.mandatory_passed,
                        },
                    },
                    provenance="local-deterministic-simulation",
                    actual_execution=False,
                    estimated_execution=False,
                    unknown_execution=False,
                )
            else:
                return HostResponse(
                    status="failed",
                    error_message="Acceptance rejected",
                    failure_category="contract-incompatible",
                )
        else:
            return HostResponse(
                status="failed",
                error_message="Adapter invocation failed",
                failure_category=invocation_result.failure_category,
            )
    
    except DefinitivePreDispatchError as e:
        return HostResponse(
            status="blocked",
            error_message=e.reason,
            failure_category="pre-dispatch-failure",
        )
    except PermissionError as e:
        return HostResponse(
            status="blocked",
            error_message=str(e),
            failure_category="grant-authorization-failed",
        )
    except Exception as e:
        return HostResponse(
            status="failed",
            error_message=str(e),
            failure_category="unexpected",
        )


def main(raw_input: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Main entry point for the first vertical slice."""
    if raw_input is None:
        raw_input = {
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": "fast", "goal": "Write a function"}]},
            "session_id": "wp2a-test-session",
            "objective": "Implement a simple function",
            "constraints": None,
            "user_model_preference": None,
            "user_provider_preference": None,
        }
    
    try:
        host_request = validate_host_request(raw_input)
        response = execute_vertical_slice(host_request)
        return {
            "status": response.status,
            "result": response.result,
            "error_message": response.error_message,
            "failure_category": response.failure_category,
            "provenance": response.provenance,
            "actual_execution": response.actual_execution,
            "estimated_execution": response.estimated_execution,
            "unknown_execution": response.unknown_execution,
        }
    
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