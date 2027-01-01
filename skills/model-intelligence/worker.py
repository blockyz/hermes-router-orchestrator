"""Standalone offline CLI for Model Intelligence. No network or active-catalog edits."""

import hashlib
import importlib
import json
import math
import os
import sqlite3
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

MAX_REGISTRY_BYTES = 8 * 1024 * 1024
REGISTRY_FIELDS = (
    "model_id",
    "provider",
    "route_name",
    "upstream_model_id",
    "usage_mode",
    "enabled",
    "removed",
    "retirement_reason",
    "reserved",
    "shared_quota_group",
    "access_policy",
    "approval_required",
    "excluded",
    "verification_status",
    "verified_method",
    "verified_capability",
    "tool_calling",
    "agentic",
    "evidence_source",
    "evaluation",
    "capacity",
    "initial_assessment",
)
INITIAL_ASSESSMENT_FIELDS = (
    "schema_version", "source", "snapshot_sha256", "input_sha256",
    "contract_sha256_lf", "date", "identity_match", "quality", "qualification",
    "historical_interpretation", "historical_check_categories",
    "historical_checks_passed", "historical_checks_total", "historical_checks_unparsed",
    "historical_attempt_count",
)
EVALUATION_FIELDS = (
    "cohort",
    "source",
    "method",
    "capability",
    "valid_until",
    "score",
    "latency_ms",
)
CAPACITY_FIELDS = (
    "observed_at",
    "remaining",
    "rpm",
    "tpm",
    "concurrency",
    "daily_tokens",
    "monthly_requests",
    "quota_scope",
    "reset_window",
    "source",
)
EXPECTED_FIELDS = (
    "upstream_model_id",
    "usage_mode",
    "enabled",
    "removed",
    "reserved",
    "shared_quota_group",
    "access_policy",
    "approval_required",
    "excluded",
    "verification_status",
    "verified_method",
    "verified_capability",
    "tool_calling",
    "agentic",
    "evidence_source",
    "evaluation",
    "capacity",
)


def _safe_scalar(value: Any) -> bool:
    if value is None or type(value) in (str, int, bool):
        return not isinstance(value, str) or len(value) <= 2048
    return type(value) is float and math.isfinite(value)


def _safe_nested(row: dict[str, Any], field: str, allowed: tuple[str, ...]):
    value = row.get(field)
    if not isinstance(value, dict):
        return value if value is None else {"status": "INVALID_SHAPE"}
    result = {}
    invalid = []
    for key in allowed:
        if key not in value:
            continue
        if _safe_scalar(value[key]):
            result[key] = value[key]
        else:
            invalid.append(key)
    if invalid:
        result["invalid_fields"] = invalid
    return result


def _reject_constant(value: str):
    raise ValueError(f"Invalid JSON numeric constant: {value}")


def _configured_registry(home: Path, unique_hook) -> dict[str, Any]:
    """Read the active profile's source registry without exposing credential data."""
    path = home / "skills/model-routing-policy/registry.json"
    if not path.is_file():
        return {"status": "NOT_FOUND", "models": [], "model_count": 0}
    try:
        raw = path.read_bytes()
        if len(raw) > MAX_REGISTRY_BYTES:
            return {"status": "INVALID", "error": "Registry exceeds size limit", "models": []}
        document = json.loads(
            raw, object_pairs_hook=unique_hook, parse_constant=_reject_constant
        )
        rows = document.get("models") if isinstance(document, dict) else None
        if not isinstance(rows, list):
            return {"status": "INVALID", "error": "Registry models must be a list", "models": []}
        models = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                models.append({"order": index, "record_status": "INVALID_SHAPE"})
                continue
            item = {}
            for key in REGISTRY_FIELDS:
                if key not in row:
                    continue
                if key == "evaluation":
                    item[key] = _safe_nested(row, key, EVALUATION_FIELDS)
                elif key == "initial_assessment":
                    item[key] = _safe_nested(row, key, INITIAL_ASSESSMENT_FIELDS)
                elif key == "capacity":
                    item[key] = _safe_nested(row, key, CAPACITY_FIELDS)
                else:
                    value = row[key]
                    if _safe_scalar(value):
                        item[key] = value
                    else:
                        item[key] = {"status": "INVALID_VALUE"}
            identity = item.get("model_id") or item.get("route_name")
            item["model_id"] = identity
            item["order"] = index
            item["record_status"] = (
                "COMPLETE_IDENTITY"
                if isinstance(identity, str)
                and bool(identity.strip())
                and isinstance(item.get("provider"), str)
                and bool(item["provider"].strip())
                else "PARTIAL_IDENTITY"
            )
            item["unknown_fields"] = [field for field in EXPECTED_FIELDS if field not in item]
            models.append(item)
        ids = [mid for item in models if isinstance(mid := item.get("model_id"), str) and mid]
        duplicates = sorted(model for model, count in Counter(ids).items() if count > 1)
        return {
            "status": "AVAILABLE",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "model_count": len(models),
            "duplicate_model_ids": duplicates,
            "models": models,
            "source": "HERMES_HOME/skills/model-routing-policy/registry.json",
            "evaluation_interpretation": (
                "Evaluation fields are displayed as stored registry metadata; they do not "
                "constitute an approved comparative score or ranking."
            ),
        }
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError):
        return {"status": "INVALID", "error": "Registry could not be parsed safely", "models": []}


