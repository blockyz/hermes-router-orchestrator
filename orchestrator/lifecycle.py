"""Execution Lifecycle Coordinator.

Coordinates Task execution with reservation and acceptance.
"""

import sqlite3
import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from .acceptance import AcceptanceEvaluationResult
from .contracts import TaskContract
from .results import FailureCategory, TaskResult
from .states import TaskState
from .trace import ExecutionTrace, ExecutionTraceStore


class LifecycleState(str, Enum):
    """Coordinator lifecycle states.
    
    These are coordinator-level states, distinct from TaskState.
    TaskState represents the task's logical state; LifecycleState
    represents the coordination progress.
    """
    PENDING = "PENDING"
    READY = "READY"
    RESERVATION_PENDING = "RESERVATION_PENDING"
    RESERVED = "RESERVED"
    EXECUTION_STARTED = "EXECUTION_STARTED"
    EXECUTION_SUCCEEDED = "EXECUTION_SUCCEEDED"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    ACCEPTANCE_REJECTED = "ACCEPTANCE_REJECTED"
    FINALIZED = "FINALIZED"
    UNKNOWN_OUTCOME = "UNKNOWN_OUTCOME"


class InvocationOutcome(str, Enum):
    """Invocation outcome from execution adapter."""
    REJECTED_BEFORE_START = "REJECTED_BEFORE_START"
    STARTED = "STARTED"
    COMPLETED_SUCCESSFULLY = "COMPLETED_SUCCESSFULLY"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class ConfirmationResult(str, Enum):
    """Result of adapter start confirmation.
    
    CONFIRMED: Adapter has reliable evidence that invocation started.
    REJECTED: Adapter has reliable evidence that invocation was not dispatched
              or accepted and execution definitely did not start.
    AMBIGUOUS: Adapter cannot establish either condition.
    """
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass
class DefinitivePreDispatchError(Exception):
    """Exception indicating definitive pre-dispatch failure.
    
    Only this exception type (or REJECTED_BEFORE_START outcome) permits
    reservation release. Arbitrary exceptions must not be treated as
    definitive pre-start failures.
    """
    reason: str = ""
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class InvocationResult:
    """Result from execution adapter invocation.

    Preserves the actual model response content, finish reason, and
    tool-call data so that downstream components (lifecycle, acceptance,
    aggregation, caller) receive the real generated output.
    """
    outcome: InvocationOutcome
    task_id: str = ""
    sequence: int = 1
    requested_model: str | None = None
    resolved_model: str | None = None
    provider: str | None = None
    error_message: str | None = None
    failure_category: FailureCategory | None = None
    token_usage: Any | None = None
    started_at: str | None = None
    completed_at: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    # Actual model response data (preserved from adapter)
    content: str | None = None
    finish_reason: str | None = None
    tool_calls: list[dict[str, Any]] | None = None


class ExecutionAdapter:
    """Execution adapter interface.
    
    Implementations must provide invoke() and confirm_start().
    Tests use fake adapters; production integration is out of scope for 2.7B.1.
    
    Adapter contract:
    - invoke() may return REJECTED_BEFORE_START for definitive pre-dispatch failure
    - invoke() may raise DefinitivePreDispatchError for typed pre-dispatch failure
    - invoke() must not raise for other expected failures; use outcome to signal
    - confirm_start() returns CONFIRMED, REJECTED, or AMBIGUOUS
    - confirm_start() must not raise; use AMBIGUOUS for uncertain cases
    """
    
    def invoke(self, task: TaskContract, reservation_id: str) -> InvocationResult:
        """Execute the task. Returns InvocationResult.
        
        May return REJECTED_BEFORE_START for definitive pre-dispatch failure.
        May raise DefinitivePreDispatchError for typed pre-dispatch failure.
        Must not raise for other expected failures.
        """
        raise NotImplementedError
    
    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        """Confirm that invocation has actually started.
        
        Returns ConfirmationResult:
        - CONFIRMED: Invocation has started
        - REJECTED: Invocation was rejected before start (definitive evidence)
        - AMBIGUOUS: Cannot determine if invocation started
        
        Must not raise. Use AMBIGUOUS for uncertain cases.
        """
        raise NotImplementedError


