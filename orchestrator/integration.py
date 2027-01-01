"""Scheduler & Reservation Integration.

Bridges the Orchestrator Lifecycle Coordinator with the Router/Scheduler.
"""

import inspect
import threading
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .contracts import ExecutionMode
from .contracts import TaskContract as OrchestratorTaskContract
from .lifecycle import (
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    InvocationResult,
    LifecycleState,
    ReservationAPI,
)


class IntegrationError(Exception):
    """Raised when integration invariant is violated."""


@dataclass
class IntegrationContext:
    """Context for a single execution attempt."""
    task_id: str
    run_id: str
    schedule_decision: Any = None
    router_result: Any = None
    reservation_id: str | None = None
    quota_identity: str | None = None
    selected_model: str | None = None
    selected_provider: str | None = None
    execution_mode: str | None = None


class SchedulerAdapter:
    """Adapter that provides scheduling and reservation.
    
    Wraps any scheduler-like object that has:
    - schedule(contract, run_id, task_id) -> decision with selected_model, quota_identity, etc.
    - create_reservation(quota_identity, run_id, model_id) -> dict with reservation_id
    - consume_reservation(reservation_id) -> dict
    - release_reservation(reservation_id) -> dict
    - mark_unknown_outcome(reservation_id) -> dict
    
    Converts Orchestrator TaskContract to Scheduler TaskContract.
    """
    
    def __init__(self, scheduler: Any = None):
        self.scheduler = scheduler
    
    def _convert_contract(self, contract: OrchestratorTaskContract) -> Any:
        """Convert Orchestrator TaskContract to Scheduler TaskContract.

        Semantically faithful conversion: preserves all fields that are part
        of the canonical contract and relevant to routing, execution,
        verification, or fallback. An import/configuration failure must be
        explicit — it must never turn a restrictive task into a less
        restrictive task.
        """
        # Map execution_mode_requirement to allowed_execution_adapters
        adapters = []
        if contract.execution_mode_requirement is not None \
                and contract.execution_mode_requirement != ExecutionMode.ANY:
            adapters = [contract.execution_mode_requirement.value]

        # Try to create a proper Scheduler TaskContract
        try:
            from router.scheduler import TaskContract as _STC
        except ImportError:
            try:
                from scheduler import TaskContract as _STC  # type: ignore[no-redef]
            except ImportError:
                # Explicit failure: never silently downgrade to a permissive
                # SimpleNamespace. A restrictive task must not become less
                # restrictive.
                raise IntegrationError(
                    "Cannot import Scheduler TaskContract. The Scheduler "
                    "module is required for contract conversion. "
                    "Ensure the router package is available."
                )

        # Legacy entry points load scheduler.py under an alias. Resolve the
        # class identity from the actual method owner, not the concrete subclass
        # module. Claim owns the isinstance check; schedule is the legacy fallback.
        for method_name in ('claim_dispatch', 'schedule'):
            method = getattr(self.scheduler, method_name, None)
            if not inspect.ismethod(method):
                continue
            namespace = method.__func__.__globals__
            owner = namespace.get('Scheduler')
            scheduler_contract = namespace.get('TaskContract')
            if (inspect.isclass(owner) and isinstance(self.scheduler, owner)
                    and owner.__dict__.get(method_name) is method.__func__
                    and inspect.isclass(scheduler_contract)
                    and scheduler_contract.__module__ == owner.__module__):
                _STC = scheduler_contract
                break

        # Convert acceptance_criteria to both a string summary and the
        # structured list (preserving the full criterion definitions).
        acceptance_str = ""
        if contract.acceptance_criteria:
            acceptance_str = "; ".join(
                f"{c.criterion_id}: {c.description}"
                for c in contract.acceptance_criteria
            )
        acceptance_structured = [
            {
                "criterion_id": c.criterion_id,
                "description": c.description,
                "verification_type": c.verification_type.value,
                "expected_result": c.expected_result,
                "mandatory": c.mandatory,
            }
            for c in contract.acceptance_criteria
        ]

        # Convert expected_artifacts to a list of dicts
        expected_artifacts = [
            {
                "artifact_id": a.artifact_id,
                "path": a.path,
                "artifact_type": a.artifact_type,
            }
            for a in contract.expected_artifacts
        ]

        # Only explicit fit fields are requirements; context_budget is a legacy
        # estimate/default, never evidence of an actual task requirement.
        constraints = contract.constraints
        if constraints is not None and not isinstance(constraints, dict):
            raise IntegrationError('Task constraints must be a mapping')
        fit = {}
        for name, default in (('required_context_tokens', None),
                              ('required_output_tokens', None),
                              ('required_repository_access', False)):
            values = []
            if hasattr(contract, name):
                values.append(getattr(contract, name))
            if constraints is not None and name in constraints:
                values.append(constraints[name])
            for value in values:
                if name == 'required_repository_access':
                    valid = type(value) is bool
                else:
                    valid = value is None or (type(value) is int and value > 0)
                if not valid:
                    raise IntegrationError(f'Invalid explicit fit requirement {name}: {value!r}')
            # Neither source may weaken an explicit requirement in the other.
            explicit = [value for value in values if value is not None]
            fit[name] = max(explicit) if explicit else default

        return _STC(
            **fit,
            capability=contract.required_capability,
            task_class=contract.task_class,
            allowed_execution_adapters=adapters,
            # Orchestrator fields preserved
            task_id=contract.task_id,
            parent_request_id=contract.parent_request_id,
            objective=contract.objective,
            acceptance_criteria=acceptance_str,
            acceptance_criteria_structured=acceptance_structured,
            dependencies=list(contract.dependencies),
            tools=list(contract.tools),
            constraints=contract.constraints,
            expected_artifacts=expected_artifacts,
            verification=contract.verification,
            fallback_policy=contract.fallback_policy,
            priority=contract.priority,
            required=contract.required,
        )
    
    def get_schedule_decision(self, contract: OrchestratorTaskContract, 
                               run_id: str, task_id: str) -> Any:
        """Get schedule decision from Scheduler."""
        _, decision = self.get_checked_schedule_decision(contract, run_id, task_id)
        return decision

    def get_checked_schedule_decision(self, contract: OrchestratorTaskContract,
                                      run_id: str, task_id: str) -> tuple[Any, Any]:
        """Return the exact contract checked by this particular scheduling call."""
        sched_contract = self._convert_contract(contract)
        return sched_contract, self.scheduler.schedule(sched_contract, run_id, task_id)
    
    def create_reservation(self, quota_identity: str, run_id: str, 
                            model_id: str, idempotency_key: str | None = None) -> dict[str, Any]:
        """Create a reservation via Scheduler.
        
        If idempotency_key is provided, the Scheduler MUST support durable idempotency.
        Silently downgrading a keyed request to non-idempotent is not allowed.
        Uses signature inspection to detect capability, not TypeError catching.
        """
        import inspect
        
        # Check if the scheduler's create_reservation supports idempotency_key
        try:
            sig = inspect.signature(self.scheduler.create_reservation)
            supports_key = 'idempotency_key' in sig.parameters
        except (TypeError, ValueError):
            # Can't inspect - assume not supported
            supports_key = False
        
        if idempotency_key is not None:
            if supports_key:
                return self.scheduler.create_reservation(
                    quota_identity=quota_identity,
                    run_id=run_id,
                    model_id=model_id,
                    idempotency_key=idempotency_key
                )
            else:
                # Fail explicitly - never silently downgrade
                raise IntegrationError(
                    f"Scheduler does not support durable idempotency but idempotency_key "
                    f"was provided: {idempotency_key}"
                )
        
        # No key - backward compatible
        return self.scheduler.create_reservation(
            quota_identity=quota_identity,
            run_id=run_id,
            model_id=model_id
        )
    
    def get_reservation_by_idempotency_key(self, idempotency_key: str) -> dict[str, Any] | None:
        """Retrieve a reservation by its idempotency key."""
        if hasattr(self.scheduler, 'get_reservation_by_idempotency_key'):
            return self.scheduler.get_reservation_by_idempotency_key(idempotency_key)
        return None
    
    def consume_reservation(self, reservation_id: str) -> dict[str, Any]:
        """Consume a reservation via Scheduler."""
        return self.scheduler.consume_reservation(reservation_id)
    
    def release_reservation(self, reservation_id: str) -> dict[str, Any]:
        """Release a reservation via Scheduler."""
        return self.scheduler.release_reservation(reservation_id)
    
    def mark_unknown_outcome(self, reservation_id: str) -> dict[str, Any]:
        """Mark unknown outcome via Scheduler."""
        return self.scheduler.mark_unknown_outcome(reservation_id)


