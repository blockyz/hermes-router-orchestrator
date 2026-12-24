"""Result envelopes, failure classification, and aggregation.

Task Result Envelope, InvocationRecord, and Parent Result aggregation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .acceptance import AcceptanceEvaluationResult, evaluate_acceptance
from .accounting import AccountableTotal, TokenUsage
from .contracts import AcceptanceCriterion, CriterionResult, ParentRequest
from .states import ParentState, TaskState, TerminationReason


class FailureCategory(str, Enum):
    """Failure classification categories."""
    PROVIDER = "PROVIDER"
    MODEL = "MODEL"
    TOOL = "TOOL"
    ENVIRONMENT = "ENVIRONMENT"
    HOOK = "HOOK"
    SCHEDULER = "SCHEDULER"
    QUOTA = "QUOTA"
    TASK_QUALITY = "TASK_QUALITY"
    UNKNOWN = "UNKNOWN"


class InvocationStatus(str, Enum):
    """Invocation status."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TaskResultError(Exception):
    """Raised when TaskResult invariant is violated."""


@dataclass
class FailureEvidence:
    """Structured failure evidence."""
    error_code: str | None = None
    error_message: str | None = None
    failure_stage: str | None = None
    timestamp: str | None = None
    invocation_id: str | None = None
    classification_provenance: str = ""


@dataclass
class ClassificationResult:
    """Result of failure classification."""
    category: FailureCategory
    evidence: FailureEvidence
    is_ambiguous: bool = False


def classify_failure(
    error_code: str | None,
    error_message: str | None = None,
    failure_stage: str | None = None,
    explicit_category: FailureCategory | None = None,
    classification_provenance: str = ""
) -> ClassificationResult:
    """Classify a failure based on explicit evidence.

    Rules:
    - Explicit caller-supplied category is used if valid
    - Ambiguous evidence produces UNKNOWN
    - No retry or fallback execution
    """
    if explicit_category is not None:
        return ClassificationResult(
            category=explicit_category,
            evidence=FailureEvidence(
                error_code=error_code,
                error_message=error_message,
                failure_stage=failure_stage,
                invocation_id=None,
                classification_provenance=classification_provenance or "explicit"
            ),
            is_ambiguous=False
        )

    category = FailureCategory.UNKNOWN
    is_ambiguous = True

    if error_code:
        code = error_code.upper()
        if "PROVIDER" in code or "PROXY" in code:
            category = FailureCategory.PROVIDER
            is_ambiguous = False
        elif "MODEL" in code:
            category = FailureCategory.MODEL
            is_ambiguous = False
        elif "TOOL" in code:
            category = FailureCategory.TOOL
            is_ambiguous = False
        elif "ENV" in code or "ENVIRONMENT" in code:
            category = FailureCategory.ENVIRONMENT
            is_ambiguous = False
        elif "HOOK" in code:
            category = FailureCategory.HOOK
            is_ambiguous = False
        elif "SCHEDULER" in code:
            category = FailureCategory.SCHEDULER
            is_ambiguous = False
        elif "QUOTA" in code:
            category = FailureCategory.QUOTA
            is_ambiguous = False
        elif "QUALITY" in code:
            category = FailureCategory.TASK_QUALITY
            is_ambiguous = False

    return ClassificationResult(
        category=category,
        evidence=FailureEvidence(
            error_code=error_code,
            error_message=error_message,
            failure_stage=failure_stage,
            classification_provenance=classification_provenance or "inferred"
        ),
        is_ambiguous=is_ambiguous
    )


