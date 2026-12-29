"""Offline admission evidence. Host publishes a trusted, short-lived projection.
No discovery, route selection, configuration writes or provider probes here.
"""

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate route state key")
        result[key] = value
    return result


def snapshot() -> dict[str, Any]:
    try:
        data = json.loads(
            Path(os.environ["HERMES_ROUTE_STATE"]).read_bytes(),
            object_pairs_hook=_unique,
        )
        stamp = data["observed_at"]
        if type(stamp) is not int or not 0 <= time.time() - stamp <= 300:
            return {}
        for key in ("HERMES_CONFIG", "ROUTER_PROVIDER_CONFIG"):
            if (
                hashlib.sha256(Path(os.environ[key]).read_bytes()).hexdigest()
                != data[key]
            ):
                return {}
        if not all(
            isinstance(data[key], dict) for key in ("providers", "options", "models")
        ):
            return {}
        if any(
            not isinstance(v, str) or not v.strip()
            for key in ("options", "models")
            for v in data[key].values()
        ):
            return {}
        return data
    except (KeyError, OSError, TypeError, ValueError, RecursionError):
        return {}


def live(state, provider, model) -> bool:
    if "allocations" in state:
        pool = state.get("bindings", {}).get(model)
        limit = state["allocations"].get(pool)
        if not limit:
            return False
        age = time.time() - limit["observed_at"]
        if age < 0 or (limit.get("local_policy") is not True and age >= 300):
            return False
    return bool(
        provider
        and model
        and state.get("providers", {}).get(provider) is True
        and state.get("models", {}).get(model) == provider
    )


def sync_options(options, state):
    """Filter proposed option->model pairs. Never add or rename a route."""
    return {
        key: model
        for key, model in options.items()
        if live(state, state.get("models", {}).get(model), model)
    }