class SchedulerReservationAPI(ReservationAPI):
    """Reservation API backed by Scheduler."""
    
    def __init__(self, adapter: SchedulerAdapter):
        self.adapter = adapter
        self._claim_contexts: dict[str, tuple[Any, dict]] = {}
        self._claim_lock = threading.Lock()

    def bind_claim(self, reservation_id: str, contract: Any, decision: Any) -> None:
        """Pin checked inputs by reservation, never by the most recent decision."""
        parameters = inspect.signature(self.adapter.scheduler.claim_dispatch).parameters
        if not {'contract', 'selected_candidate'} <= parameters.keys():
            return  # Injected legacy schedulers retain their one-argument API.
        candidates = [c for c in decision.candidates
                      if c.get('model_id') == decision.selected_model
                      and c.get('quota_identity') == decision.quota_identity
                      and c.get('provider') == decision.provider
                      and c.get('execution_mode') == decision.execution_mode
                      and c.get('capability_group') == decision.capability_group]
        if len(candidates) != 1:
            raise IntegrationError('Requirement claim needs one exact selected candidate')
        checked = deepcopy((contract, candidates[0]))
        with self._claim_lock:
            existing = self._claim_contexts.get(reservation_id)
            if existing is not None and existing != checked:
                raise IntegrationError('Requirement claim reservation already bound to another decision')
            self._claim_contexts[reservation_id] = checked
    
    def create_reservation(self, quota_identity: str, run_id: str, model_id: str,
                          estimated_requests: int = 1, ttl_seconds: int = 300) -> dict[str, Any]:
        return self.adapter.create_reservation(quota_identity, run_id, model_id)
    
    def consume_reservation(self, reservation_id: str) -> dict[str, Any]:
        return self.adapter.consume_reservation(reservation_id)
    
    def release_reservation(self, reservation_id: str) -> dict[str, Any]:
        return self.adapter.release_reservation(reservation_id)
    
    def mark_unknown_outcome(self, reservation_id: str) -> dict[str, Any]:
        return self.adapter.mark_unknown_outcome(reservation_id)
    
    def claim_dispatch(self, reservation_id: str) -> dict[str, Any]:
        with self._claim_lock:
            checked = self._claim_contexts.get(reservation_id)
        claim_dispatch = self.adapter.scheduler.claim_dispatch
        parameters = inspect.signature(claim_dispatch).parameters
        if {'contract', 'selected_candidate'} <= parameters.keys():
            if checked is None:
                raise ValueError('Requirement claim has no attempt-bound checked decision')
            contract, selected = deepcopy(checked)
            claim = claim_dispatch(reservation_id, contract=contract, selected_candidate=selected)
        else:
            claim = claim_dispatch(reservation_id)
        if not claim:
            raise ValueError("Missing reservation")
        return claim
    
    def clear_dispatch(self, reservation_id: str) -> None:
        self.adapter.scheduler.clear_dispatch(reservation_id)