@dataclass
class InvocationRecord:
    """Single model invocation record.

    A Task may have multiple invocations.
    """
    invocation_id: str = ""
    task_id: str = ""
    sequence: int = 1
    requested_model: str | None = None
    resolved_model: str | None = None
    provider: str | None = None
    physical_upstream_model: str | None = None
    execution_mode: str = "AGENTIC"
    started_at: str | None = None
    completed_at: str | None = None
    status: InvocationStatus = InvocationStatus.PENDING
    failure_category: FailureCategory | None = None
    failure_evidence: FailureEvidence | None = None
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    accounting_provenance: str = ""

    def duration_s(self) -> float | None:
        if self.started_at and self.completed_at:
            try:
                start = datetime.fromisoformat(self.started_at)
                end = datetime.fromisoformat(self.completed_at)
                return (end - start).total_seconds()
            except ValueError:
                return None
        return None


class TaskResult:
    """Task result envelope with enforced acceptance invariant.

    Cannot be set to SUCCEEDED without valid acceptance evaluation.
    """

    def __init__(self,
                 task_id: str = "",
                 parent_request_id: str = "",
                 state: TaskState = TaskState.PENDING,
                 termination_reason: TerminationReason | None = None,
                 requested_execution_mode: str = "",
                 executed_execution_mode: str = "",
                 result_summary: str = "",
                 criterion_results: list[CriterionResult] | None = None,
                 output_artifacts: list[str] | None = None,
                 failure_category: FailureCategory | None = None,
                 failure_evidence: FailureEvidence | None = None,
                 invocations: list[InvocationRecord] | None = None,
                 started_at: str | None = None,
                 completed_at: str | None = None,
                 terminated_at: str | None = None,
                 acceptance_evaluation: AcceptanceEvaluationResult | None = None):
        self.task_id = task_id
        self.parent_request_id = parent_request_id
        self._state = state
        self.termination_reason = termination_reason
        self.requested_execution_mode = requested_execution_mode
        self.executed_execution_mode = executed_execution_mode
        self.result_summary = result_summary
        self.criterion_results = criterion_results or []
        self.output_artifacts = output_artifacts or []
        self.failure_category = failure_category
        self.failure_evidence = failure_evidence
        self.invocations = invocations or []
        self.started_at = started_at
        self.completed_at = completed_at
        self.terminated_at = terminated_at
        self._acceptance_evaluation = acceptance_evaluation
        self._accepted_evaluation = False

        # If state is SUCCEEDED, we must have a valid acceptance evaluation
        if state == TaskState.SUCCEEDED:
            if not self._is_valid_evaluation(acceptance_evaluation):
                raise TaskResultError(
                    "TaskResult cannot be initialized as SUCCEEDED without valid acceptance evaluation"
                )
            self._accepted_evaluation = True

    def _is_valid_evaluation(self, evaluation: AcceptanceEvaluationResult | None) -> bool:
        """Check if evaluation is valid and matches this task."""
        if evaluation is None:
            return False
        if not evaluation.success:
            return False
        # Must be from authoritative evaluator
        if not evaluation.is_valid():
            return False
        # Must match this task
        return evaluation.task_id == self.task_id

    @property
    def state(self) -> TaskState:
        return self._state

    @state.setter
    def state(self, new_state: TaskState):
        # Cannot transition to SUCCEEDED without valid acceptance evaluation
        if new_state == TaskState.SUCCEEDED:
            if not self._is_valid_evaluation(self._acceptance_evaluation):
                raise TaskResultError(
                    "Cannot set TaskResult state to SUCCEEDED without valid acceptance evaluation"
                )
            self._accepted_evaluation = True
        self._state = new_state

    def evaluate_and_transition_to_success(
        self, criteria: list[AcceptanceCriterion]
    ) -> bool:
        """Evaluate acceptance criteria and transition to SUCCEEDED if all pass.

        Returns True if transition succeeded, False otherwise.
        """
        evaluation = evaluate_acceptance(
            self.task_id, criteria, self.criterion_results
        )
        self._acceptance_evaluation = evaluation

        if evaluation.success and self._is_valid_evaluation(evaluation):
            self._state = TaskState.SUCCEEDED
            self._accepted_evaluation = True
            return True
        return False

    @property
    def acceptance_evaluation(self) -> AcceptanceEvaluationResult | None:
        return self._acceptance_evaluation

    def account_total(self) -> AccountableTotal:
        total = AccountableTotal()
        for inv in self.invocations:
            total.add(inv.token_usage)
        return total


