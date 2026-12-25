"""Legacy route API: the Scheduler is the only selector. See recovery.py for fallback."""

from dataclasses import asdict, dataclass, field

try:
    from router.registry import (
        ADAPTER_AGENTIC,
        ADAPTER_MAIN,
        ADAPTER_ONE_SHOT,
        ROUTER_DB,
    )
    from router.scheduler import Scheduler
    from router.scheduler import TaskContract as ScheduleContract
except ImportError:
    from registry import ADAPTER_AGENTIC, ADAPTER_MAIN, ADAPTER_ONE_SHOT, ROUTER_DB  # type: ignore[no-redef]
    from scheduler import Scheduler  # type: ignore[no-redef]
    from scheduler import TaskContract as ScheduleContract  # type: ignore[no-redef]

# Output kinds
TEXT = "text"
FINDINGS = "findings"
PATCH = "patch"
DIFF = "diff"
APPLIED_CHANGE = "applied_change"

# Risk levels
LOW = "LOW"
MEDIUM = "MEDIUM"
HIGH = "HIGH"


@dataclass
class TaskContract:
    capability: str
    task_class: str = "coding"
    required_repository_access: bool = False
    required_tools: list = field(default_factory=list)
    side_effect_scope: str = "none"
    output_kind: str = TEXT
    risk_level: str = LOW
    context_budget: int = 4096
    acceptance_criteria: list = field(default_factory=list)
    allowed_execution_adapters: list = field(default_factory=list)

    def to_dict(self):
        return {
            "capability": self.capability,
            "required_repository_access": self.required_repository_access,
            "required_tools": self.required_tools,
            "side_effect_scope": self.side_effect_scope,
            "output_kind": self.output_kind,
            "risk_level": self.risk_level,
            "context_budget": self.context_budget,
            "acceptance_criteria": self.acceptance_criteria,
            "allowed_execution_adapters": self.allowed_execution_adapters,
        }


@dataclass
class RouterResult:
    run_id: str
    task_contract: TaskContract
    capability_group: str
    candidates: list = field(default_factory=list)
    selected_model: str | None = None
    selected_adapter: str | None = None
    selection_reason: str = ""
    excluded_models: list = field(default_factory=list)
    reserved_status: str = ""
    grant_id: str | None = None
    quota_identity: str | None = None
    quota_reservation_id: str | None = None
    final_route: str | None = None
    status: str = "NO_QUALIFIED_CANDIDATE"


def route(
    contract: TaskContract, run_id: str, grants: list | None = None
) -> RouterResult:
    """Compatibility view. Untrusted grant dictionaries cannot admit reserved routes."""
    data = asdict(contract)
    data["acceptance_criteria_structured"] = data.pop("acceptance_criteria")
    if not contract.allowed_execution_adapters:
        modes = [ADAPTER_AGENTIC]
        if contract.output_kind != APPLIED_CHANGE:
            modes.append(ADAPTER_ONE_SHOT)
        if contract.output_kind in (TEXT, FINDINGS):
            modes.append(ADAPTER_MAIN)
        data["allowed_execution_adapters"] = modes
    decision = Scheduler(ROUTER_DB).schedule(ScheduleContract(**data), run_id, "legacy")
    return RouterResult(
        run_id,
        contract,
        contract.capability,
        candidates=decision.candidates,
        selected_model=decision.selected_model,
        selected_adapter=decision.execution_mode if decision.selected_model else None,
        selection_reason=decision.selection_reason,
        excluded_models=decision.rejected,
        quota_identity=decision.quota_identity,
        final_route=decision.selected_model,
        status="QUALIFIED" if decision.selected_model else "NO_QUALIFIED_CANDIDATE",
    )