class _CheckedClaimReservationAPI:
    """Preserve injected accounting APIs while retaining Scheduler claim authority."""

    def __init__(self, delegate: Any, checked: SchedulerReservationAPI):
        self.delegate = delegate
        self.checked = checked

    def claim_dispatch(self, reservation_id: str) -> dict[str, Any]:
        return self.checked.claim_dispatch(reservation_id)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.delegate, name)


def _idempotency_key(run_id: str, task_id: str) -> str:
    """Generate idempotency key from run_id and task_id."""
    return f"{run_id}:{task_id}"


class ExecutionIntegrationCoordinator:
    """Coordinates execution with Scheduler/Router integration.
    
    Flow:
    1. Accept TaskContract
    2. Get ScheduleDecision from Scheduler
    3. Validate route compatibility (execution mode, capability evidence)
    4. Create reservation (with orphaning prevention and thread safety)
    5. Delegate to LifecycleCoordinator
    """
    
    def __init__(self, 
                 execution_adapter: ExecutionAdapter,
                 scheduler_adapter: SchedulerAdapter,
                 lifecycle_coordinator: ExecutionLifecycleCoordinator | None = None):
        self.execution_adapter = execution_adapter
        self.scheduler_adapter = scheduler_adapter
        self.reservation_api = SchedulerReservationAPI(scheduler_adapter)
        self.lifecycle = lifecycle_coordinator or ExecutionLifecycleCoordinator(
            execution_adapter, self.reservation_api
        )
        if isinstance(getattr(self.lifecycle, 'reservation_api', None), SchedulerReservationAPI):
            # An injected lifecycle may already own a separate API instance.
            if self.lifecycle.reservation_api.adapter.scheduler is not scheduler_adapter.scheduler:
                raise IntegrationError('Lifecycle reservation API uses a different Scheduler')
            self.reservation_api = self.lifecycle.reservation_api
        elif (hasattr(self.lifecycle, 'reservation_api')
              and {'contract', 'selected_candidate'} <= inspect.signature(
                  scheduler_adapter.scheduler.claim_dispatch).parameters.keys()):
            self.lifecycle.reservation_api = _CheckedClaimReservationAPI(
                self.lifecycle.reservation_api, self.reservation_api)
        self._contexts: dict[str, IntegrationContext] = {}
        self._reservations_created: dict[str, str] = {}
        self._preparation_failures: dict[str, dict] = {}
        self._reservation_lock = threading.Lock()
    
    def execute_task(self, contract: OrchestratorTaskContract, 
                     run_id: str, *, previous_reservation: str | None = None) -> IntegrationContext:
        """Execute a task through the full integration flow.
        
        Returns IntegrationContext with reservation and scheduling info.
        """
        task_id = contract.task_id
        idempotency_key = _idempotency_key(run_id, task_id)
        
        if previous_reservation:
            # A separate claim, tied to the durable first reservation, never a new run.
            idempotency_key = f"recovery/{previous_reservation}"

        # A restart may adopt only this exact undispatched reservation. Pinning
        # is a filter, not selection: Scheduler still validates the full contract.
        scheduler = self.scheduler_adapter.scheduler
        existing = None
        if hasattr(scheduler, "get_reservation_by_idempotency_key"):
            existing = scheduler.get_reservation_by_idempotency_key(idempotency_key)
        if existing and existing.get("status") != "RESERVED":
            raise IntegrationError("Existing attempt requires reconciliation; do not replay")
        if existing and hasattr(scheduler, "dispatch_state"):
            state = scheduler.dispatch_state(existing["reservation_id"])
            if state and state["dispatched_at"]:
                scheduler.mark_unknown_outcome(existing["reservation_id"])
                raise IntegrationError("Existing dispatched attempt has UNKNOWN outcome; do not replay")
        if hasattr(scheduler, "resume_reservation"):
            scheduler.resume_reservation = existing["reservation_id"] if existing else None
        # Step 1: Get schedule decision
        checked_contract, decision = self.scheduler_adapter.get_checked_schedule_decision(
            contract, run_id, task_id)
        
        if not decision.selected_model:
            raise IntegrationError(
                f"No eligible model for task {task_id}: {decision.selection_reason}"
            )
        
        # Step 2: Validate route compatibility
        self._validate_route(contract, decision)
        
        # Step 3: Create reservation (prevent duplicates, thread-safe)
        reservation_id = self._get_or_create_reservation(
            idempotency_key, decision.quota_identity, run_id, decision.selected_model
        )
        
        self.reservation_api.bind_claim(reservation_id, checked_contract, decision)

        # Step 4: Store context
        context = IntegrationContext(
            task_id=task_id,
            run_id=run_id,
            schedule_decision=decision,
            reservation_id=reservation_id,
            quota_identity=decision.quota_identity,
            selected_model=decision.selected_model,
            selected_provider=decision.provider,
            execution_mode=decision.execution_mode
        )
        self._contexts[task_id] = context
        
        # Step 5: Prepare task in lifecycle, with orphaning prevention
        try:
            self.lifecycle.prepare_task(contract)
        except Exception as e:
            self._handle_preparation_failure(task_id, reservation_id, e)
            raise
        
        # Step 6: Adopt the reservation in the lifecycle coordinator. This
        # transitions READY -> RESERVED and stores the reservation_id via the
        # public API, preserving the authoritative TaskResult created by
        # prepare_task() (state=PENDING).
        self.lifecycle.adopt_reservation(contract, reservation_id)
        if self.lifecycle.get_task_state(task_id) != LifecycleState.RESERVED:
            raise IntegrationError(
                f"Task {task_id} did not reach RESERVED after reservation"
            )
        
        return context
    
    def start_execution(self, contract: OrchestratorTaskContract) -> None:
        """Start execution for a prepared task."""
        task_id = contract.task_id
        if task_id in self._preparation_failures:
            raise IntegrationError(
                f"Cannot start execution for task {task_id}: preparation failed earlier"
            )
        self.lifecycle.start_execution(contract)
    
    def complete_execution(self, contract: OrchestratorTaskContract, 
                           result: InvocationResult) -> None:
        """Complete execution with result."""
        self.lifecycle.complete_execution(contract, result)
    
    def evaluate_acceptance(self, contract: OrchestratorTaskContract,
                           criterion_results: list) -> Any:
        """Evaluate acceptance criteria."""
        return self.lifecycle.evaluate_acceptance(contract, criterion_results)
    
    def get_task_state(self, task_id: str) -> LifecycleState:
        """Get current lifecycle state."""
        return self.lifecycle.get_task_state(task_id)
    
    def get_context(self, task_id: str) -> IntegrationContext | None:
        """Get integration context."""
        return self._contexts.get(task_id)
    
    def get_attempts(self, task_id: str) -> list[dict]:
        """Get all attempts."""
        return self.lifecycle.get_attempts(task_id)
    
    def _validate_route(self, contract: OrchestratorTaskContract, 
                        decision: Any) -> None:
        """Validate that the selected route satisfies the Task Contract.
        
        Checks:
        1. Execution mode compatibility
        2. Required capability matches selected candidate's capability_group
        3. Capability evidence is VERIFIED
        """
        # Check execution mode compatibility
        contract_mode = contract.execution_mode_requirement
        if contract_mode and decision.execution_mode \
                and contract_mode != ExecutionMode.ANY and contract_mode != decision.execution_mode:
            raise IntegrationError(
                f"Execution mode mismatch: contract={contract_mode}, "
                f"route={decision.execution_mode}"
                )
        
        # Check required capability against selected candidate's capability_group
        required_cap = contract.required_capability
        decision_cap = getattr(decision, 'capability_group', None)
        if required_cap:
            if not decision_cap:
                raise IntegrationError(
                    f"Capability group missing from schedule decision: "
                    f"required={required_cap}"
                )
            if decision_cap != required_cap:
                raise IntegrationError(
                    f"Capability mismatch: required={required_cap}, "
                    f"selected={decision_cap}"
                )
        
        # Check capability evidence state
        if decision.capability_evidence is not None \
                and decision.capability_evidence != "VERIFIED":
            raise IntegrationError(
                f"Capability evidence not VERIFIED: {decision.capability_evidence}"
                )
    
    def _get_or_create_reservation(self, idempotency_key: str, quota_identity: str,
                                    run_id: str, model_id: str) -> str:
        """Get or create reservation, preventing duplicates.
        
        Thread-safe: uses a lock to prevent concurrent duplicate creation.
        Database-enforced: passes idempotency_key to Scheduler for durable idempotency.
        """
        with self._reservation_lock:
            # Check in-memory cache first
            if idempotency_key in self._reservations_created:
                return self._reservations_created[idempotency_key]
            
            reservation = self.scheduler_adapter.create_reservation(
                quota_identity, run_id, model_id, idempotency_key
            )
            reservation_id = reservation.get("reservation_id")
            if not reservation_id:
                raise IntegrationError("Reservation creation did not return reservation_id")
            
            # Only cache successful creation; failed creation propagates for retry.
            self._reservations_created[idempotency_key] = reservation_id
            return reservation_id
    
    def _handle_preparation_failure(self, task_id: str, reservation_id: str, 
                                      error: Exception) -> None:
        """Handle lifecycle preparation failure after reservation creation.
        
        Releases the reservation since we have definitive evidence that
        execution has not started.
        """
        self._preparation_failures[task_id] = {
            "error": str(error),
            "reservation_id": reservation_id,
            "reservation_released": False
        }
        
        try:
            scheduler = getattr(self.scheduler_adapter, "scheduler", None)
            if scheduler is not None and hasattr(scheduler, "release_unclaimed"):
                self._preparation_failures[task_id]["reservation_released"] = scheduler.release_unclaimed(reservation_id)
                return
            self.scheduler_adapter.release_reservation(reservation_id)
            self._preparation_failures[task_id]["reservation_released"] = True
        except Exception:  # noqa: BLE001 - cleanup must not fail silently; mark UNKNOWN
            if hasattr(getattr(self.scheduler_adapter, "scheduler", None), "release_unclaimed"):
                return  # CAS failure: never overwrite a concurrent owner.
            try:
                self.scheduler_adapter.mark_unknown_outcome(reservation_id)
            except Exception:  # noqa: BLE001,S110 - best-effort; outcome already recorded
                pass
    
    def get_preparation_failure(self, task_id: str) -> dict | None:
        """Get preparation failure info for a task."""
        return self._preparation_failures.get(task_id)
