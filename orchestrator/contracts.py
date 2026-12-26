"""Task Contract and Parent Request data structures.

Strongly validated, versioned data structures for orchestration.
"""

from dataclasses import dataclass, field
from enum import Enum


class ExecutionStrategy(str, Enum):
    """Parent-level orchestration strategy."""
    SINGLE = "SINGLE"
    SEQUENTIAL = "SEQUENTIAL"
    PARALLEL = "PARALLEL"
    HYBRID = "HYBRID"


class ExecutionMode(str, Enum):
    """Per-task execution mode requirement."""
    ONE_SHOT = "ONE_SHOT"
    AGENTIC = "AGENTIC"
    ANY = "ANY"


class VerificationType(str, Enum):
    """How an acceptance criterion is verified."""
    AUTO = "AUTO"
    MANUAL = "MANUAL"
    HYBRID = "HYBRID"


class VerificationOutcome(str, Enum):
    """Result of criterion verification."""
    PENDING = "PENDING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


@dataclass
class AcceptanceCriterion:
    """Immutable definition of an acceptance criterion."""
    criterion_id: str
    description: str
    verification_type: VerificationType
    expected_result: str | dict | list | None = None
    mandatory: bool = True


@dataclass
class CriterionResult:
    """Execution result for an acceptance criterion."""
    criterion_id: str
    verification_outcome: VerificationOutcome
    actual_result: str | dict | list | None = None
    verification_provenance: str = ""
    verified_at: str | None = None


@dataclass
class Artifact:
    """Output artifact declaration."""
    artifact_id: str = ""
    path: str = ""
    artifact_type: str = "file"


@dataclass
class TaskContract:
    """Task contract definition."""
    contract_version: str = "1.0"
    task_id: str = ""
    parent_request_id: str = ""
    objective: str = ""
    required_capability: str = ""
    task_class: str = ""
    execution_mode_requirement: ExecutionMode = ExecutionMode.ANY
    acceptance_criteria: list[AcceptanceCriterion] = field(default_factory=list)
    # Optional fields
    dependencies: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    constraints: dict | None = None
    expected_artifacts: list[Artifact] = field(default_factory=list)
    verification: str = ""
    fallback_policy: str | None = None
    priority: int = 5
    required: bool = True

    def validate(self) -> list[str]:
        """Validate the task contract. Returns list of errors."""
        errors = []
        if not self.task_id:
            errors.append("task_id is required")
        if not self.parent_request_id:
            errors.append("parent_request_id is required")
        if not self.objective:
            errors.append("objective is required")
        if not self.required_capability:
            errors.append("required_capability is required")
        if not self.task_class:
            errors.append("task_class is required")
        if not 1 <= self.priority <= 10:
            errors.append(f"priority must be 1-10, got {self.priority}")
        return errors


@dataclass
class ResourceConstraints:
    """Parent-level resource constraints (cooperative limits between calls)."""
    max_duration_s: float | None = None
    max_total_tokens: int | None = None
    max_concurrent_children: int | None = None


class CompletionPolicy(str, Enum):
    """Parent completion policy."""
    ALL_REQUIRED = "ALL_REQUIRED"


@dataclass
class ParentRequest:
    """Parent request definition."""
    contract_version: str = "1.0"
    parent_request_id: str = ""
    objective: str = ""
    execution_strategy: ExecutionStrategy = ExecutionStrategy.SINGLE
    tasks: list[TaskContract] = field(default_factory=list)
    parent_completion_policy: CompletionPolicy = CompletionPolicy.ALL_REQUIRED
    resource_constraints: ResourceConstraints = field(default_factory=ResourceConstraints)
    created_at: str | None = None
    expected_joined: str | None = None

    def __post_init__(self):
        # Validate policy value
        if isinstance(self.parent_completion_policy, str):
            try:
                self.parent_completion_policy = CompletionPolicy(self.parent_completion_policy)
            except ValueError:
                raise ValueError(
                    f"Invalid parent_completion_policy: {self.parent_completion_policy}. "
                    f"Must be one of: {[p.value for p in CompletionPolicy]}"
                )

    def validate(self) -> list[str]:
        """Validate the parent request. Returns list of errors."""
        errors = []
        if not self.parent_request_id:
            errors.append("parent_request_id is required")
        if not self.objective:
            errors.append("objective is required")
        if not self.tasks:
            errors.append("tasks is required")
        # Validate all task contracts
        for task in self.tasks:
            task_errors = task.validate()
            for err in task_errors:
                errors.append(f"task {task.task_id}: {err}")
        return errors
