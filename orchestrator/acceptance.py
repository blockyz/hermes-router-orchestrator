"""Authoritative acceptance evaluation mechanism.

Single deterministic evaluation of acceptance criteria against task success.
Uses a module-level registry to prevent fabrication of successful evaluations.
Registry has bounded retention with explicit lifecycle management.
"""

from contextvars import ContextVar
from dataclasses import dataclass

from .contracts import AcceptanceCriterion, CriterionResult, VerificationOutcome

_request_scope = ContextVar("acceptance_scope", default="")

# Maximum number of registry entries before eviction
_MAX_REGISTRY_ENTRIES = 1000


class AcceptanceValidationError(Exception):
    """Raised when acceptance evaluation fails."""
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


# Module-level registry of valid evaluation results
# Only evaluate_acceptance() can register results here
_valid_evaluations: dict[str, "AcceptanceEvaluationResult"] = {}


@dataclass(frozen=True)
class AcceptanceEvaluationResult:
    """Result of acceptance criteria evaluation.

    This is a frozen dataclass - cannot be modified after creation.
    Only instances registered in _valid_evaluations are considered valid.
    """
    task_id: str
    success: bool
    errors: tuple[str, ...] = ()
    mandatory_passed: int = 0
    mandatory_failed: int = 0
    mandatory_pending: int = 0
    mandatory_skipped: int = 0
    optional_passed: int = 0
    optional_failed: int = 0
    optional_pending: int = 0
    optional_skipped: int = 0
    criterion_ids: frozenset[str] = frozenset()
    _registry_key: str | None = None

    def is_valid(self) -> bool:
        """Check if this evaluation was produced by the authoritative evaluator."""
        if self._registry_key is None:
            return False
        return _valid_evaluations.get(self._registry_key) is self


def _make_registry_key(task_id: str, criterion_ids: frozenset[str]) -> str:
    """Create a deterministic registry key."""
    sorted_ids = sorted(criterion_ids)
    return repr((_request_scope.get(), task_id, sorted_ids))


def evaluate_acceptance(
    task_id: str,
    criteria: list[AcceptanceCriterion],
    results: list[CriterionResult]
) -> AcceptanceEvaluationResult:
    """Evaluate acceptance criteria against task success.

    Rules:
    - Mandatory PASSED: Satisfied
    - Mandatory FAILED: Task cannot succeed
    - Mandatory PENDING: Task cannot succeed
    - Mandatory SKIPPED: Task cannot succeed
    - Optional FAILED: Does not independently fail Task
    - Optional PENDING: Does not independently fail Task
    - Optional SKIPPED: Does not independently fail Task
    - Missing results for mandatory criteria: Task cannot succeed
    - Duplicate or unknown criterion result IDs: Rejected
    """
    errors = []
    mandatory_passed = 0
    mandatory_failed = 0
    mandatory_pending = 0
    mandatory_skipped = 0
    optional_passed = 0
    optional_failed = 0
    optional_pending = 0
    optional_skipped = 0

    # Build map of criteria by ID
    criteria_map: dict[str, AcceptanceCriterion] = {}
    for crit in criteria:
        if crit.criterion_id in criteria_map:
            errors.append(f"duplicate criterion_id: {crit.criterion_id}")
        criteria_map[crit.criterion_id] = crit

    criterion_ids = frozenset(criteria_map.keys())

    # Build map of results by ID
    results_map: dict[str, CriterionResult] = {}
    for res in results:
        if res.criterion_id in results_map:
            errors.append(f"duplicate criterion_result_id: {res.criterion_id}")
        else:
            results_map[res.criterion_id] = res

    # Check for unknown criterion result IDs
    for res_id in results_map:
        if res_id not in criteria_map:
            errors.append(f"unknown criterion_result_id: {res_id}")

    # Evaluate each criterion
    for crit_id, crit in criteria_map.items():
        criterion_result = results_map.get(crit_id)

        if crit.mandatory:
            if criterion_result is None:
                errors.append(f"missing result for mandatory criterion: {crit_id}")
                mandatory_pending += 1
            elif criterion_result.verification_outcome == VerificationOutcome.PASSED:
                mandatory_passed += 1
            elif criterion_result.verification_outcome == VerificationOutcome.FAILED:
                errors.append(f"mandatory criterion FAILED: {crit_id}")
                mandatory_failed += 1
            elif criterion_result.verification_outcome == VerificationOutcome.PENDING:
                errors.append(f"mandatory criterion PENDING: {crit_id}")
                mandatory_pending += 1
            elif criterion_result.verification_outcome == VerificationOutcome.SKIPPED:
                errors.append(f"mandatory criterion SKIPPED: {crit_id}")
                mandatory_skipped += 1
        else:
            if criterion_result is None:
                optional_pending += 1
            elif criterion_result.verification_outcome == VerificationOutcome.PASSED:
                optional_passed += 1
            elif criterion_result.verification_outcome == VerificationOutcome.FAILED:
                optional_failed += 1
            elif criterion_result.verification_outcome == VerificationOutcome.PENDING:
                optional_pending += 1
            elif criterion_result.verification_outcome == VerificationOutcome.SKIPPED:
                optional_skipped += 1

    success = (
        mandatory_failed == 0 and
        mandatory_pending == 0 and
        mandatory_skipped == 0 and
        len(errors) == 0
    )

    # Create the evaluation result with registry key
    registry_key = _make_registry_key(task_id, criterion_ids)

    # Check for conflicting repeated evaluation
    if registry_key in _valid_evaluations:
        existing = _valid_evaluations[registry_key]
        if existing.success != success:
            # Conflicting evaluation - reject the new one
            errors.append(
                f"conflicting evaluation for task {task_id}: "
                f"existing={existing.success}, new={success}"
            )
            return AcceptanceEvaluationResult(
                task_id=task_id,
                success=False,
                errors=tuple(errors),
                mandatory_passed=mandatory_passed,
                mandatory_failed=mandatory_failed,
                mandatory_pending=mandatory_pending,
                mandatory_skipped=mandatory_skipped,
                optional_passed=optional_passed,
                optional_failed=optional_failed,
                optional_pending=optional_pending,
                optional_skipped=optional_skipped,
                criterion_ids=criterion_ids,
                _registry_key=registry_key,
            )

    evaluation = AcceptanceEvaluationResult(
        task_id=task_id,
        success=success,
        errors=tuple(errors),
        mandatory_passed=mandatory_passed,
        mandatory_failed=mandatory_failed,
        mandatory_pending=mandatory_pending,
        mandatory_skipped=mandatory_skipped,
        optional_passed=optional_passed,
        optional_failed=optional_failed,
        optional_pending=optional_pending,
        optional_skipped=optional_skipped,
        criterion_ids=criterion_ids,
        _registry_key=registry_key,
    )

    # Register in the valid evaluations registry with bounded retention
    _valid_evaluations[registry_key] = evaluation

    # Evict oldest entries if over limit
    while len(_valid_evaluations) > _MAX_REGISTRY_ENTRIES:
        # Remove first entry (oldest)
        oldest_key = next(iter(_valid_evaluations))
        del _valid_evaluations[oldest_key]

    return evaluation


def release_evaluation(task_id: str, criterion_ids: frozenset[str]):
    """Release a registry entry when authorization is no longer needed.

    Deterministic and idempotent.
    """
    registry_key = _make_registry_key(task_id, criterion_ids)
    _valid_evaluations.pop(registry_key, None)


def registry_size() -> int:
    """Return current registry size."""
    return len(_valid_evaluations)


def clear_valid_evaluations():
    """Clear the registry of valid evaluations. For testing only."""
    _valid_evaluations.clear()
