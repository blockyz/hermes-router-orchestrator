"""Deterministic Orchestration Core.

Provides task decomposition structures, DAG validation, deterministic task
readiness, state transitions, acceptance criteria, invocation records,
accounting semantics, and parent-result aggregation.

This module is isolated from the Routing Core. It does not duplicate or
bypass routing, ranking, quota, capability-selection, reservation, or
grant logic.
"""

from .acceptance import (
    AcceptanceEvaluationResult,
    AcceptanceValidationError,
    evaluate_acceptance,
)
from .accounting import (
    AccountableTotal,
    AccountingStatus,
    AccountingValidationError,
    TokenUsage,
)
from .contracts import (
    AcceptanceCriterion,
    Artifact,
    CompletionPolicy,
    CriterionResult,
    ExecutionMode,
    ExecutionStrategy,
    ParentRequest,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from .dag import (
    ARTIFACT_ROOT,
    DAGValidationError,
    get_ready_tasks,
    normalize_artifact_path,
    topological_order,
    validate_dag,
)
from .integration import (
    ExecutionIntegrationCoordinator,
    IntegrationContext,
    IntegrationError,
    SchedulerAdapter,
    SchedulerReservationAPI,
)
from .lifecycle import (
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
from .results import (
    ClassificationResult,
    FailureCategory,
    FailureEvidence,
    InvocationRecord,
    InvocationStatus,
    ParentResult,
    TaskResult,
    aggregate_parent_result,
    classify_failure,
)
from .states import (
    InvalidTransitionError,
    ParentState,
    ParentStateMachine,
    TaskState,
    TaskStateMachine,
    TerminationReason,
)
from .trace import ExecutionTrace, ExecutionTraceStore, UsageProvenance

__all__ = [
    "ARTIFACT_ROOT",
    "AcceptanceCriterion",
    "AcceptanceEvaluationResult",
    "AcceptanceValidationError",
    "AccountableTotal",
    "AccountingStatus",
    "AccountingValidationError",
    "Artifact",
    "ClassificationResult",
    "CompletionPolicy",
    "ConfirmationResult",
    "CriterionResult",
    "DAGValidationError",
    "DefinitivePreDispatchError",
    "ExecutionAdapter",
    "ExecutionIntegrationCoordinator",
    "ExecutionLifecycleCoordinator",
    "ExecutionMode",
    "ExecutionStrategy",
    "ExecutionTrace",
    "ExecutionTraceStore",
    "FailureCategory",
    "FailureEvidence",
    "IntegrationContext",
    "IntegrationError",
    "InvalidTransitionError",
    "InvocationOutcome",
    "InvocationRecord",
    "InvocationResult",
    "InvocationStatus",
    "LifecycleError",
    "LifecycleState",
    "ParentRequest",
    "ParentResult",
    "ParentState",
    "ParentStateMachine",
    "ReservationAPI",
    "SchedulerAdapter",
    "SchedulerReservationAPI",
    "TaskContract",
    "TaskResult",
    "TaskState",
    "TaskStateMachine",
    "TerminationReason",
    "TokenUsage",
    "UsageProvenance",
    "VerificationOutcome",
    "VerificationType",
    "aggregate_parent_result",
    "classify_failure",
    "evaluate_acceptance",
    "get_ready_tasks",
    "normalize_artifact_path",
    "topological_order",
    "validate_dag",
]