# Diagnostic vocabulary is deliberately local and finite: never classify error text.
DIAGNOSTIC_FAILURES = frozenset({
    "policy_rejection", "model_unavailable", "quota_exhausted", "rpm_rate_limit",
    "concurrency_saturation", "auth_credential_failure", "network_failure",
    "upstream_timeout", "provider_server_error", "empty_malformed_output",
    "output_truncation", "contract_incompatibility", "quality_validation_failure",
    "dispatch-claim", "tool-blocked", "unknown-outcome",
})
DIAGNOSTIC_BLOCKERS = frozenset({
    "disabled", "retired", "reserved_requires_grant", "quarantined",
    "unknown_access_policy", "empty_access_policy", "invalid_access_policy",
    "unknown_execution_mode", "incompatible_execution_mode", "insufficient_evidence",
    "unavailable_or_incompatible", "unverified_tool_route", "outside_host_inventory",
    "agentic_requires_verified_tools_and_5rpm", "unsupported_task_category",
    "previously_rejected_pool", "main_fallback_not_authorized",
    "previously_rejected_route_or_pool", "different_continuation_route",
    "no_current_route_evidence", "internal_capacity_exceeded", "main_held_in_reserve",
})


def _run_diagnostics(result: dict[str, Any]) -> dict[str, Any]:
    """Project minimum-sufficient metadata; this is not admission or retry consent."""
    report = result.get("report")
    report = report if isinstance(report, dict) else {}
    outputs = report.get("task_outputs")
    outputs = outputs if isinstance(outputs, dict) else {}
    tasks = [item for item in outputs.values() if isinstance(item, dict)]
    attempts = [
        attempt for task in tasks
        for raw in [task.get("attempts")]
        for attempt in (raw if isinstance(raw, list) else [])
        if isinstance(attempt, dict)
    ]
    failures: set[str] = set()
    blockers: set[str] = set()
    for item in [*tasks, *attempts]:
        category = item.get("failure_category")
        if isinstance(category, str) and category in DIAGNOSTIC_FAILURES:
            failures.add(category)
        for field in ("routing", "recovery_routing"):
            routing = item.get(field)
            if not isinstance(routing, dict) or routing.get("capacity") != "NO_ELIGIBLE_MODEL":
                continue
            rejected = routing.get("rejected")
            if not isinstance(rejected, list):
                continue
            for candidate in rejected:
                reasons = candidate.get("reasons") if isinstance(candidate, dict) else None
                if isinstance(reasons, list):
                    blockers.update(reason for reason in reasons
                                    if isinstance(reason, str) and reason in DIAGNOSTIC_BLOCKERS)
    status = result.get("status")
    if not isinstance(status, str) or status not in {
        "SUCCEEDED", "PARTIALLY_SUCCEEDED", "BLOCKED", "FAILED", "CANCELLED",
        "RUNNING", "INCOMPLETE", "UNKNOWN", "UNVERIFIED",
    }:
        status = "UNKNOWN"
    calls = report.get("model_calls")
    unknown = status in {"UNKNOWN", "INCOMPLETE", "RUNNING"} or any(
        item.get("invocation_outcome") in ("UNKNOWN", "UNKNOWN_OUTCOME")
        or item.get("execution_outcome") in ("unknown", "UNKNOWN", "UNKNOWN_OUTCOME")
        or item.get("settlement") in ("UNKNOWN", "UNKNOWN_OUTCOME")
        for item in [*tasks, *attempts]
    )
    settlements = report.get("settlement")
    if isinstance(settlements, list):
        unknown = unknown or any(
            isinstance(row, (list, tuple)) and bool(row)
            and row[0] in ("UNKNOWN", "UNKNOWN_OUTCOME") for row in settlements
        )
    return {
        "run_id": result.get("run_id"),
        "status": status,
        "counts": {
            "tasks": len(tasks), "attempts": len(attempts),
            "model_calls": calls if type(calls) is int and calls >= 0 else "UNKNOWN",
            "blocked_tasks": sum(task.get("status") == "blocked" for task in tasks),
        },
        "failure_categories": sorted(failures),
        "admission_blockers": sorted(blockers),
        "replay": "PROHIBITED_UNKNOWN_OUTCOME" if unknown else "NOT_AUTHORIZED",
        "next_action": (
            "RECONCILE_WITHOUT_REPLAY" if unknown else
            "REVIEW_RECORDED_ADMISSION_BLOCKERS" if blockers else "INSPECT_RECORDED_EVIDENCE"
        ),
    }


