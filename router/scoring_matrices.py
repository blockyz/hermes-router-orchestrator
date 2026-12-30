"""Four sparse, advisory views derived from one static assessment result.

Empty cell lists mean NOT_ASSESSED, never failed or qualified. Every displayed
assessment keeps its full profile; no cross-role/mode/risk/subtype inheritance.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

FACT_FIELDS = (
    "exact_model_version",
    "serving_configuration",
    "documented_context",
    "configured_context",
    "verified_context",
    "effective_reasoning_context",
    "task_usable_context",
    "maximum_output",
    "tool_call_support",
    "tool_protocol_compatibility",
    "structured_output",
    "streaming_protocol",
    "tool_result_handling",
    "agentic_workflow_reliability",
    "adapter_compatibility",
    "serving_quantization_limitations",
    "quota_service_restrictions",
)
WORKLOADS = (
    "lightweight_documentation",
    "lightweight_summary",
    "focused_analysis",
    "coding_implementation",
    "debugging",
    "complex_debugging",
    "architecture_design",
    "repository_analysis",
    "code_review",
    "security_review",
    "testing_verification",
)


def fact_projection(facts: dict[str, Any]) -> dict[str, Any]:
    """Retain every sourced assertion, including conflicting and unknown claims."""
    projected = {}
    if facts.keys() - set(FACT_FIELDS):
        raise ValueError("unsupported matrix capability fact")
    for name in FACT_FIELDS:
        records = facts.get(name, [])
        if not isinstance(records, list):
            raise TypeError("fact records must be a list")
        for r in records:
            if (
                not isinstance(r, dict)
                or set(r) - {"value", "source", "provenance", "observed_at", "unit"}
                or "value" not in r
                or not r.get("source")
                or not r.get("observed_at")
                or r.get("provenance")
                not in (
                    "PROVIDER_DOCUMENTED",
                    "LOCALLY_CONFIGURED",
                    "OBSERVED",
                    "INDEPENDENTLY_VERIFIED",
                )
            ):
                raise ValueError(
                    "facts require value, allowed provenance, source and date"
                )
        # Canonical representation preserves unlike units as conflicts, not conversions.
        from .scoring_evidence import fingerprint

        known = {
            fingerprint([r["value"], r.get("unit")])
            for r in records
            if r["value"] is not None and r["value"] != "UNKNOWN"
        }
        projected[name] = {
            "status": "UNKNOWN"
            if not known
            else "CONFLICTING"
            if len(known) > 1
            else "RECORDED",
            "records": deepcopy(records),
            "authority": "SUBMITTED_FACTS_NOT_VERIFIED_BY_PROJECTION",
        }
    return projected


def _workloads(p: dict[str, Any]) -> list[str]:
    category, subtype, complexity = p["category"], p["subtype"], p["complexity"]
    names = []
    if category == "DOCUMENTATION_SYNTHESIS" and complexity == "LOW":
        if subtype == "SUMMARY":
            names.append("lightweight_summary")
        if subtype == "TECHNICAL_DOCUMENTATION":
            names.append("lightweight_documentation")
    if category == "REPOSITORY_ANALYSIS":
        names.append("repository_analysis")
        if complexity == "LOW":
            names.append("focused_analysis")
    if category == "DEBUGGING":
        names.append("debugging")
        if complexity == "HIGH":
            names.append("complex_debugging")
    mapping = {
        "IMPLEMENTATION": "coding_implementation",
        "ARCHITECTURE_DESIGN": "architecture_design",
        "TESTING_VERIFICATION": "testing_verification",
    }
    if category in mapping:
        names.append(mapping[category])
    if category == "REVIEW" and subtype in ("CODE_REVIEW", "SECURITY_REVIEW"):
        names.append(subtype.lower())
    return names


def derive_matrices(
    result: dict[str, Any], inventory: list[dict[str, Any]]
) -> dict[str, Any]:
    a_rows, b_rows, c_rows, d_rows = [], [], [], []
    validation = iter(result["validation"])
    by_route: dict[str, list[dict[str, Any]]] = {r["route"]: [] for r in inventory}
    for report in result["reports"]:
        meta = {
            k: report[k]
            for k in (
                "policy_version",
                "inventory_version",
                "evidence_snapshot",
                "assessment_date",
                "snapshot_sha256",
            )
        }
        for assessment in report["assessments"]:
            v = next(validation)
            p = assessment["profile"]
            qualified = assessment["qualification"] == "QUALIFIED"
            comparisons = [
                deepcopy(c)
                for c in report["comparisons"]
                if assessment["route"] in (c["left"], c["right"])
            ]
            d = deepcopy(assessment) | {
                "assessment_id": v["assessment_id"],
                "snapshot": meta,
                "model_revision": v["fingerprint"].get("model_revision", "UNKNOWN"),
                "assessed_complexity": [p["complexity"]],
                "qualified_complexity": [p["complexity"]] if qualified else [],
                "assessed_risk": [p["risk"]],
                "qualified_risk": [p["risk"]] if qualified else [],
                "mandatory_capabilities": p["requirements"].get("capabilities", []),
                "capability_states": deepcopy(v["capability_states"]),
                "evidence_validation": deepcopy(v),
                "quality_relationship": "UNRESOLVED",
                "operational_relationship": "NOT_APPLICABLE",
                "pairwise_relationships": comparisons,
                "comparison_cohort": report["qualified_cohort"],
                "latency_resources": assessment.get(
                    "operational", {"measurement_status": "UNKNOWN", "unit": "UNKNOWN"}
                ),
            }
            # Relations are inherently pairwise. Never flatten several opponents
            # into a misleading universal relationship; preserve orientation.
            inverse = {
                "SUPERIOR": "INFERIOR",
                "INFERIOR": "SUPERIOR",
                "PREFERRED": "LESS_PREFERRED",
                "LESS_PREFERRED": "PREFERRED",
            }
            for comparison in comparisons:
                comparison["assessed_route"] = assessment["route"]
                for field in ("quality_relationship", "operational_relationship"):
                    value = comparison[field]
                    comparison["assessed_" + field] = (
                        inverse.get(value, value)
                        if comparison["right"] == assessment["route"]
                        else value
                    )
            if len(comparisons) == 1:
                for field in ("quality_relationship", "operational_relationship"):
                    d[field] = comparisons[0]["assessed_" + field]
            d_rows.append(d)
            by_route[d["route"]].append(d)
    for inv in inventory:
        identity = {
            k: inv.get(k, "UNKNOWN")
            for k in ("model", "provider", "route", "model_revision")
        }
        identity["bundle_sha256"] = result["bundle_sha256"]
        identity["assessment_snapshots"] = [
            {
                "assessment_id": d["assessment_id"],
                "profile": deepcopy(d["profile"]),
                "snapshot": deepcopy(d["snapshot"]),
            }
            for d in by_route[inv["route"]]
        ]
        cells: dict[str, dict[str, list[Any]]] = {
            role: {mode: [] for mode in ("ONE_SHOT", "AGENTIC", "HYBRID")}
            for role in ("COORDINATOR", "SPECIALIST")
        }
        workloads: dict[str, list[Any]] = {name: [] for name in WORKLOADS}
        refs = []
        for d in by_route[inv["route"]]:
            cell = {
                k: deepcopy(d[k])
                for k in (
                    "assessment_id",
                    "profile",
                    "qualification",
                    "preference_tier",
                    "conditions",
                    "snapshot",
                    "comparison_cohort",
                )
            }
            refs.append(d["assessment_id"])
            p = d["profile"]
            cells[p["role"]][p["mode"]].append(cell)
            if p["role"] == "SPECIALIST":
                for name in _workloads(p):
                    workloads[name].append(deepcopy(cell))
        a_rows.append(
            identity
            | {
                "roles": cells,
                "main_assignment": inv.get("main_assignment", "UNKNOWN"),
                "default_coordinator_summary": None,
                "operational_designation": inv.get(
                    "operational_designation", "UNKNOWN"
                ),
                "empty_cell_status": "NOT_ASSESSED",
            }
        )
        b_rows.append(
            identity
            | {
                "role": "SPECIALIST",
                "workloads": workloads,
                "empty_cell_status": "NOT_ASSESSED",
            }
        )
        c_rows.append(
            identity
            | {
                "assessment_ids": refs,
                "facts": fact_projection(inv.get("facts", {})),
                "evidence_validation": [
                    deepcopy(d["evidence_validation"]) for d in by_route[inv["route"]]
                ],
            }
        )
    return {"A": a_rows, "B": b_rows, "C": c_rows, "D": d_rows}
