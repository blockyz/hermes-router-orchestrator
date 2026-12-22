"""Deterministic Orchestration Core.

Provides task decomposition structures, DAG validation, deterministic task
readiness, state transitions, acceptance criteria, invocation records,
accounting semantics, and parent-result aggregation.

This module is isolated from the Routing Core. It does not duplicate or
bypass routing, ranking, quota, capability-selection, reservation, or
grant logic.
"""

from .contracts import (
    ParentRequest, TaskContract, AcceptanceCriterion, CriterionResult,
    Artifact, ExecutionStrategy, ExecutionMode, VerificationType, VerificationOutcome,
    CompletionPolicy
)
from .dag import validate_dag, get_ready_tasks, topological_order, DAGValidationError, normalize_artifact_path, ARTIFACT_ROOT
from .states import (
    TaskState, ParentState, TaskStateMachine, ParentStateMachine,
    TerminationReason, InvalidTransitionError
)
from .results import (
    InvocationRecord, TaskResult, ParentResult, aggregate_parent_result,
    FailureCategory, FailureEvidence, ClassificationResult, classify_failure,
    InvocationStatus
)
from .accounting import TokenUsage, AccountingStatus, AccountableTotal, AccountingValidationError
from .acceptance import evaluate_acceptance, AcceptanceEvaluationResult, AcceptanceValidationError
from .lifecycle import (
    ExecutionLifecycleCoordinator, ExecutionAdapter, ReservationAPI,
    InvocationResult, InvocationOutcome, LifecycleState, LifecycleError,
    ConfirmationResult, DefinitivePreDispatchError
)
from .integration import (
    ExecutionIntegrationCoordinator, SchedulerAdapter, SchedulerReservationAPI,
    IntegrationContext, IntegrationError
)
from .trace import ExecutionTrace, ExecutionTraceStore, UsageProvenance

__all__ = [
    # Contracts
    "ParentRequest", "TaskContract", "AcceptanceCriterion", "CriterionResult",
    "Artifact", "ExecutionStrategy", "ExecutionMode", "VerificationType", "VerificationOutcome",
    # DAG
    "validate_dag", "get_ready_tasks", "topological_order", "DAGValidationError",
    # States
    "TaskState", "ParentState", "TaskStateMachine", "ParentStateMachine",
    "TerminationReason", "InvalidTransitionError",
    # Results
    "InvocationRecord", "TaskResult", "ParentResult", "aggregate_parent_result",
    "FailureCategory", "FailureEvidence", "ClassificationResult", "classify_failure",
    "InvocationStatus",
    # Accounting
    "TokenUsage", "AccountingStatus", "AccountableTotal", "AccountingValidationError",
    # Acceptance
    "evaluate_acceptance", "AcceptanceEvaluationResult", "AcceptanceValidationError",
    # Lifecycle
    "ExecutionLifecycleCoordinator", "ExecutionAdapter", "ReservationAPI",
    "InvocationResult", "InvocationOutcome", "LifecycleState", "LifecycleError",
    "ConfirmationResult", "DefinitivePreDispatchError",
    # Integration
    "ExecutionIntegrationCoordinator", "SchedulerAdapter", "SchedulerReservationAPI",
    "IntegrationContext", "IntegrationError",
    # Trace
    "ExecutionTrace", "ExecutionTraceStore", "UsageProvenance",
]
