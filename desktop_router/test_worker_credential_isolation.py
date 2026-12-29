"""A separate Main provider must never lend credentials to the Worker."""
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

from desktop_router import KEY, launch


def test_remote_main_without_explicit_worker_key_cannot_launch(tmp_path, monkeypatch):
    monkeypatch.delenv(KEY, raising=False)
    resolve = Mock(side_effect=AssertionError('unrelated Main credential resolution'))
    monkeypatch.setitem(sys.modules, 'hermes_cli.config', SimpleNamespace(
        load_config=lambda: {'model': {'default': 'sol xi', 'provider': 'custom',
                                      'base_url': 'https://main.invalid/v1'}},
        get_env_value=lambda key: None))
    monkeypatch.setitem(sys.modules, 'hermes_cli.runtime_provider', SimpleNamespace(
        resolve_runtime_provider=resolve))
    monkeypatch.setitem(sys.modules, 'hermes_constants', SimpleNamespace(
        get_hermes_home=lambda: tmp_path))
    run = Mock()
    monkeypatch.setattr('desktop_router.subprocess.run', run)
    assert 'error' in json.loads(launch({'task': 'test', 'contract': {}}, 'origin'))
    resolve.assert_not_called()
    run.assert_not_called()


def test_remote_main_with_named_worker_credential_loader(tmp_path, monkeypatch):
    monkeypatch.delenv(KEY, raising=False)
    lookup = Mock(return_value='fixture-worker-key')
    resolve = Mock(side_effect=AssertionError('unrelated Main credential resolution'))
    monkeypatch.setitem(sys.modules, 'hermes_cli.config', SimpleNamespace(
        load_config=lambda: {'model': {'default': 'sol xi', 'provider': 'custom',
                                      'base_url': 'https://main.invalid/v1'}},
        get_env_value=lookup))
    monkeypatch.setitem(sys.modules, 'hermes_cli.runtime_provider', SimpleNamespace(
        resolve_runtime_provider=resolve))
    monkeypatch.setitem(sys.modules, 'hermes_constants', SimpleNamespace(
        get_hermes_home=lambda: tmp_path))
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout='{"status":"BLOCKED"}'))
    monkeypatch.setattr('desktop_router.subprocess.run', run)
    assert json.loads(launch({'task': 'test', 'contract': {}}, 'origin')) == {'status': 'BLOCKED'}
    lookup.assert_called_once_with(KEY)
    resolve.assert_not_called()
    assert run.call_args.kwargs['env'][KEY] == 'fixture-worker-key'
    assert run.call_args.kwargs['env']['ROUTER_MAIN_MODEL'] == 'sol xi'
