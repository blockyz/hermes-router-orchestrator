"""Single-provider staging only. JSON subset of YAML, trusted private directory."""

import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

from router.liveness import _unique
from router.sync_models import eligible_routes

FILES = {
    "HERMES_CONFIG": "config.yaml",
    "ROUTER_PROVIDER_CONFIG": "provider.json",
    "HERMES_ROUTE_STATE": "routes.json",
    "HERMES_ROUTER_DB": "router.db",
    "HERMES_SHADOW_LOG": "shadow.json",
    "STAGE_APPROVALS": "approval.db",
}


def bind(home):
    if not home.is_absolute() or home.resolve() != home:
        raise ValueError("Expected canonical staging home")
    return {k: str(home / v) for k, v in FILES.items()}


def publish(home):
    paths = bind(home)
    for key, path in paths.items():
        if os.environ.get(key) != path or Path(path).resolve() != Path(path):
            raise ValueError("Unbound staging path")
    state = {"observed_at": int(time.time())}

    def read(key):
        raw = Path(paths[key]).read_bytes()
        state[key] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw, object_pairs_hook=_unique)

    try:
        cfg = read("HERMES_CONFIG")
        provider = read("ROUTER_PROVIDER_CONFIG")
        models = provider["models"]
        enabled = provider["enabled"]
        options = cfg["delegation"]["backends"]["model_map"]["options"]
        if (
            provider["provider"] != "loopback"
            or not isinstance(enabled, bool)
            or not isinstance(models, list)
            or len(set(models)) != len(models)
            or not isinstance(options, list)
            or not options
        ):
            raise ValueError("Invalid catalog")
        bindings = {}
        for row in options:
            name, model = row["name"], row["model"]
            if (
                row["provider"] != "loopback"
                or name in bindings
                or model in bindings.values()
            ):
                raise ValueError("Ambiguous option")
            bindings[name] = model
        if not all(
            isinstance(s, str) and s.strip() == s and s
            for s in [*models, *bindings, *bindings.values()]
        ):
            raise ValueError("Invalid name")
    except (TypeError, KeyError) as e:
        raise ValueError("Malformed catalog") from e
    state.update(
        providers={"loopback": enabled},
        models=dict.fromkeys(models, "loopback"),
        options=bindings,
    )
    atomic(Path(paths["HERMES_ROUTE_STATE"]), state)
    return cfg


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(json.dumps(data, allow_nan=False).encode())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def sync(registry, write):
    models = [row["model_id"] for row in registry["models"]]
    if len(set(models)) != len(models):
        raise ValueError("Ambiguous registry model")
    routes = eligible_routes(registry)
    if not routes:
        raise ValueError("No approved routes; refusing write")
    write(routes)
