"""Synthetic host inputs for isolated product and Hook tests."""

import hashlib
import json
import time

import pytest


@pytest.fixture(autouse=True, scope="session")
def offline_routes(tmp_path_factory):
    directory = tmp_path_factory.mktemp("hermes-routes")
    models = {}
    for provider, names in {
        "local-deterministic": "wp2a-local-deterministic",
        "backup": "z-backup",
        "alternate": "a",
        "other": "b z",
        "test-provider": "test-model-coding test-model-debug test-model-provisional disabled-model retired-model",
        "provider-A": "model-A model-reserved model-verified model-provisional model-active model-retired model-disabled model-oneshot test-model model-coding model-agentic",
        "provider-B": "model-B",
        "provider-debug": "model-debug",
        "p": "test-verified test-provisional test-reserved test-disabled",
    }.items():
        models.update(dict.fromkeys(names.split(), provider))
    options = {name: name for name in models}
    providers = dict.fromkeys(models.values(), True)
    state = {
        "observed_at": int(time.time()),
        "providers": providers,
        "models": models,
        "options": options,
    }
    with pytest.MonkeyPatch.context() as patch:
        for key, body in [
            ("HERMES_CONFIG", options),
            ("ROUTER_PROVIDER_CONFIG", providers),
        ]:
            path = directory / key
            path.write_text(json.dumps(body))
            state[key] = hashlib.sha256(path.read_bytes()).hexdigest()
            patch.setenv(key, str(path))
        source = directory / "state.json"
        source.write_text(json.dumps(state))
        patch.setenv("HERMES_ROUTE_STATE", str(source))
        patch.setenv("HERMES_SHADOW_LOG", str(directory / "shadow.json"))
        yield source
