"""Standalone offline CLI for Model Intelligence. No network or active-catalog edits."""

import hashlib
import json
import math
import os
import sys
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
        ids = [identity for item in models if isinstance((identity := item.get("model_id")), str) and identity.strip()]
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
    if "register_provider" in request:
        db.parent.mkdir(parents=True, exist_ok=True)
    if request.get("inventory") is True and not db.exists():
        # The file inventory exists independently of any execution history.
        result = {"ledger_status": "NOT_FOUND", "catalog": None, "pending": None}
    else:
        result = query(db, request)
    if request.get("inventory") is True:
        result["configured_registry"] = _configured_registry(home, reject_duplicate_keys)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
