"""Task and Parent Request state machines.

Deterministic state transitions with validation.
"""

from enum import Enum
from typing import Optional


class TaskState(str, Enum):
    """Task lifecycle states."""
    PENDING = "PENDING"
    READY = "READY"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"


class ParentState(str, Enum):
    """Parent request lifecycle states."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    PARTIALLY_SUCCEEDED = "PARTIALLY_SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TerminationReason(str, Enum):
    """Reason for task/parent termination."""
    USER_CANCELLED = "USER_CANCELLED"
    TIMEOUT = "TIMEOUT"
    EXECUTION_FAILURE = "EXECUTION_FAILURE"
    DEPENDENCY_BLOCKED = "DEPENDENCY_BLOCKED"


# Legal transitions
TASK_TRANSITIONS = {
    TaskState.PENDING: [TaskState.READY, TaskState.BLOCKED, TaskState.CANCELLED],
    TaskState.READY: [TaskState.RUNNING, TaskState.CANCELLED],
    TaskState.RUNNING: [TaskState.SUCCEEDED, TaskState.FAILED, TaskState.CANCELLED],
    TaskState.SUCCEEDED: [],  # terminal
    TaskState.FAILED: [],     # terminal
    TaskState.BLOCKED: [],    # terminal
    TaskState.CANCELLED: [],  # terminal
}

PARENT_TRANSITIONS = {
    ParentState.PENDING: [ParentState.RUNNING, ParentState.CANCELLED],
    ParentState.RUNNING: [ParentState.SUCCEEDED, ParentState.PARTIALLY_SUCCEEDED,
                          ParentState.FAILED, ParentState.CANCELLED],
    ParentState.SUCCEEDED: [],  # terminal
    ParentState.PARTIALLY_SUCCEEDED: [],  # terminal
    ParentState.FAILED: [],     # terminal
    ParentState.CANCELLED: [],  # terminal
}


class InvalidTransitionError(Exception):
    """Raised when an illegal state transition is attempted."""
    def __init__(self, current: str, target: str):
        self.current = current
        self.target = target
        super().__init__(f"illegal transition: {current} -> {target}")


class TaskStateMachine:
    """Task state machine with validated transitions."""

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.state = TaskState.PENDING
        self.termination_reason: Optional[TerminationReason] = None
        self.terminated_at: Optional[str] = None

    def transition(self, target: TaskState,
                   termination_reason: Optional[TerminationReason] = None,
                   terminated_at: Optional[str] = None) -> TaskState:
        """Transition to a new state. Raises InvalidTransitionError if illegal."""
        if target not in TASK_TRANSITIONS[self.state]:
            raise InvalidTransitionError(self.state.value, target.value)
        self.state = target
        if target in (TaskState.FAILED, TaskState.BLOCKED, TaskState.CANCELLED):
            self.termination_reason = termination_reason
            self.terminated_at = terminated_at
        return self.state

    def is_terminal(self) -> bool:
        """Check if the task is in a terminal state."""
        return len(TASK_TRANSITIONS[self.state]) == 0


class ParentStateMachine:
    """Parent request state machine with validated transitions."""

    def __init__(self, parent_request_id: str):
        self.parent_request_id = parent_request_id
        self.state = ParentState.PENDING
        self.termination_reason: Optional[TerminationReason] = None
        self.terminated_at: Optional[str] = None

    def transition(self, target: ParentState,
                   termination_reason: Optional[TerminationReason] = None,
                   terminated_at: Optional[str] = None) -> ParentState:
        """Transition to a new state. Raises InvalidTransitionError if illegal."""
        if target not in PARENT_TRANSITIONS[self.state]:
            raise InvalidTransitionError(self.state.value, target.value)
        self.state = target
        if target in (ParentState.FAILED, ParentState.CANCELLED):
            self.termination_reason = termination_reason
            self.terminated_at = terminated_at
        return self.state

    def is_terminal(self) -> bool:
        """Check if the parent is in a terminal state."""
        return len(PARENT_TRANSITIONS[self.state]) == 0