class ReservationAPI:
    """Reservation API interface.
    
    Wraps the Scheduler's reservation methods.
    """
    
    def create_reservation(self, quota_identity: str, run_id: str, model_id: str,
                          estimated_requests: int = 1, ttl_seconds: int = 300) -> dict[str, Any]:
        """Create a reservation. Returns dict with reservation_id."""
        raise NotImplementedError
    
    def consume_reservation(self, reservation_id: str) -> dict[str, Any]:
        """Mark reservation as consumed."""
        raise NotImplementedError
    
    def release_reservation(self, reservation_id: str) -> dict[str, Any]:
        """Release reservation (not started)."""
        raise NotImplementedError
    
    def mark_unknown_outcome(self, reservation_id: str) -> dict[str, Any]:
        """Mark reservation with unknown outcome."""
        raise NotImplementedError
    
    def claim_dispatch(self, reservation_id: str) -> dict[str, Any] | None:
        """Atomically claim dispatch for durable execution idempotency.
        
        Returns dict with already_dispatched flag, or None if reservation not found.
        """
        raise NotImplementedError
    
    def clear_dispatch(self, reservation_id: str) -> None:
        """Clear the dispatched marker (used when a dispatch is rolled back)."""
        raise NotImplementedError


class LifecycleError(Exception):
    """Raised when lifecycle invariant is violated."""


# Terminal states that cannot be overwritten
_TERMINAL_STATES = {
    LifecycleState.FINALIZED,
    LifecycleState.EXECUTION_FAILED,
    LifecycleState.ACCEPTANCE_REJECTED,
    LifecycleState.UNKNOWN_OUTCOME,
}


