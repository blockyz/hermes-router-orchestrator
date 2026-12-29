"""Host proxy credentials follow supported runtime resolution, never model names."""

import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from desktop_router import BASE, KEY, launch


@pytest.mark.parametrize("provider", ["custom", "cli-proxy"])
def test_launch_local_proxy_runtime(tmp_path, monkeypatch, provider):
    config = SimpleNamespace(
        load_config=lambda: {"model": {"default": "configured-main", "provider": provider, "base_url": BASE,
                                      **({"key_env": KEY} if provider == "cli-proxy" else {})}},
        get_env_value=lambda key: "fixture-local-key" if provider == "cli-proxy" else None,
    )
    resolve = Mock(return_value={"base_url": BASE, "api_key": "fixture-local-key", "provider": "custom"})
    monkeypatch.setitem(sys.modules, "hermes_cli.config", config)
    monkeypatch.setitem(sys.modules, "hermes_cli.runtime_provider", SimpleNamespace(resolve_runtime_provider=resolve))
    monkeypatch.setitem(sys.modules, "hermes_constants", SimpleNamespace(get_hermes_home=lambda: tmp_path))
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout='{"status":"BLOCKED"}'))
    monkeypatch.setattr("desktop_router.subprocess.run", run)
    result = json.loads(launch({"task": "fixture", "contract": {}}, "origin", main_model="session-main"))
    assert result == {"status": "BLOCKED"}
    assert run.call_args.kwargs["env"][KEY] == "fixture-local-key"
    assert run.call_args.kwargs["env"]["ROUTER_MAIN_MODEL"] == "session-main"
    if provider == "custom":
        resolve.assert_called_once_with(requested="custom", explicit_base_url=BASE, target_model="session-main")
    else:
        resolve.assert_not_called()


@pytest.mark.parametrize("base_url", [BASE, "https://main-provider.invalid/v1"])
def test_launch_explicit_local_proxy_environment(tmp_path, monkeypatch, base_url):
    monkeypatch.setitem(sys.modules, "hermes_cli.config", SimpleNamespace(
        load_config=lambda: {"model": {"default": "main", "provider": "custom", "base_url": base_url}},
        get_env_value=lambda key: None,
    ))
    resolve = Mock(side_effect=AssertionError("explicit credential must not be replaced"))
    monkeypatch.setitem(sys.modules, "hermes_cli.runtime_provider", SimpleNamespace(resolve_runtime_provider=resolve))
    monkeypatch.setitem(sys.modules, "hermes_constants", SimpleNamespace(get_hermes_home=lambda: tmp_path))
    monkeypatch.setenv(KEY, "explicit-fixture-key")
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout='{"status":"BLOCKED"}'))
    monkeypatch.setattr("desktop_router.subprocess.run", run)
    assert json.loads(launch({"task": "fixture", "contract": {}}, "origin")) == {"status": "BLOCKED"}
    assert run.call_args.kwargs["env"][KEY] == "explicit-fixture-key"
    resolve.assert_not_called()


@pytest.mark.parametrize("runtime", [
    {"base_url": "https://remote.invalid/v1", "api_key": "fixture"},
    {"base_url": BASE, "api_key": ""},
    {"base_url": BASE, "api_key": None},
])
def test_launch_rejects_unbound_runtime(tmp_path, monkeypatch, runtime):
    monkeypatch.setitem(sys.modules, "hermes_cli.config", SimpleNamespace(
        load_config=lambda: {"model": {"default": "main", "provider": "custom", "base_url": BASE}},
        get_env_value=lambda key: None,
    ))
    monkeypatch.setitem(sys.modules, "hermes_cli.runtime_provider", SimpleNamespace(resolve_runtime_provider=lambda **kw: runtime))
    monkeypatch.setitem(sys.modules, "hermes_constants", SimpleNamespace(get_hermes_home=lambda: tmp_path))
    run = Mock()
    monkeypatch.setattr("desktop_router.subprocess.run", run)
    assert "error" in json.loads(launch({"task": "fixture", "contract": {}}, "origin"))
    run.assert_not_called()
