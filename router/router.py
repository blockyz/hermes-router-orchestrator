"""Deterministic Router for Phase 2.2B.

The Router makes the final eligibility decision:
1. Identify required Capability Group.
2. Match evidence for task class.
3. Filter incompatible Execution Adapters.
4. Filter UNVERIFIED, REJECTED, DISABLED, QUARANTINED candidates.
5. Evaluate Reserved policy.
6. Check availability and quota admission.
7. Rank eligible models using validated quality evidence.
8. Return ordered candidate list and exclusion reasons.

Deterministic and unit-testable without external LLM calls.
"""
import sqlite3
from dataclasses import dataclass, field

try:  # package-qualified context (repository root on sys.path)
    from router.registry import (
        ADAPTER_AGENTIC,
        ADAPTER_MAIN,
        ADAPTER_ONE_SHOT,
        COOLDOWN,
        DISABLED,
        NORMAL,
        PROVISIONAL,
        QUOTA_EXHAUSTED,
        REJECTED,
        RESERVED,
        ROUTER_DB,
        UNVERIFIED,
        VERIFIED,
    )
except ImportError:  # standalone context: router/ directory itself on sys.path  # type: ignore[no-redef]
    from registry import (  # type: ignore[no-redef]
        ADAPTER_AGENTIC,
        ADAPTER_MAIN,
        ADAPTER_ONE_SHOT,
        COOLDOWN,
        DISABLED,
        NORMAL,
        PROVISIONAL,
        QUOTA_EXHAUSTED,
        REJECTED,
        RESERVED,
        ROUTER_DB,
        UNVERIFIED,
        VERIFIED,
    )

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


def _rank_evidence(model_id: str, capability_group: str, task_class: str, adapter: str, conn: sqlite3.Connection) -> float:
    """Score a model's evidence for ranking. Higher is better."""
    row = conn.execute(
        """SELECT coding_score, debugging_score, architecture_score, review_score,
                  latency_s, sample_count, evidence_state
           FROM capability_evidence
           WHERE model_id=? AND capability_group=? AND task_class=? AND adapter=?""",
        (model_id, capability_group, task_class, adapter)).fetchone()
    if not row:
        return 0.0
    coding, debugging, arch, review, latency, samples, state = row
    score = 0.0
    if state == VERIFIED:
        score += 100
    elif state == PROVISIONAL:
        score += 50

    # Score from task-specific evidence
    task_score_map = {"coding": coding, "debugging": debugging,
                      "architecture": arch, "review": review, "consultation": None}
    task_score = task_score_map.get(task_class)
    if task_score:
        try:
            passed, total = task_score.split("/")
            score += (int(passed) / int(total)) * 50
        except (ValueError, AttributeError):
            pass

    # Prefer lower latency
    if latency:
        score += max(0, 10 - latency) * 2
    # Prefer more samples
    score += min(samples, 10)
    return score


def route(contract: TaskContract, run_id: str, grants: list | None = None) -> RouterResult:
    """Run the deterministic router.

    Args:
        contract: The task contract.
        run_id: Unique run identifier.
        grants: Optional list of valid grants for reserved models.

    Returns:
        RouterResult with selected model, candidates, and exclusion reasons.
    """
    conn = sqlite3.connect(ROUTER_DB)
    result = RouterResult(run_id=run_id, task_contract=contract,
                          capability_group=contract.capability)

    # Determine allowed adapters
    allowed_adapters = contract.allowed_execution_adapters
    if not allowed_adapters:
        # Default: all adapters allowed based on output kind
        if contract.output_kind in (APPLIED_CHANGE,):
            allowed_adapters = [ADAPTER_AGENTIC]
        elif contract.output_kind in (TEXT, FINDINGS):
            allowed_adapters = [ADAPTER_AGENTIC, ADAPTER_ONE_SHOT, ADAPTER_MAIN]
        else:
            allowed_adapters = [ADAPTER_AGENTIC, ADAPTER_ONE_SHOT]

    # Build grants lookup
    grant_lookup: dict[str | None, list[dict]] = {}
    for g in (grants or []):
        grant_lookup.setdefault(g.get("model_id"), []).append(g)

    # Query all eligible candidates
    candidates = []
    cursor = conn.execute(
        """SELECT c.model_id, c.alias, c.provider, c.availability, c.retired,
                  e.capability_group, e.task_class, e.adapter, e.evidence_state,
                  p.policy, p.reserved_quota_identity
           FROM catalog c
           LEFT JOIN capability_evidence e
               ON c.model_id = e.model_id
               AND e.capability_group = ?
               AND e.task_class = ?
               AND e.adapter IN ({})
           LEFT JOIN access_policy p
               ON c.model_id = p.model_id
           WHERE c.retired = 0
           AND (p.policy IS NULL OR p.policy != ?)
        """.format(", ".join("?" for _ in allowed_adapters), ),
        (contract.capability, contract.task_class,
         *allowed_adapters, DISABLED))

    for row in cursor:
        model_id, alias, provider, availability, _retired, _cap_group, _task_class, adapter, evidence_state, policy, _reserved_quota = row
        # Check evidence state
        if evidence_state in (UNVERIFIED, REJECTED, None):
            result.excluded_models.append({"model_id": model_id, "reason": f"evidence_state={evidence_state}"})
            continue
        # Check availability
        if availability in (QUOTA_EXHAUSTED, COOLDOWN):
            result.excluded_models.append({"model_id": model_id, "reason": f"availability={availability}"})
            continue
        # Check reserved policy
        if policy == RESERVED:
            model_grants = grant_lookup.get(model_id, [])
            valid_grant = None
            for g in model_grants:
                if g.get("status") == "active" and g.get("calls_used", 0) < g.get("max_calls", 0):
                    valid_grant = g
                    break
            if not valid_grant:
                result.excluded_models.append({"model_id": model_id, "reason": "reserved_no_valid_grant"})
                continue
            result.reserved_status = "RESERVED_WITH_GRANT"
            result.grant_id = valid_grant.get("grant_id")
            result.quota_identity = valid_grant.get("quota_identity")

        # Check adapter compatibility
        if adapter not in allowed_adapters:
            result.excluded_models.append({"model_id": model_id, "reason": f"incompatible_adapter={adapter}"})
            continue

        # Score for ranking
        score = _rank_evidence(model_id, contract.capability, contract.task_class, adapter, conn)
        candidates.append({
            "model_id": model_id,
            "alias": alias,
            "provider": provider,
            "adapter": adapter,
            "evidence_state": evidence_state,
            "score": score,
            "policy": policy or NORMAL,
        })

    # Rank by score (descending)
    candidates.sort(key=lambda x: x["score"], reverse=True)
    result.candidates = candidates

    if candidates:
        best = candidates[0]
        result.selected_model = best["model_id"]
        result.selected_adapter = best["adapter"]
        result.selection_reason = "highest_evidence_score={}".format(best["score"])
        result.final_route = best["alias"]
        result.status = "QUALIFIED"
    else:
        result.status = "NO_QUALIFIED_CANDIDATE"

    conn.close()
    return result