def _native_history(home: Path, options: Any) -> dict[str, Any]:
    """Project native evidence without constructing a bridge or loading plugin hooks."""
    if options is True:
        options = {}
    if not isinstance(options, dict) or options.keys() - {"model", "job", "task", "route", "provider"}:
        raise ValueError("native_history requires true or exact identity filters")
    for value in options.values():
        if not isinstance(value, str) or not value.strip():
            raise ValueError("native_history filters must be nonempty exact identities")
    # Installers place native modules beside the plugin, not inside runtime.
    # A private package path preserves relative imports without executing the
    # plugin __init__ (registration/execution authority is not needed for reads).
    source = Path(__file__).resolve().parents[2] / "desktop_router"
    modules = source if source.is_dir() else home / "plugins/advanced-router-orc"
    package_name = "_model_intelligence_native_history"
    package = types.ModuleType(package_name)
    package.__path__ = [str(modules)]
    sys.modules[package_name] = package
    result = {
        "status": "AVAILABLE", "attempt_count": 0, "attempts": [],
        "quality_score": "NOT_PRODUCED",
        "interpretation": (
            "Descriptive native execution evidence only; not independent comparative "
            "samples, semantic acceptance, scoring, promotion or replay permission."
        ),
    }
    try:
        bridge = importlib.import_module(package_name + ".native_bridge")
    except ModuleNotFoundError as exc:
        if exc.name not in {package_name + ".native_bridge", package_name + ".native"}:
            raise
        result["status"] = "UNAVAILABLE"
        result["reason"] = "Native history modules missing"
        return result
    try:
        attempts = bridge.read_native_history(home / "advanced-router-runtime/router.db")
    except sqlite3.Error:
        result["status"] = "UNAVAILABLE"
        result["reason"] = "Native history database/table missing or unreadable"
        return result
    except json.JSONDecodeError:
        result["status"] = "UNAVAILABLE"
        result["reason"] = "Native history binding JSON malformed"
        return result
    if any(not isinstance(row["binding"], dict) for row in attempts):
        result["status"] = "UNAVAILABLE"
        result["reason"] = "Native history binding must be an object"
        return result
    rows = [row for row in attempts
            if all(row["binding"].get(key) == value for key, value in options.items())]
    result.update(attempt_count=len(rows), attempts=rows)
    return result


def main():
    home = Path(os.environ["HERMES_HOME"]).resolve()
    runtime = Path(__file__).resolve().parents[2]
    if runtime == home:
        runtime = home / "plugins/advanced-router-orc/runtime"
    sys.path.insert(0, str(runtime))
    from router.intelligence import query
    from router.liveness import _unique as reject_duplicate_keys

    db = home / "advanced-router-runtime/router.db"
    request = json.loads(sys.stdin.read(), object_pairs_hook=reject_duplicate_keys)
    if not isinstance(request, dict) or len(request) != 1:
        raise ValueError("Exactly one Model Intelligence operation is required")
    if set(request) & {"approve_version", "activate_version", "rollback_to"}:
        raise ValueError("Use a trusted operator console, not Skill input")
    if set(request) & {"register_provider", "propose_change"}:
        db.parent.mkdir(parents=True, exist_ok=True)
    if "native_history" in request:
        result = _native_history(home, request["native_history"])
    elif request.get("inventory") is True and not db.is_file():
        result = {"ledger": "UNAVAILABLE", "catalog": None, "pending": None}
    else:
        result = query(str(db), request)
    if request.get("inventory") is True:
        result["configured_registry"] = _configured_registry(home, reject_duplicate_keys)
    if "inspect_run" in request:
        result["diagnostics"] = _run_diagnostics(result)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
