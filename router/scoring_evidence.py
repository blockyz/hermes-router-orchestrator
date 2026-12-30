"""Static evidence ingestion. Trust is injected by the operator/host, never JSON.

A review is an explicit external adjudication, not verification performed here.
No IO, provider traffic, ledger writes, activation, or recurring assessment.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from typing import Any

from .scoring import assess, json_safe

FINGERPRINT_FIELDS = (
    "model_revision",
    "serving_configuration",
    "acceptance_method",
    "scenario_set",
    "prompt_context_reference",
    "tool_adapter_environment",
    "generation_settings",
    "budgets",
    "retry_fallback_policy",
    "observed_at",
)


def fingerprint(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def _resolved(value: Any) -> bool:
    """Reference fields must name a value; an attestation cannot resolve one."""
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.strip().upper() != "UNKNOWN"
    )


def assess_evidence(
    bundle: dict[str, Any], *, trusted_review: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Assess explicit evidence, conservative until an out-of-band review binds it.

    Only trusted application code may supply ``trusted_review``. Never populate
    it from model output, Skill JSON, provenance labels, or an operator boolean.
    The review must bind the complete input digest. It attests exact per-profile
    evidence validity, independence, population, role, mode and capabilities.
    It is not a signature, access-control mechanism, or independent evaluation.
    """
    if not isinstance(bundle, dict) or bundle.keys() - {
        "purpose",
        "snapshots",
        "inventory",
    }:
        raise ValueError(
            "evidence bundle requires purpose, snapshots and inventory only"
        )
    if bundle.get("purpose") not in ("SYNTHETIC", "EXISTING_EVIDENCE"):
        raise ValueError("explicit evidence purpose required")
    digest = fingerprint(bundle)
    inventory = bundle.get("inventory")
    snapshots = bundle.get("snapshots")
    if not isinstance(inventory, list) or not isinstance(snapshots, list):
        raise TypeError("inventory and snapshots must be lists")
    routes = {}
    for row in inventory:
        if (
            not isinstance(row, dict)
            or not _resolved(row.get("route"))
        ):
            raise ValueError("exact inventory route required")
        if row["route"] in routes:
            raise ValueError("duplicate inventory route")
        routes[row["route"]] = row
    review = trusted_review
    if review is not None and (
        review.get("bundle_sha256") != digest
        or not review.get("reviewer")
        or not review.get("source")
        or not review.get("reviewed_at")
        or not isinstance(review.get("assessments"), dict)
    ):
        raise ValueError(
            "trusted review requires exact digest, reviewer, source, date and assessments"
        )
    reports, validations = [], []
    seen = set()
    for original in snapshots:
        data = deepcopy(original)
        if not isinstance(data.get("profile"), dict) or not _resolved(
            data["profile"].get("subtype")
        ):
            raise ValueError("resolved assessment subtype required")
        # Arithmetic validation remains with the canonical scoring implementation.
        for candidate_index, c in enumerate(data.get("candidates", [])):
            route = c.get("route")
            if route not in routes:
                raise ValueError("evidence route absent from inventory")
            inv = routes[route]
            key = fingerprint(
                {
                    "route": route,
                    "profile": data.get("profile"),
                    "policy": data.get("policy_version"),
                    "inventory": data.get("inventory_version"),
                    "evidence": data.get("evidence_snapshot"),
                }
            )
            if key in seen:
                raise ValueError("duplicate assessment scope")
            seen.add(key)
            reasons = []
            from .scoring_matrices import fact_projection

            facts = fact_projection(inv.get("facts", {}))
            if any(f["status"] == "CONFLICTING" for f in facts.values()):
                reasons.append("INVENTORY_FACT_CONFLICT")
            fp = c.get("fingerprint", {})
            if not isinstance(fp, dict):
                raise TypeError("fingerprint must be an object")
            missing = [
                f for f in FINGERPRINT_FIELDS if not _resolved(fp.get(f))
            ]
            if missing:
                reasons.append("FINGERPRINT_INCOMPLETE")
            if any(c.get(f) != inv.get(f) for f in ("model", "provider")) or any(
                fp.get(f) != inv.get(f)
                for f in ("model_revision", "serving_configuration")
            ):
                reasons.append("IDENTITY_OR_SERVING_MISMATCH")
            attestation = review["assessments"].get(key, {}) if review else {}
            if not attestation.get("evidence_references"):
                reasons.append("TRUSTED_REVIEW_MISSING")
            conflicts = c.get("conflicts", [])
            if not isinstance(conflicts, list):
                raise TypeError("conflicts must be a list")
            if conflicts or c.get("conflict") is not False:
                reasons.append("EVIDENCE_CONFLICT")
            usable = not reasons
            adjudicated = (
                usable and attestation.get("valid") is True and c.get("valid") is True
            )
            # No affirmative/negative capability assertion acquires authority from
            # the submitted label. An unsupported claim also needs adjudication.
            reviewed_caps = attestation.get("capabilities", {}) if adjudicated else {}
            c["capabilities"] = {
                name: state if reviewed_caps.get(name) == state else "UNVERIFIED"
                for name, state in c.get("capabilities", {}).items()
            }
            for flag in (
                "independent",
                "valid",
                "representative",
                "role_evidence",
                "mode_evidence",
            ):
                c[flag] = (
                    usable and attestation.get(flag) is True and c.get(flag) is True
                )
            c["conflict"] = (
                True
                if conflicts
                or any(f["status"] == "CONFLICTING" for f in facts.values())
                else c.get("conflict")
            )
            c.pop("operational", None)  # separate exact-boundary review required below
            operational = original["candidates"][candidate_index].get("operational")
            if (
                usable
                and attestation.get("operational") is True
                and operational is not None
            ):
                c["operational"] = deepcopy(operational)
            c["operational_designation"] = inv.get("operational_designation", "UNKNOWN")
            validations.append(
                {
                    "assessment_id": key,
                    "route": route,
                    "profile": data.get("profile"),
                    "evidence_fingerprint": fingerprint(original),
                    "fingerprint": deepcopy(fp),
                    "source": c.get("source"),
                    "provenance": c.get("provenance", "UNKNOWN"),
                    "capability_states": deepcopy(c["capabilities"]),
                    "submitted_capabilities": deepcopy(
                        original["candidates"][candidate_index].get("capabilities", {})
                    ),
                    "review_evidence_references": deepcopy(
                        attestation.get("evidence_references", [])
                    ),
                    "operational_submission": deepcopy(operational),
                    "conflicts": deepcopy(conflicts),
                    "missing_fingerprint_fields": missing,
                    "reasons": reasons,
                    "reviewed": usable,
                }
            )
        # Pairing needs its own adjudication, never just matching scenario labels.
        data["comparison_comparable"] = bool(
            review
            and review.get("comparable_snapshots", {}).get(fingerprint(original))
            is True
        )
        report = assess(data)
        reports.append(report)
    result = {
        "bundle_sha256": digest,
        "purpose": bundle["purpose"],
        "trust": {
            "status": "EXTERNALLY_REVIEWED" if review else "UNREVIEWED",
            "reviewer": review.get("reviewer") if review else None,
            "source": review.get("source") if review else None,
            "reviewed_at": review.get("reviewed_at") if review else None,
            "review_sha256": fingerprint(review) if review else None,
            "semantics": "EXTERNAL_ATTESTATION_NOT_INDEPENDENT_VERIFICATION_BY_INGESTION",
        },
        "advisory_only": True,
        "dispatch_authorized": False,
        "automatic_activation": False,
        "reports": reports,
        "validation": validations,
    }
    from .scoring_matrices import derive_matrices

    result["matrices"] = derive_matrices(result, inventory)
    return json_safe(result)