@dataclass
class ParentResult:
    """Parent request result envelope."""
    parent_request_id: str = ""
    state: ParentState = ParentState.PENDING
    termination_reason: TerminationReason | None = None
    objective: str = ""
    task_results: list[TaskResult] = field(default_factory=list)
    started_at: str | None = None
    completed_at: str | None = None

    def to_dict(self) -> dict:
        return {
            "parent_request_id": self.parent_request_id,
            "state": self.state.value,
            "termination_reason": self.termination_reason.value if self.termination_reason else None,
            "objective": self.objective,
            "task_results": [
                {
                    "task_id": tr.task_id,
                    "state": tr.state.value,
                    "termination_reason": tr.termination_reason.value if tr.termination_reason else None,
                    "result_summary": tr.result_summary,
                    "failure_category": tr.failure_category.value if tr.failure_category else None,
                }
                for tr in self.task_results
            ],
        }


def aggregate_parent_result(parent_request: ParentRequest,
                            task_results: list[TaskResult]) -> ParentState:
    """Determine parent request state from task results.

    Policy: ALL_REQUIRED
    - All required tasks must succeed for SUCCEEDED
    - Optional task failure does not independently prevent SUCCEEDED
    - PENDING/RUNNING required tasks keep Parent nonterminal
    - PARTIALLY_SUCCEEDED: at least one required task succeeded, but not all
    - All-cancelled remains distinct from failure
    - Empty Parent: PENDING if tasks exist but no results, FAILED if no tasks
    """

    if not task_results:
        # Empty parent - no results
        if not parent_request.tasks:
            return ParentState.FAILED
        return ParentState.PENDING  # Tasks not yet started

    task_states = {tr.task_id: tr.state for tr in task_results}
    {t.task_id: t for t in parent_request.tasks}

    # Check if any tasks are still nonterminal
    has_nonterminal = any(
        state in (TaskState.PENDING, TaskState.READY, TaskState.RUNNING)
        for state in task_states.values()
    )

    # If there are nonterminal tasks, parent is not yet terminal
    if has_nonterminal:
        return ParentState.RUNNING

    # All tasks are terminal - determine final state
    # Check for all-cancelled
    if all(state == TaskState.CANCELLED for state in task_states.values()):
        return ParentState.CANCELLED

    # Count required/optional outcomes
    required_succeeded = 0
    required_failed = 0
    optional_succeeded = 0
    optional_failed = 0

    for task in parent_request.tasks:
        state = task_states.get(task.task_id, TaskState.PENDING)
        if task.required:
            if state == TaskState.SUCCEEDED:
                required_succeeded += 1
            elif state in (TaskState.FAILED, TaskState.BLOCKED, TaskState.CANCELLED):
                required_failed += 1
        else:
            if state == TaskState.SUCCEEDED:
                optional_succeeded += 1
            elif state in (TaskState.FAILED, TaskState.BLOCKED, TaskState.CANCELLED):
                optional_failed += 1

    # Apply ALL_REQUIRED policy
    # Required task failure prevents SUCCEEDED
    # Optional success alone must NEVER produce PARTIALLY_SUCCEEDED
    if required_failed > 0:
        # PARTIALLY_SUCCEEDED requires at least one successful REQUIRED task
        if required_succeeded > 0:
            return ParentState.PARTIALLY_SUCCEEDED
        # No required task succeeded - FAILED (optional success doesn't matter)
        return ParentState.FAILED

    # All required tasks succeeded
    if required_succeeded > 0:
        return ParentState.SUCCEEDED

    # No required tasks - check optional
    if optional_succeeded > 0:
        return ParentState.PARTIALLY_SUCCEEDED if optional_failed > 0 else ParentState.SUCCEEDED

    return ParentState.FAILED