class ExecutionLifecycleCoordinator:
    """Coordinates task execution with reservation and acceptance.
    
    Lifecycle:
    PENDING -> READY -> RESERVATION_PENDING -> RESERVED -> EXECUTION_STARTED
    -> EXECUTION_SUCCEEDED -> ACCEPTANCE_REJECTED | FINALIZED
    -> EXECUTION_FAILED -> (terminal)
    -> UNKNOWN_OUTCOME -> (terminal)
    """
    
    def __init__(self, 
                 execution_adapter: ExecutionAdapter,
                 reservation_api: ReservationAPI,
                 trace_store: ExecutionTraceStore | None = None,
                 run_id: str = ""):
        self.execution_adapter = execution_adapter
        self.reservation_api = reservation_api
        self.trace_store = trace_store
        self.run_id = run_id
        self._coordinator_id = str(uuid.uuid4())
        self._task_states: dict[str, LifecycleState] = {}
        self._task_results: dict[str, TaskResult] = {}
        self._reservation_ids: dict[str, str] = {}
        self._invocation_started: dict[str, bool] = {}
        self._start_evidence: dict[str, dict] = {}
        self._attempts: dict[str, list[dict]] = {}
        self._model_ids: dict[str, str] = {}
        self._provider_ids: dict[str, str] = {}
        self._invocation_ids: dict[str, str] = {}
        self._invocation_id_lock = threading.Lock()
        self._task_locks: dict[str, threading.RLock] = {}
        self._task_locks_lock = threading.Lock()
    
    @property
    def coordinator_id(self) -> str:
        """Stable unique identifier for this coordinator instance."""
        return self._coordinator_id
    
    def _get_task_lock(self, task_id: str) -> threading.RLock:
        """Get or create a per-task reentrant lock for atomic state transitions
        and dispatch serialization.

        The lock is held across the entire start_execution() method so that two
        concurrent callers can never dispatch the same Attempt.
        """
        with self._task_locks_lock:
            if task_id not in self._task_locks:
                self._task_locks[task_id] = threading.RLock()
            return self._task_locks[task_id]
    
    def _get_state(self, task_id: str) -> LifecycleState:
        lock = self._get_task_lock(task_id)
        with lock:
            return self._task_states.get(task_id, LifecycleState.PENDING)
    
    def _is_terminal(self, task_id: str) -> bool:
        lock = self._get_task_lock(task_id)
        with lock:
            return self._task_states.get(task_id, LifecycleState.PENDING) in _TERMINAL_STATES
    
    def _set_state(self, task_id: str, new_state: LifecycleState) -> None:
        """Set state, rejecting transitions from terminal states."""
        lock = self._get_task_lock(task_id)
        with lock:
            current = self._task_states.get(task_id, LifecycleState.PENDING)
            if current in _TERMINAL_STATES and new_state not in _TERMINAL_STATES:
                raise LifecycleError(
                    f"Cannot transition from terminal state {current} "
                    f"to {new_state} for task {task_id}"
                )
            self._task_states[task_id] = new_state
    
    def _check_and_set_state(self, task_id: str, expected: LifecycleState, new_state: LifecycleState) -> None:
        """Atomically check current state and transition to new state.
        
        Raises LifecycleError if current state does not match expected.
        This is the safe method for check-then-act state transitions.
        """
        lock = self._get_task_lock(task_id)
        with lock:
            current = self._task_states.get(task_id, LifecycleState.PENDING)
            if current != expected:
                raise LifecycleError(
                    f"Cannot transition from {current} to {new_state} for task {task_id}: "
                    f"expected {expected}"
                )
            if current in _TERMINAL_STATES and new_state not in _TERMINAL_STATES:
                raise LifecycleError(
                    f"Cannot transition from terminal state {current} "
                    f"to {new_state} for task {task_id}"
                )
            self._task_states[task_id] = new_state
    
    def _record_attempt(self, task_id: str, attempt: dict) -> None:
        if task_id not in self._attempts:
            self._attempts[task_id] = []
        self._attempts[task_id].append(attempt)
    
    def _record_trace(self, task_id: str, outcome: str, 
                      failure_category: str | None = None,
                      failure_category_provenance: str | None = None,
                      error_message: str | None = None,
                      error_type: str | None = None,
                      error_code: str | None = None,
                      failure_stage: str | None = None,
                      invocation_id: str | None = None,
                      started_at: str | None = None,
                      completed_at: str | None = None,
                      usage_provenance: str = "UNKNOWN",
                      token_usage: dict[str, Any] | None = None,
                      execution_mode: str | None = None,
                      retry_events: int | None = None,
                      fallback_events: int | None = None,
                      **kwargs) -> None:
        """Record an execution trace (passive, no side effects)."""
        if not self.trace_store:
            return
        
        # Use provided invocation ID or None (pre-dispatch failures have no invocation)
        if invocation_id is None:
            invocation_id = self._invocation_ids.get(task_id)
        
        # Calculate duration if both timestamps available
        duration_s = None
        if started_at and completed_at:
            try:
                start = datetime.fromisoformat(started_at)
                end = datetime.fromisoformat(completed_at)
                duration_s = (end - start).total_seconds()
            except ValueError:
                pass
        
        # Classify failure if category not explicitly provided
        if failure_category is None and failure_stage:
            failure_category, failure_category_provenance = self._classify_failure_category(
                explicit_category=None,
                error_code=error_code,
                error_message=error_message,
                failure_stage=failure_stage,
            )
        elif failure_category is not None and failure_category_provenance is None:
            # Explicit category was provided
            failure_category_provenance = "EXPLICIT"
        else:
            failure_category_provenance = failure_category_provenance or "UNKNOWN"
        
        trace = ExecutionTrace(
            run_id=self.run_id,
            task_id=task_id,
            invocation_id=invocation_id,

            coordinator_id=self._coordinator_id,
            model_id=self._model_ids.get(task_id),
            provider_id=self._provider_ids.get(task_id),
            execution_mode=execution_mode,
            reservation_id=self._reservation_ids.get(task_id),
            started_at=started_at,
            completed_at=completed_at,
            duration_s=duration_s,
            outcome=outcome,
            failure_category=failure_category,
            failure_category_provenance=failure_category_provenance,
            error_message=error_message,
            error_type=error_type,
            failure_stage=failure_stage,
            usage_provenance=usage_provenance,
            token_usage=token_usage,
            retry_events=retry_events,
            fallback_events=fallback_events,
            **kwargs
        )
        self.trace_store.record(trace)
    
    def set_model_identity(self, task_id: str, model_id: str | None = None,
                           provider_id: str | None = None) -> None:
        """Set model identity for trace recording."""
        if model_id:
            self._model_ids[task_id] = model_id
        if provider_id:
            self._provider_ids[task_id] = provider_id
    
    def _get_or_create_invocation_id(self, task_id: str) -> str:
        """Get or create invocation ID for a task.
        
        Thread-safe. Uses UUID for uniqueness across restarts.
        Same task gets the same ID until the task is reset.
        """
        with self._invocation_id_lock:
            if task_id not in self._invocation_ids:
                self._invocation_ids[task_id] = str(uuid.uuid4())[:12]
            return self._invocation_ids[task_id]
    
    def _clear_invocation_id(self, task_id: str) -> None:
        """Clear invocation ID for a task (e.g., after task completion)."""
        with self._invocation_id_lock:
            self._invocation_ids.pop(task_id, None)
    
    def _classify_failure_category(self, 
                                   explicit_category: str | None = None,
                                   error_code: str | None = None,
                                   error_message: str | None = None,
                                   failure_stage: str | None = None) -> tuple:
        """Classify failure with provenance.
        
        Returns (category, provenance) tuple.
        """
        # Explicit category always wins
        if explicit_category:
            return explicit_category, "EXPLICIT"
        
        # Check for documented, structured error codes
        if error_code:
            code = error_code.upper()
            if "PROVIDER" in code or "PROXY" in code:
                return "PROVIDER", "INFERRED"
            elif "MODEL" in code:
                return "MODEL", "INFERRED"
            elif "TOOL" in code:
                return "TOOL", "INFERRED"
            elif "ENV" in code or "ENVIRONMENT" in code:
                return "ENVIRONMENT", "INFERRED"
            elif "HOOK" in code:
                return "HOOK", "INFERRED"
            elif "SCHEDULER" in code:
                return "SCHEDULER", "INFERRED"
            elif "QUOTA" in code:
                return "QUOTA", "INFERRED"
            elif "QUALITY" in code:
                return "TASK_QUALITY", "INFERRED"
        
        # No reliable classification evidence
        return "UNKNOWN", "UNKNOWN"
    
    def _handle_unknown_outcome(self, task_id: str, reason: str, 
                                  evidence: dict | None = None) -> None:
        """Handle unknown outcome: mark reservation, set state, record attempt."""
        reservation_id = self._reservation_ids.get(task_id)
        if reservation_id:
            self.reservation_api.mark_unknown_outcome(reservation_id)
        self._set_state(task_id, LifecycleState.UNKNOWN_OUTCOME)
        self._record_attempt(task_id, {
            "type": "unknown_outcome",
            "reason": reason,
            "evidence": evidence or {},
            "timestamp": datetime.now(UTC).isoformat()
        })
    
    def prepare_task(self, task: TaskContract) -> None:
        """Prepare task for execution. Sets state to READY."""
        self._check_and_set_state(task.task_id, LifecycleState.PENDING, LifecycleState.READY)
        self._task_results[task.task_id] = TaskResult(
            task_id=task.task_id,
            parent_request_id=task.parent_request_id,
            state=TaskState.PENDING
        )
    
    def request_reservation(self, task: TaskContract, 
                           quota_identity: str,
                           model_id: str,
                           run_id: str) -> str:
        """Request a reservation for the task.
        
        Returns reservation_id on success.
        Raises LifecycleError on rejection.
        """
        self._check_and_set_state(task.task_id, LifecycleState.READY, LifecycleState.RESERVATION_PENDING)
        
        try:
            result = self.reservation_api.create_reservation(
                quota_identity=quota_identity,
                run_id=run_id,
                model_id=model_id
            )
            reservation_id = result.get("reservation_id")
            if not reservation_id:
                raise LifecycleError("Reservation API did not return reservation_id")
            
            self._reservation_ids[task.task_id] = reservation_id
            self._set_state(task.task_id, LifecycleState.RESERVED)
            return reservation_id
        except Exception as e:  # noqa: BLE001 - any reservation failure must finalize safely
            self._set_state(task.task_id, LifecycleState.FINALIZED)
            self._record_attempt(task.task_id, {
                "type": "reservation_failed",
                "error": str(e),
                "timestamp": datetime.now(UTC).isoformat()
            })
            # Record trace for reservation failure with proper classification
            error_code = getattr(e, 'code', None) or type(e).__name__
            failure_category, provenance = self._classify_failure_category(
                explicit_category=None,
                error_code=error_code,
                error_message=str(e),
                failure_stage="reservation",
            )
            self._record_trace(
                task.task_id,
                outcome="RESERVATION_FAILED",
                failure_category=failure_category,
                failure_category_provenance=provenance,
                error_message=str(e),
                error_type=type(e).__name__,
                error_code=error_code,
                failure_stage="reservation",
            )
            raise LifecycleError(f"Reservation failed for task {task.task_id}: {e}")
    
    def start_execution(self, task: TaskContract) -> None:
        """Start task execution with adapter confirmation.
        
        Requires RESERVED state.
        Calls adapter.invoke() then adapter.confirm_start().
        Only transitions to EXECUTION_STARTED if confirmation is CONFIRMED.
        
        Exception safety:
        - invoke() returning REJECTED_BEFORE_START: release reservation, EXECUTION_FAILED
        - invoke() raising DefinitivePreDispatchError: release reservation, EXECUTION_FAILED
        - invoke() raising any other exception: mark UNKNOWN_OUTCOME
        - confirm_start() raising: treat as AMBIGUOUS, mark UNKNOWN_OUTCOME
        - confirm_start() returning REJECTED: release reservation, EXECUTION_FAILED
        - confirm_start() returning AMBIGUOUS: mark UNKNOWN_OUTCOME
        
        Invocation ID lifecycle:
        - Created at start of invocation.
        - Cleared after trace recording on all failure paths.
        - Retained on CONFIRMED path for complete_execution() to clear later.
        
        Concurrency:
        - The per-task reentrant lock is held across the ENTIRE method body,
          including adapter.invoke(). This guarantees that two concurrent
          callers can never both dispatch the same Attempt: the second caller
          blocks until the first completes, then sees the state is no longer
          RESERVED and raises LifecycleError.
        """
        lock = self._get_task_lock(task.task_id)
        with lock:
            # Initial check that state is RESERVED (don't transition yet)
            current = self._task_states.get(task.task_id, LifecycleState.PENDING)
            if current != LifecycleState.RESERVED:
                raise LifecycleError(
                    f"Cannot start execution for task {task.task_id}: "
                    f"state is {current}, expected RESERVED"
                )
            
            reservation_id = self._reservation_ids.get(task.task_id)
            
            # Durable execution idempotency: atomically claim dispatch so that
            # a repeated request (even across coordinator instances or process
            # restarts) never re-dispatches an already-dispatched side effect.
            if reservation_id:
                try:
                    claim = self.reservation_api.claim_dispatch(reservation_id)
                except ValueError as e:
                    # Terminal or UNKNOWN_OUTCOME state: cannot dispatch.
                    raise LifecycleError(
                        f"Cannot start execution for task {task.task_id}: "
                        f"reservation dispatch claim failed: {e}"
                    )
                if claim is not None and claim.get("already_dispatched"):
                    raise LifecycleError(
                        f"Cannot start execution for task {task.task_id}: "
                        f"reservation {reservation_id} was already dispatched "
                        f"at {claim.get('dispatched_at')}"
                    )
            
            # Create invocation ID when actual invocation begins
            self._get_or_create_invocation_id(task.task_id)
            
            # Call adapter to start invocation with exception handling
            try:
                invocation_result = self.execution_adapter.invoke(task, reservation_id or "")
            except DefinitivePreDispatchError as e:
                # Typed definitive pre-dispatch failure: release reservation
                if reservation_id:
                    self.reservation_api.release_reservation(reservation_id)
                    self.reservation_api.clear_dispatch(reservation_id)
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.EXECUTION_FAILED)
                self._record_attempt(task.task_id, {
                    "type": "pre_dispatch_rejected",
                    "error": e.reason,
                    "evidence": e.evidence,
                    "timestamp": datetime.now(UTC).isoformat()
                })
                # Record trace for definitive pre-dispatch rejection
                self._record_trace(
                    task.task_id,
                    outcome="PRE_DISPATCH_REJECTED",
                    failure_category="SCHEDULER",
                    failure_category_provenance="EXPLICIT",
                    error_message=e.reason,
                    error_type="DefinitivePreDispatchError",
                    failure_stage="pre_dispatch",
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
                return
            except Exception as e:  # noqa: BLE001 - unexpected: treat as potentially dispatched (UNKNOWN)
                # Unexpected exception: treat as potentially dispatched
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.UNKNOWN_OUTCOME)
                self._handle_unknown_outcome(
                    task.task_id,
                    f"Unexpected exception during invoke(): {e}",
                    {"error_type": type(e).__name__, "error": str(e)}
                )
                # Record trace for ambiguous outcome
                self._record_trace(
                    task.task_id,
                    outcome="UNKNOWN",
                    failure_category="UNKNOWN",
                    failure_category_provenance="UNKNOWN",
                    error_message=str(e),
                    error_type=type(e).__name__,
                    failure_stage="invoke",
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
                return
            
            # Check for rejection before start
            if invocation_result.outcome == InvocationOutcome.REJECTED_BEFORE_START:
                # Definitive rejection: release reservation, do not start
                if reservation_id:
                    self.reservation_api.release_reservation(reservation_id)
                    self.reservation_api.clear_dispatch(reservation_id)
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.EXECUTION_FAILED)
                self._record_attempt(task.task_id, {
                    "type": "rejected_before_start",
                    "error": invocation_result.error_message,
                    "timestamp": datetime.now(UTC).isoformat()
                })
                # Record trace for definitive pre-dispatch rejection
                category = invocation_result.failure_category.value if invocation_result.failure_category else "UNKNOWN"
                provenance = "EXPLICIT" if invocation_result.failure_category else "UNKNOWN"
                self._record_trace(
                    task.task_id,
                    outcome="REJECTED_BEFORE_START",
                    failure_category=category,
                    failure_category_provenance=provenance,
                    error_message=invocation_result.error_message,
                    failure_stage="pre_dispatch",
                    started_at=invocation_result.started_at,
                    completed_at=invocation_result.completed_at,
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
                return
            
            # Call adapter to confirm start with exception handling
            try:
                confirmation = self.execution_adapter.confirm_start(task.task_id)
            except Exception:  # noqa: BLE001 - confirm_start raised: treat as AMBIGUOUS/UNKNOWN
                # confirm_start() raised: treat as AMBIGUOUS
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.UNKNOWN_OUTCOME)
                self._handle_unknown_outcome(
                    task.task_id,
                    "confirm_start() raised exception",
                    {"exception_type": "unknown"}
                )
                # Record trace for ambiguous outcome
                self._record_trace(
                    task.task_id,
                    outcome="UNKNOWN",
                    failure_category="UNKNOWN",
                    failure_category_provenance="UNKNOWN",
                    failure_stage="confirm_start",
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
                return
            
            if confirmation == ConfirmationResult.CONFIRMED:
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.EXECUTION_STARTED)
                self._invocation_started[task.task_id] = True
                self._start_evidence[task.task_id] = {
                    "confirmed_at": datetime.now(UTC).isoformat(),
                    "evidence": invocation_result.evidence
                }
                # Do NOT clear invocation ID - complete_execution() will clear it later
            elif confirmation == ConfirmationResult.REJECTED:
                # Definitive rejection: release reservation
                if reservation_id:
                    self.reservation_api.release_reservation(reservation_id)
                    self.reservation_api.clear_dispatch(reservation_id)
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.EXECUTION_FAILED)
                self._record_attempt(task.task_id, {
                    "type": "start_rejected",
                    "error": invocation_result.error_message,
                    "timestamp": datetime.now(UTC).isoformat()
                })
                # Record trace for definitive rejection
                self._record_trace(
                    task.task_id,
                    outcome="REJECTED",
                    failure_category="SCHEDULER",
                    failure_category_provenance="EXPLICIT",
                    error_message=invocation_result.error_message,
                    failure_stage="confirm_start",
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
            elif confirmation == ConfirmationResult.AMBIGUOUS:
                # Ambiguous: mark unknown outcome, do not release
                self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.UNKNOWN_OUTCOME)
                self._handle_unknown_outcome(
                    task.task_id,
                    "confirm_start() returned AMBIGUOUS",
                    invocation_result.evidence
                )
                # Record trace for ambiguous outcome
                self._record_trace(
                    task.task_id,
                    outcome="UNKNOWN",
                    failure_category="UNKNOWN",
                    failure_category_provenance="UNKNOWN",
                    failure_stage="confirm_start",
                )
                # Clear invocation ID after trace recording
                self._clear_invocation_id(task.task_id)
    
    def complete_execution(self, task: TaskContract, result: InvocationResult) -> None:
        """Complete task execution with result.
        
        Requires EXECUTION_STARTED state.
        
        Invocation ID lifecycle:
        - COMPLETED_SUCCESSFULLY: ID is retained for acceptance evaluation trace.
        - FAILED/UNKNOWN: ID is cleared after trace recording (no acceptance follows).
        """
        self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED, LifecycleState.EXECUTION_STARTED)
        
        reservation_id = self._reservation_ids.get(task.task_id)
        
        if result.outcome == InvocationOutcome.COMPLETED_SUCCESSFULLY:
            if reservation_id:
                try:
                    self.reservation_api.consume_reservation(reservation_id)
                except (sqlite3.Error, ValueError):
                    self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED,
                                              LifecycleState.UNKNOWN_OUTCOME)
                    self._clear_invocation_id(task.task_id)
                    self.reservation_api.mark_unknown_outcome(reservation_id)
                    return
            self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED, LifecycleState.EXECUTION_SUCCEEDED)
            # Record trace for successful completion
            self._record_trace(
                task.task_id,
                outcome="COMPLETED_SUCCESSFULLY",
                started_at=result.started_at,
                completed_at=result.completed_at,
                usage_provenance="UNKNOWN",  # Never infer - must be explicitly set
                token_usage=None,
                execution_mode=getattr(result, 'execution_mode', None),
                invocation_id=getattr(result, 'invocation_id', None),
            )
            # Do NOT clear invocation ID here - acceptance evaluation may record a trace
            # belonging to this invocation. ID will be cleared in evaluate_acceptance().
        elif result.outcome == InvocationOutcome.FAILED:
            if reservation_id:
                if result.evidence.get("managed_receipt") and result.evidence.get("http_status") in (500, 503):
                    try:
                        settled = self.reservation_api.consume_reservation(reservation_id)
                        if not settled or settled.get("status") != "CONSUMED":
                            raise ValueError("Missing settlement")
                    except (sqlite3.Error, ValueError):
                        self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED,
                                                  LifecycleState.UNKNOWN_OUTCOME)
                        self._clear_invocation_id(task.task_id)
                        self.reservation_api.mark_unknown_outcome(reservation_id)
                        return
                else:
                    self.reservation_api.mark_unknown_outcome(reservation_id)
            self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED, LifecycleState.EXECUTION_FAILED)
            # Record trace for failure
            category = result.failure_category.value if result.failure_category else None
            provenance = "EXPLICIT" if result.failure_category else None
            self._record_trace(
                task.task_id,
                outcome="FAILED",
                failure_category=category,
                failure_category_provenance=provenance,
                error_message=result.error_message,
                failure_stage="execution",
                started_at=result.started_at,
                completed_at=result.completed_at,
                invocation_id=getattr(result, 'invocation_id', None),
            )
            # Clear invocation ID - no acceptance follows
            self._clear_invocation_id(task.task_id)
        elif result.outcome == InvocationOutcome.UNKNOWN:
            self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_STARTED, LifecycleState.UNKNOWN_OUTCOME)
            if reservation_id:
                self.reservation_api.mark_unknown_outcome(reservation_id)
            # Record trace for unknown outcome
            self._record_trace(
                task.task_id,
                outcome="UNKNOWN",
                failure_category="UNKNOWN",
                failure_category_provenance="UNKNOWN",
                failure_stage="execution",
                started_at=result.started_at,
                completed_at=result.completed_at,
                invocation_id=getattr(result, 'invocation_id', None),
            )
            # Clear invocation ID - no acceptance follows
            self._clear_invocation_id(task.task_id)
        else:
            raise LifecycleError(f"Unexpected outcome: {result.outcome}")
    
    def evaluate_acceptance(self, task: TaskContract, 
                           criterion_results: list) -> AcceptanceEvaluationResult:
        """Evaluate acceptance criteria.
        
        Requires EXECUTION_SUCCEEDED state.

        The authoritative TaskResult owned by this Lifecycle is evaluated and
        transitioned. The Lifecycle reaches FINALIZED only when the TaskResult
        transition to SUCCEEDED genuinely succeeds (a valid, task-matching
        acceptance evaluation). Otherwise it transitions to ACCEPTANCE_REJECTED
        and the TaskResult is FAILED.

        Invocation ID lifecycle:
        - Clears invocation ID after recording the final trace (success or rejection).
        """
        self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_SUCCEEDED, LifecycleState.EXECUTION_SUCCEEDED)
        
        task_result = self._task_results.get(task.task_id)
        if task_result is None:
            raise LifecycleError(f"No TaskResult for task {task.task_id}")
        
        # Record the criterion results on the authoritative TaskResult, then
        # evaluate acceptance and transition it. The transition returns True
        # only when acceptance genuinely passed with a valid, task-matching
        # evaluation.
        task_result.criterion_results = list(criterion_results)
        transitioned = task_result.evaluate_and_transition_to_success(task.acceptance_criteria)
        evaluation = task_result.acceptance_evaluation
        
        if transitioned and evaluation is not None and evaluation.success and evaluation.is_valid():
            # FINALIZED only when the TaskResult transition to SUCCEEDED succeeded.
            self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_SUCCEEDED, LifecycleState.FINALIZED)
            # Clear invocation ID after final success trace
            self._clear_invocation_id(task.task_id)
        else:
            self._check_and_set_state(task.task_id, LifecycleState.EXECUTION_SUCCEEDED, LifecycleState.ACCEPTANCE_REJECTED)
            if task_result.state != TaskState.FAILED:
                task_result.state = TaskState.FAILED
            # Record trace for acceptance rejection with explicit invocation ID
            invocation_id = self._invocation_ids.get(task.task_id)
            self._record_trace(
                task.task_id,
                outcome="ACCEPTANCE_REJECTED",
                failure_category="TASK_QUALITY",
                failure_category_provenance="EXPLICIT",
                failure_stage="acceptance",
                error_message="Acceptance criteria not met",
                invocation_id=invocation_id,
            )
            # Clear invocation ID after final rejection trace
            self._clear_invocation_id(task.task_id)
        
        if evaluation is None:
            raise LifecycleError("Acceptance evaluation was not produced")
        return evaluation
    
    def release_reservation_before_start(self, task: TaskContract) -> None:
        """Release reservation before invocation starts.
        
        Requires RESERVED state and no invocation started.
        """
        self._check_and_set_state(task.task_id, LifecycleState.RESERVED, LifecycleState.FINALIZED)
        
        reservation_id = self._reservation_ids.get(task.task_id)
        if reservation_id:
            self.reservation_api.release_reservation(reservation_id)
    
    def adopt_reservation(self, task: TaskContract, reservation_id: str) -> None:
        """Adopt an externally-created reservation for this task.

        Transitions READY -> RESERVED and stores the reservation_id. This is the
        public alternative to directly mutating the Lifecycle's private state;
        the authoritative TaskResult created by prepare_task() is preserved.

        Requires READY state.
        """
        self._check_and_set_state(task.task_id, LifecycleState.READY, LifecycleState.RESERVED)
        self._reservation_ids[task.task_id] = reservation_id
    
    def get_task_state(self, task_id: str) -> LifecycleState:
        """Get current lifecycle state for a task."""
        return self._get_state(task_id)
    
    def get_task_result(self, task_id: str) -> TaskResult | None:
        """Get task result."""
        return self._task_results.get(task_id)
    
    def get_attempts(self, task_id: str) -> list[dict]:
        """Get all attempts recorded for a task."""
        return self._attempts.get(task_id, [])
    
    def get_start_evidence(self, task_id: str) -> dict | None:
        """Get evidence of confirmed start."""
        return self._start_evidence.get(task_id)
