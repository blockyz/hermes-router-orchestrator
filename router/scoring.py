"""On-demand, pure v1.0 Model Intelligence assessment over explicit snapshots.

This is advice, never routing configuration or dispatch permission. All numerical
policy constants are PROVISIONAL. Evidence assertions are caller submissions,
not independently verified by this calculator. Ordinary history is not scored.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any

from . import scoring_math as sm

# Dimensions retain the exact contract order, not interchangeable metrics.
RUBRICS = {
    "IMPLEMENTATION": (45, 20, 15, 10, 10),
    "DEBUGGING": (35, 30, 20, 10, 5),
    "DIAGNOSIS_ONLY": (50, 25, 15, 5, 5),
    "REPOSITORY_ANALYSIS": (40, 25, 20, 10, 5),
    "ARCHITECTURE_DESIGN": (30, 25, 20, 15, 10),
    "CODE_REVIEW": (35, 25, 15, 15, 10),
    "SECURITY_REVIEW": (35, 25, 15, 15, 10),
    "TESTING_VERIFICATION": (35, 25, 20, 15, 5),
    "DOCUMENTATION_SYNTHESIS": (35, 20, 20, 15, 10),
    "COORDINATOR": (20, 20, 15, 15, 15, 10, 5),
}
RISK = {
    "LOW": (75.0, 0.80, 0.10, 0.03, 3.0),
    "MEDIUM": (82.0, 0.90, 0.05, 0.02, 2.0),
    "HIGH": (88.0, 0.95, 0.05, 0.01, 1.0),
    "CRITICAL": (92.0, 0.99, 0.01, 0.005, 0.5),
}
OPERATIONAL_PROFILES = {
    "BALANCED": (0.4, 0.3, 0.3),
    "INTERACTIVE": (0.35, 0.45, 0.2),
    "AGENTIC_STABLE": (0.5, 0.25, 0.25),
    "BATCH_EFFICIENT": (0.4, 0.15, 0.45),
}
GATES = {"PASS", "FAIL", "INDETERMINATE", "NOT_APPLICABLE"}


def grade(
    rubric: str, values: Sequence[float] | None, *, method: str | None = None
) -> float | None:
    weights = RUBRICS[rubric]
    if values is None or len(values) != len(weights) or any(v is None for v in values):
        return None
    for v in values:
        if (
            isinstance(v, bool)
            or not isinstance(v, (int, float))
            or not math.isfinite(v)
            or not 0 <= v <= 1
        ):
            raise ValueError("grade must be finite and in [0,1]")
        if v not in (0, 0.25, 0.5, 0.75, 1) and not method:
            raise ValueError("intermediate grades require a defined evaluation method")
    return math.fsum(w * v for w, v in zip(weights, values))


def gate(states: Sequence[str]) -> str:
    if any(v not in GATES for v in states):
        raise ValueError("invalid gate state")
    if "FAIL" in states:
        return "FAIL"
    return "INDETERMINATE" if "INDETERMINATE" in states else "PASS"


def minimum(bounds: sm.Interval, threshold: float | None) -> str:
    if bounds is None or threshold is None:
        return "INDETERMINATE"
    lo, hi = bounds
    return "PASS" if lo >= threshold else "FAIL" if hi < threshold else "INDETERMINATE"


def maximum(bounds: sm.Interval, threshold: float | None) -> str:
    if bounds is None or threshold is None:
        return "INDETERMINATE"
    lo, hi = bounds
    return "PASS" if hi <= threshold else "FAIL" if lo > threshold else "INDETERMINATE"


def _binary(v: Any) -> None:
    if v is not None and (type(v) is not int or v not in (0, 1)):
        raise ValueError("outcome must be integer 0/1 or null UNKNOWN")


def _known_bounds(bounds: sm.Interval) -> tuple[float, float]:
    if bounds is None:
        raise ValueError("bounds unavailable")
    return bounds


def binary_summary(
    values: Sequence[int | None], alpha: float, *, infer: bool = True
) -> dict[str, Any]:
    for v in values:
        _binary(v)
    x, f, u = values.count(1), values.count(0), values.count(None)
    return {
        "successes": x,
        "failures": f,
        "unknown": u,
        "adjudicated": x + f,
        "estimate": x / (x + f) if x + f else None,
        "possible": sm.sensitivity(x, f, u),
        "bounds": sm.binomial_bounds(x, x + f, alpha) if infer else None,
        # Conservative sensitivity plus sampling for all potential completions.
        "completion_bounds": (
            _known_bounds(sm.binomial_bounds(x, x + f + u, alpha))[0],
            _known_bounds(sm.binomial_bounds(x + u, x + f + u, alpha))[1],
        )
        if infer and x + f + u
        else None,
        "alpha_per_tail": alpha,
        "coverage": "ONE_SIDED_EACH_DIRECTION",
    }


def _minimum_binary(summary: Mapping[str, Any], threshold: float | None) -> str:
    return minimum(summary["completion_bounds"], threshold)


def maturity(n: int) -> str:
    return (
        "UNKNOWN"
        if n == 0
        else "EXPLORATORY"
        if n < 10
        else "PROVISIONAL"
        if n < 30
        else "ESTABLISHED"
        if n < 100
        else "EXTENSIVE"
    )


def quality_relation(intervals: Mapping[str, sm.Interval], risk: str) -> str:
    dc, dq = RISK[risk][3:]
    margins = {"C": dc, "E": dc, "Q": dq}
    if any(intervals.get(e) is None for e in margins):
        return "UNRESOLVED"
    known = {e: _known_bounds(intervals[e]) for e in margins}
    superior = [known[e][0] > margins[e] for e in margins]
    inferior = [known[e][1] < -margins[e] for e in margins]
    if any(superior) and any(inferior):
        return "INCOMPARABLE"
    if all(known[e][0] >= -margins[e] for e in margins) and any(superior):
        return "SUPERIOR"
    if all(known[e][1] <= margins[e] for e in margins) and any(inferior):
        return "INFERIOR"
    if all(known[e][0] >= -margins[e] and known[e][1] <= margins[e] for e in margins):
        return "EQUIVALENT"
    return "UNRESOLVED"


def _indexed(observations: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    result = {}
    for row in observations:
        key = row.get("scenario")
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("unique independent scenario identifiers required")
        result[key] = row
    return result


def paired(
    left: Sequence[Mapping[str, Any]],
    right: Sequence[Mapping[str, Any]],
    alpha: float,
    rubric: str = "IMPLEMENTATION",
    *,
    infer: bool = True,
) -> dict[str, Any]:
    li, ri = _indexed(left), _indexed(right)
    common = sorted(li.keys() & ri.keys())
    content, quality, e_low, e_high = [], [], [], []
    unknown_pairs = jointly_accepted = 0
    for key in common:
        a, b = li[key], ri[key]
        ca, cb, ea, eb = a.get("content"), b.get("content"), a.get("e2e"), b.get("e2e")
        for v in (ca, cb, ea, eb):
            _binary(v)
        if ca is not None and cb is not None:
            content.append(ca - cb)
        al, au = (0, 1) if ea is None else (ea, ea)
        bl, bu = (0, 1) if eb is None else (eb, eb)
        e_low.append(al - bu)
        e_high.append(au - bl)
        unknown_pairs += ea is None or eb is None
        if ca == cb == 1:
            jointly_accepted += 1
            ga = grade(rubric, a.get("grades"), method=a.get("grading_method"))
            gb = grade(rubric, b.get("grades"), method=b.get("grading_method"))
            if ga is not None and gb is not None:
                quality.append(ga - gb)
    n = len(common)
    e_possible = (math.fsum(e_low) / n, math.fsum(e_high) / n) if n else None
    e_bounds = None
    if infer and n:
        assert e_possible is not None
        h = 2 * math.sqrt(math.log(2 / alpha) / (2 * n))
        e_bounds = (max(-1.0, e_possible[0] - h), min(1.0, e_possible[1] + h))

    def endpoint(values: list[float], a: float, b: float) -> dict[str, Any]:
        return {
            "n": len(values),
            "estimate": math.fsum(values) / len(values) if values else None,
            "bounds": sm.hoeffding(values, a, b, alpha) if infer else None,
        }

    def marginal(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        scores = [
            grade(rubric, r.get("grades"), method=r.get("grading_method"))
            for r in rows
            if r.get("content") == 1
        ]
        known_scores = [v for v in scores if v is not None]
        return {
            "rejected": sum(r.get("content") == 0 for r in rows),
            "unknown_content": sum(r.get("content") is None for r in rows),
            "unknown_e2e": sum(r.get("e2e") is None for r in rows),
            "accepted_quality_n": len(known_scores),
            "accepted_quality_mean": math.fsum(known_scores) / len(known_scores)
            if known_scores
            else None,
        }

    return {
        "common_scenarios": n,
        "left_only": len(li) - n,
        "right_only": len(ri) - n,
        "jointly_accepted": jointly_accepted,
        "C": endpoint(content, -1, 1),
        "Q": endpoint(quality, -100, 100),
        "E": {
            "n": n,
            "possible": e_possible,
            "unknown_pairs": unknown_pairs,
            "estimate": e_possible[0]
            if e_possible is not None and not unknown_pairs
            else None,
            "bounds": e_bounds,
        },
        "marginals": {
            name: marginal(rows) for name, rows in [("left", left), ("right", right)]
        },
        "alpha_two_sided": alpha,
    }


def operational_score(components: Sequence[float | None], profile: str) -> float | None:
    weights = OPERATIONAL_PROFILES[profile]
    if len(components) != 3:
        raise ValueError("three operational components required")
    if any(
        v is not None and (not math.isfinite(v) or not 0 <= v <= 100)
        for v in components
    ):
        raise ValueError("normalized components must lie in [0,100]")
    if any(w > 0 and v is None for w, v in zip(weights, components)):
        return None
    return math.fsum(w * v for w, v in zip(weights, components) if v is not None)


def operational_interval(
    components: Sequence[sm.Interval], profile: str
) -> sm.Interval:
    if any(c is None for c in components):
        return None
    known = [_known_bounds(c) for c in components]
    lo = operational_score([c[0] for c in known], profile)
    hi = operational_score([c[1] for c in known], profile)
    assert lo is not None and hi is not None
    return lo, hi


def operational_relation(a: sm.Interval, b: sm.Interval) -> str:
    if a is None or b is None:
        return "INSUFFICIENT_EVIDENCE"
    lo, hi = a[0] - b[1], a[1] - b[0]
    return (
        "PREFERRED"
        if lo > 3
        else "LESS_PREFERRED"
        if hi < -3
        else "EQUIVALENT"
        if lo >= -3 and hi <= 3
        else "UNRESOLVED"
    )


def tiers(
    cohort: Sequence[str], relations: Mapping[tuple[str, str], str]
) -> dict[str, str]:
    """Direct all-pairs semantics, no point-score sorting or transitive closure."""
    if len(set(cohort)) != len(cohort):
        raise ValueError("duplicate routes in cohort")
    result = dict.fromkeys(cohort, "QUALIFIED_UNRANKED")
    if len(cohort) < 2:
        return result

    def preferred(a: str, b: str) -> bool:
        return relations.get((a, b)) == "PREFERRED"

    leaders = [[a] for a in cohort if all(a == b or preferred(a, b) for b in cohort)]
    # A valid co-primary set must equal each member's explicit equivalence
    # neighborhood; otherwise an equivalent outsider cannot be dominated.
    for a in cohort:
        group = [
            b
            for b in cohort
            if a == b
            or (relations.get((a, b)) == relations.get((b, a)) == "EQUIVALENT")
        ]
        if len(group) < 2:
            continue
        if (
            all(
                relations.get((i, k)) == "EQUIVALENT"
                for i in group
                for k in group
                if i != k
            )
            and all(preferred(i, j) for i in group for j in cohort if j not in group)
            and set(group) not in [set(g) for g in leaders]
        ):
            leaders.append(group)
    if len(leaders) != 1:
        return result
    leader = leaders[0]
    for a in cohort:
        if a in leader:
            result[a] = "PRIMARY" if len(leader) == 1 else "CO-PRIMARY"
        elif all(preferred(i, a) for i in leader):
            result[a] = "SECONDARY"
    return result


def context_capacity(
    bounds: Sequence[float],
    *,
    verified: float | None = None,
    overhead: float | None = None,
    reserved: float | None = None,
    shared: bool = False,
) -> dict[str, float | None]:
    if any(not math.isfinite(v) or v < 0 for v in bounds):
        raise ValueError("invalid context bound")
    usable = None
    if (
        shared
        and verified is not None
        and overhead is not None
        and reserved is not None
    ):
        if any(not math.isfinite(v) or v < 0 for v in (verified, overhead, reserved)):
            raise ValueError("invalid shared budget")
        usable = verified - overhead - reserved
        if usable < 0:
            raise ValueError("negative usable context")
    return {"upper": min(bounds) if bounds else None, "usable": usable}


def operational_metrics(evidence: Mapping[str, Any], alpha: float) -> dict[str, Any]:
    """Actual comparable submitted-task measurements, not inclusive attempts.

    Caller supplies already reconciled, non-double-counted attributable totals.
    Six simultaneous measures: workflow, P50, P95, mean cost, acceptance,
    deadline. Each two-tail CP measure receives half its allocated error.
    """
    rows = evidence.get("executions", [])
    _indexed(rows)
    reasons = []
    if evidence.get("measurement_status") != "ACTUAL" and not (
        evidence.get("measurement_status") == "ESTIMATED"
        and evidence.get("estimation_validated") is True
    ):
        reasons.append("MEASUREMENT_NOT_ACTUAL_OR_VALIDATED")
    if evidence.get("comparable") is not True:
        reasons.append("OPERATIONAL_EVIDENCE_NOT_COMPARABLE")
    for key in ("unit", "accounting", "scope", "anchor_version", "workload", "profile"):
        if not evidence.get(key):
            reasons.append("MISSING_" + key.upper())
    unit_alpha = sm.bonferroni(alpha, 6)
    infer = not reasons
    accepted = [r.get("accepted") for r in rows]
    for v in accepted:
        _binary(v)
    acceptance = binary_summary(accepted, unit_alpha / 2, infer=infer)
    reliability = binary_summary(
        [r.get("technical") for r in rows], unit_alpha / 2, infer=infer
    )
    deadline = binary_summary(
        [r.get("deadline") for r in rows], unit_alpha / 2, infer=infer
    )
    anchors = evidence.get("anchors", {})

    def norm(x: float | None, name: str) -> float | None:
        pair = anchors.get(name, (None, None))
        return sm.normalize(x, *pair)

    def norm_ci(interval: sm.Interval, name: str) -> sm.Interval:
        return sm.normalized_interval(interval, *anchors.get(name, (None, None)))

    times = [r.get("latency") for r in rows if r.get("accepted") == 1]
    latency_known = all(v is not None for v in times)
    p50 = sm.nearest_rank(times, 0.5) if latency_known else None
    p95 = sm.nearest_rank(times, 0.95) if latency_known else None
    l50, l95 = norm(p50, "p50"), norm(p95, "p95")
    latency = None if l50 is None or l95 is None else 0.4 * l50 + 0.6 * l95
    i50 = (
        norm_ci(sm.quantile_interval(times, 0.5, unit_alpha), "p50")
        if latency_known and infer
        else None
    )
    i95 = (
        norm_ci(sm.quantile_interval(times, 0.95, unit_alpha), "p95")
        if latency_known and infer
        else None
    )
    latency_ci = (
        None
        if i50 is None or i95 is None
        else (0.4 * i50[0] + 0.6 * i95[0], 0.4 * i50[1] + 0.6 * i95[1])
    )
    costs = [r.get("resource") for r in rows]
    ratio = (
        sm.resource_ratio(costs, accepted.count(1)) if None not in accepted else None
    )
    cost_bound = evidence.get("resource_bound")
    ratio_ci = None
    if infer and cost_bound is not None and None not in costs and None not in accepted:
        if not math.isfinite(cost_bound) or cost_bound <= 0:
            raise ValueError("resource upper bound must be finite positive")
        mean_ci = sm.hoeffding(costs, 0, cost_bound, unit_alpha)
        ratio_ci = sm.ratio_interval(mean_ci, acceptance["completion_bounds"])
    r = reliability["estimate"] if reliability["unknown"] == 0 else None
    rn = norm(1 - r if r is not None else None, "failure")
    rb = reliability["completion_bounds"]
    rn_ci = norm_ci((1 - rb[1], 1 - rb[0]), "failure") if rb is not None else None
    efficiency = norm(ratio, "resource")
    efficiency_ci = norm_ci(ratio_ci, "resource")
    profile = evidence.get("profile", "BALANCED")
    score = operational_score((rn, latency, efficiency), profile) if infer else None
    bounds = (
        operational_interval((rn_ci, latency_ci, efficiency_ci), profile)
        if infer
        else None
    )
    return {
        "score": score,
        "bounds": bounds,
        "reasons": reasons,
        "component_family": {
            "method": "BONFERRONI",
            "bounds": 6,
            "alpha_family": alpha,
            "alpha_measure": unit_alpha,
        },
        "reliability": reliability | {"score": rn, "score_bounds": rn_ci},
        "latency": {
            "p50": p50,
            "p95": p95,
            "score": latency,
            "score_bounds": latency_ci,
            "accepted_n": len(times),
        },
        "resources": {
            "per_accepted": ratio,
            "ratio_bounds": ratio_ci,
            "score": efficiency,
            "score_bounds": efficiency_ci,
            "unit": evidence.get("unit"),
        },
        "deadline": deadline,
        "measurement_status": evidence.get("measurement_status", "UNKNOWN"),
        "comparison_key": {
            k: evidence.get(k)
            for k in (
                "unit",
                "accounting",
                "scope",
                "anchor_version",
                "workload",
                "profile",
                "anchors",
            )
        },
    }


def _rubric(profile: Mapping[str, Any]) -> str:
    if profile["role"] == "COORDINATOR":
        return "COORDINATOR"
    if profile["category"] == "REVIEW":
        if profile["subtype"] not in ("CODE_REVIEW", "SECURITY_REVIEW"):
            raise ValueError("review subtype requires its own rubric")
        return profile["subtype"]
    if profile["category"] == "DEBUGGING" and profile["subtype"] == "DIAGNOSIS_ONLY":
        return "DIAGNOSIS_ONLY"
    return profile["category"]


def _validate_profile(profile: Mapping[str, Any]) -> None:
    if any(
        key not in profile
        for key in (
            "role",
            "category",
            "subtype",
            "complexity",
            "risk",
            "mode",
            "workflow",
            "requirements",
        )
    ):
        raise ValueError("complete canonical profile required")
    if profile["role"] not in ("COORDINATOR", "SPECIALIST") or profile["mode"] not in (
        "ONE_SHOT",
        "AGENTIC",
        "HYBRID",
    ):
        raise ValueError("invalid role/mode")
    if (
        profile["complexity"] not in ("LOW", "MEDIUM", "HIGH")
        or profile["risk"] not in RISK
    ):
        raise ValueError("invalid complexity/risk")
    if profile["category"] not in (
        "IMPLEMENTATION",
        "DEBUGGING",
        "REPOSITORY_ANALYSIS",
        "ARCHITECTURE_DESIGN",
        "REVIEW",
        "TESTING_VERIFICATION",
        "DOCUMENTATION_SYNTHESIS",
    ):
        raise ValueError("invalid primary category")
    if not isinstance(profile["requirements"], dict):
        raise TypeError("explicit requirements object required")
    _rubric(profile)
    requirements = profile["requirements"]
    thresholds = {k: 1.0 for k in ("content_floor", "e2e_floor", "critical_max")}
    thresholds["quality_floor"] = 100.0
    for name, upper in thresholds.items():
        value = requirements.get(name)
        # Omission uses the risk policy floor; explicit UNKNOWN cannot silently
        # weaken a supplied requirement or reach numeric comparisons.
        if (
            name in ("quality_floor", "content_floor")
            and name in requirements
            and value is None
        ):
            raise ValueError("invalid threshold: " + name)
        if value is not None and (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not 0 <= value <= upper
        ):
            raise ValueError("invalid threshold: " + name)
    for value in requirements.get("reliability_floors", {}).values():
        if value is not None and (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError("invalid reliability floor")


def _assessment(
    candidate: Mapping[str, Any], profile: Mapping[str, Any], alpha: float
) -> dict[str, Any]:
    rows = candidate.get("observations", [])
    reasons = []
    # Identity is an evidence prerequisite, not a favorable display default.
    for field in ("model", "provider"):
        identity = candidate.get(field)
        if (
            not isinstance(identity, str)
            or not identity.strip()
            or identity.strip().upper() == "UNKNOWN"
        ):
            reasons.append(field.upper() + "_IDENTITY_UNRESOLVED")
    comparable = candidate.get("profile") == profile and candidate.get(
        "applicability"
    ) in ("DIRECT", "COMPARABLE")
    if not comparable:
        reasons.append("EVIDENCE_NOT_APPLICABLE")
    for field, reason in [
        ("independent", "INDEPENDENCE_UNESTABLISHED"),
        ("valid", "ADJUDICATION_UNESTABLISHED"),
        ("representative", "POPULATION_UNESTABLISHED"),
    ]:
        if candidate.get(field) is not True:
            reasons.append(reason)
    if candidate.get("conflict") is not False:
        reasons.append("EVIDENCE_CONFLICT")
    if not candidate.get("source") or candidate.get("provenance") not in (
        "OBSERVED",
        "INDEPENDENTLY_VERIFIED",
    ):
        reasons.append("EVIDENCE_INSUFFICIENT")
    try:
        _indexed(rows)
    except ValueError:
        reasons.append("DEPENDENT_SCENARIOS")
    infer = not reasons
    requirements = profile["requirements"]
    capabilities = requirements.get("capabilities")
    cap_states = []
    if not isinstance(capabilities, list) or not capabilities:
        cap_states.append("INDETERMINATE")
        reasons.append("CAPABILITY_REQUIREMENTS_UNDEFINED")
    else:
        for name in capabilities:
            state = candidate.get("capabilities", {}).get(name)
            cap_states.append(
                "PASS"
                if state == "VERIFIED"
                else "FAIL"
                if state == "UNSUPPORTED"
                else "INDETERMINATE"
            )
    content = binary_summary(
        [
            r.get("content")
            for r in rows
            if r.get("content") is not None or r.get("content_evaluable") is not False
        ],
        alpha,
        infer=infer,
    )
    e2e = binary_summary([r.get("e2e") for r in rows], alpha, infer=infer)
    rubric = _rubric(profile)
    grades = [
        grade(rubric, r.get("grades"), method=r.get("grading_method"))
        for r in rows
        if r.get("content") == 1
    ]
    quality_values = [v for v in grades if v is not None]
    q_bounds = sm.hoeffding(quality_values, 0, 100, alpha * 2) if infer else None
    # Two-sided alpha*2 allocates alpha to each direction, just as CP.
    q_min, c_min = RISK[profile["risk"]][:2]
    q_min = max(q_min, requirements.get("quality_floor", q_min))
    c_min = max(c_min, requirements.get("content_floor", c_min))
    critical = binary_summary([r.get("critical") for r in rows], alpha, infer=infer)
    critical_gate = maximum(
        critical["completion_bounds"], requirements.get("critical_max")
    )
    if (
        comparable
        and candidate.get("valid") is True
        and candidate.get("conflict") is False
        and requirements.get("critical_individually_disqualifying") is True
        and critical["successes"]
    ):
        critical_gate = "FAIL"
    floors = requirements.get("reliability_floors", {})
    reliability = {
        name: binary_summary(
            [r.get("reliability", {}).get(name) for r in rows], alpha, infer=infer
        )
        for name in floors
    }
    reliability_gate = (
        gate(
            [
                _minimum_binary(summary, floors[name])
                for name, summary in reliability.items()
            ]
        )
        if floors and "workflow" in floors
        else "INDETERMINATE"
    )
    mode_capabilities = []
    if profile["mode"] in ("AGENTIC", "HYBRID"):
        mode_capabilities += [
            "iterative_consistency",
            "state_continuity",
            "error_interpretation_recovery",
            "termination_behavior",
        ]
    if profile["mode"] == "HYBRID":
        mode_capabilities.append("stage_transition_integrity")
    if requirements.get("tools_required") is True:
        mode_capabilities += [
            "tool_call_support",
            "tool_protocol_compatibility",
            "tool_execution",
            "tool_result_interpretation",
        ]
    role_capabilities = (
        [
            "contract_preservation",
            "conflicting_results_handling",
            "context_management",
            "workflow_oversight",
            "authority_compliance",
        ]
        if profile["role"] == "COORDINATOR"
        else []
    )

    def direct_gate(names: Sequence[str], evidence_flag: str) -> str:
        if not comparable or candidate.get(evidence_flag) is not True:
            return "INDETERMINATE"
        states = [candidate.get("capabilities", {}).get(name) for name in names]
        if "UNSUPPORTED" in states:
            return "FAIL"
        return (
            "PASS" if all(state == "VERIFIED" for state in states) else "INDETERMINATE"
        )

    gates = {
        "capability": gate(cap_states),
        "evidence": "PASS" if infer and rows else "INDETERMINATE",
        "content_acceptance": _minimum_binary(content, c_min),
        "e2e_acceptance": _minimum_binary(e2e, requirements.get("e2e_floor")),
        "quality": minimum(q_bounds, q_min) if None not in grades else "INDETERMINATE",
        "critical": critical_gate,
        "reliability": reliability_gate,
        "role": direct_gate(role_capabilities, "role_evidence"),
        "mode": direct_gate(mode_capabilities, "mode_evidence"),
    }
    if not comparable:
        # Inapplicable observations cannot establish even a confirmed failure
        # for a different role/mode/profile.
        gates = dict.fromkeys(gates, "INDETERMINATE")
    combined = gate(list(gates.values()))
    for name, state in gates.items():
        if state != "PASS":
            reasons.append(name.upper() + "_" + state)
    independent_n = len(rows) if infer else 0
    return {
        "route": candidate["route"],
        "model": candidate.get("model", "UNKNOWN"),
        "provider": candidate.get("provider", "UNKNOWN"),
        "profile": profile,
        "source": candidate.get("source"),
        "provenance": candidate.get("provenance"),
        "applicability": candidate.get("applicability", "UNKNOWN"),
        "qualification": {
            "PASS": "QUALIFIED",
            "FAIL": "NOT_QUALIFIED",
            "INDETERMINATE": "INDETERMINATE",
        }[combined],
        "gates": gates,
        "reasons": reasons,
        "evidence_maturity": maturity(independent_n),
        "evidence_sufficiency": "SUFFICIENT"
        if combined == "PASS"
        else "PROVISIONAL"
        if rows
        else "INSUFFICIENT",
        "counts": {
            "independent_scenarios": independent_n,
            "submitted_records": len(rows),
            "attempts": sum(r["attempts"] for r in rows)
            if all(type(r.get("attempts")) is int and r["attempts"] >= 0 for r in rows)
            else None,
            "workflows": sum(r["workflows"] for r in rows)
            if all(
                type(r.get("workflows")) is int and r["workflows"] >= 0 for r in rows
            )
            else None,
            "evaluable": content["adjudicated"],
            "accepted": content["successes"],
            "unknown": e2e["unknown"],
        },
        "content": content,
        "e2e": e2e,
        "critical": critical,
        "reliability": reliability,
        "quality": {
            "estimate": math.fsum(quality_values) / len(quality_values)
            if quality_values
            else None,
            "bounds": q_bounds,
            "n": len(quality_values),
            "missing_grades": grades.count(None),
            "method": "TWO_SIDED_HOEFFDING",
            "alpha_two_sided": alpha * 2,
            "rubric": rubric,
        },
        "quality_score": math.fsum(quality_values) / len(quality_values)
        if quality_values and infer and None not in grades
        else "NOT_PRODUCED",
        "operational_score": "NOT_PRODUCED",
        "operational_reason": "OPERATIONAL_DATA_MISSING",
        "conditions": candidate.get("conditions", []),
        "operational_designation": candidate.get("operational_designation", "UNKNOWN"),
    }


def json_safe(value: Any) -> Any:
    """Encode non-informative statistical endpoints, never as capacity infinity."""
    if isinstance(value, float) and not math.isfinite(value):
        return "UNBOUNDED_UNCERTAINTY" if math.isinf(value) else "UNKNOWN"
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(v) for v in value]
    return value


def assess(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Calculate one stable submitted snapshot; no IO, ledger mutation or activation.

    Family includes both directions of every absolute bound and three two-sided
    endpoints of every pair, using Bonferroni. Missing anchors/floors stay unknown.
    Explicit snapshot evidence is not silently derived from conditional history.
    """
    required = (
        "policy_version",
        "inventory_version",
        "evidence_snapshot",
        "assessment_date",
        "profile",
        "candidates",
    )
    if (
        any(not snapshot.get(k) for k in required if k != "candidates")
        or "candidates" not in snapshot
    ):
        raise ValueError("versioned inventory/evidence/policy/date/profile required")
    profile = snapshot["profile"]
    _validate_profile(profile)
    candidates = snapshot["candidates"]
    routes = [c["route"] for c in candidates]
    if any(not isinstance(r, str) or not r for r in routes) or len(set(routes)) != len(
        routes
    ):
        raise ValueError("unique nonempty exact route identifiers required")
    requested_alpha = snapshot.get("family_alpha", RISK[profile["risk"]][2])
    if requested_alpha > RISK[profile["risk"]][2]:
        raise ValueError("confidence may be stricter, never weaker than risk policy")
    per_candidate = 2 * (4 + len(profile["requirements"].get("reliability_floors", {})))
    # Reserve an additional operational family per candidate even if missing;
    # this keeps the family declaration stable when measurements are absent.
    family_size = max(
        1,
        len(candidates) * (per_candidate + 1)
        + 3 * len(routes) * (len(routes) - 1) // 2,
    )
    alpha = sm.bonferroni(requested_alpha, family_size)
    assessments = [_assessment(c, profile, alpha) for c in candidates]
    for candidate, assessment in zip(candidates, assessments):
        if "operational" in candidate:
            metrics = operational_metrics(candidate["operational"], alpha)
            # Exact scenario scope must match, never borrow another workload.
            if {
                r["scenario"] for r in candidate["operational"].get("executions", [])
            } != {r["scenario"] for r in candidate.get("observations", [])}:
                metrics["score"] = metrics["bounds"] = None
                metrics["reasons"].append("OPERATIONAL_SCENARIO_SCOPE_MISMATCH")
            assessment["operational"] = metrics
            assessment["operational_score"] = (
                metrics["score"] if metrics["score"] is not None else "NOT_PRODUCED"
            )
            assessment["operational_reason"] = metrics["reasons"] or (
                "DESCRIPTIVE_ONLY_NO_UNCERTAINTY"
                if metrics["bounds"] is None
                else "AVAILABLE_COMPARISON_STILL_GATED"
            )
    comparisons, relations = [], {}
    for i, k in itertools.combinations(range(len(candidates)), 2):
        a, b = assessments[i], assessments[k]
        qualified = a["qualification"] == b["qualification"] == "QUALIFIED"
        infer = (
            a["gates"]["evidence"] == b["gates"]["evidence"] == "PASS"
            and snapshot.get("comparison_comparable") is True
        )
        try:
            endpoints = paired(
                candidates[i].get("observations", []),
                candidates[k].get("observations", []),
                alpha,
                _rubric(profile),
                infer=infer,
            )
        except ValueError as exc:
            endpoints = {"reason": str(exc)}
            infer = False
        quality = (
            quality_relation(
                {e: endpoints[e]["bounds"] for e in ("C", "E", "Q")}, profile["risk"]
            )
            if qualified and infer
            else "UNRESOLVED"
        )
        operational = (
            "NOT_APPLICABLE" if quality != "EQUIVALENT" else "INSUFFICIENT_EVIDENCE"
        )
        if quality == "EQUIVALENT" and "operational" in a and "operational" in b:
            ao, bo = a["operational"], b["operational"]
            if ao["comparison_key"] == bo["comparison_key"]:
                operational = operational_relation(ao["bounds"], bo["bounds"])
        pref = (
            "PREFERRED"
            if quality == "SUPERIOR"
            else "LESS_PREFERRED"
            if quality == "INFERIOR"
            else operational
            if quality == "EQUIVALENT"
            and operational in ("PREFERRED", "LESS_PREFERRED", "EQUIVALENT")
            else "UNRESOLVED"
        )
        relations[(a["route"], b["route"])] = pref
        relations[(b["route"], a["route"])] = {
            "PREFERRED": "LESS_PREFERRED",
            "LESS_PREFERRED": "PREFERRED",
        }.get(pref, pref)
        comparisons.append(
            {
                "left": a["route"],
                "right": b["route"],
                "endpoints": endpoints,
                "quality_relationship": quality,
                "operational_relationship": operational,
                "preference": pref,
            }
        )
    qualified_routes = [
        a["route"] for a in assessments if a["qualification"] == "QUALIFIED"
    ]
    derived = tiers(qualified_routes, relations)
    for a in assessments:
        a["preference_tier"] = derived.get(a["route"])
    status = (
        "NO_CANDIDATES"
        if not candidates
        else "NO_QUALIFIED_CANDIDATE"
        if all(a["qualification"] == "NOT_QUALIFIED" for a in assessments)
        else "INSUFFICIENT_EVIDENCE"
        if not qualified_routes
        else "PREFERRED"
        if "PRIMARY" in derived.values()
        else "EQUIVALENT"
        if "CO-PRIMARY" in derived.values()
        else "QUALIFIED_UNRANKED"
    )
    digest = hashlib.sha256(
        json.dumps(
            snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()
    return {k: snapshot[k] for k in required if k not in ("candidates",)} | {
        "contract_version": "v1.0",
        "parameters_status": "PROVISIONAL",
        "snapshot_sha256": digest,
        "advisory_only": True,
        "automatic_activation": False,
        "dispatch_authorized": False,
        "evidence_assertions": "SUBMITTED_NOT_INDEPENDENTLY_VERIFIED_BY_CALCULATOR",
        "multiplicity": {
            "family": "ALL_ABSOLUTE_DIRECTIONS_AND_PAIRED_C_E_Q",
            "method": "BONFERRONI",
            "alpha_family": requested_alpha,
            "bounds": family_size,
            "alpha_bound": alpha,
        },
        "status": status,
        "qualified_cohort": qualified_routes,
        "assessments": assessments,
        "comparisons": comparisons,
    }
