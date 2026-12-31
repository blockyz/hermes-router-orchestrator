"""Exercise the registered native tool with real inventory/Scheduler/SQLite."""
import json
import sys
import time
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize('contract', [
    {'native': True, 'profile': None},
    {'native': True, 'profile': {}},
    {'native': True, 'profile': {'capability': 'REVIEW', 'task_class': 'UNKNOWN'}},
    {'native': True, 'profile': {'capability': 'REVIEW', 'task_class': 'review', 'route': 'worker'}},
    {'native': True, 'route': 'worker'},
    {'native': 1},
])
def test_native_profile_cannot_grant_route_or_omit_requirements(contract):
    from desktop_router.native_entry import native_contract

    assert native_contract(contract) is False


@pytest.mark.parametrize('profile', [None, {'capability': 'REVIEW', 'task_class': 'review'}])
def test_registered_native_tool_does_not_spawn_http_worker(tmp_path, monkeypatch, profile):
    import desktop_router as plugin

    catalog = tmp_path / 'skills/model-routing-policy/registry.json'
    catalog.parent.mkdir(parents=True)
    catalog.write_text(json.dumps({'models': [{
        'model_id': 'worker', 'provider': 'provider', 'enabled': True,
        'verification_status': 'verified', 'tool_calling': True, 'verified_method': 'AGENTIC',
        'verified_capability': profile['capability'] if profile else 'ROUTINE_CODING',
        'verified_task_class': profile['task_class'] if profile else 'coding',
        'shared_quota_group': 'pool', 'evidence_source': 'contained native fixture',
        'capacity': {'observed_at': int(time.time()), 'remaining': 100, 'rpm': 5,
                     'concurrency': 1, 'source': 'contained', 'allocation_type': 'rolling-local'},
        'native_binding': {'provider': 'provider', 'model': 'worker', 'route': 'route',
                           'rate_evidence': 'contained transport rate test'},
    }]}))
    monkeypatch.setitem(sys.modules, 'hermes_constants', SimpleNamespace(get_hermes_home=lambda: tmp_path))
    monkeypatch.setitem(sys.modules, 'approval.context', SimpleNamespace(current_tool_call_id=lambda: 'call'))
    hooks, tools, launched = {}, {}, []
    handle = {}

    def launch(request):
        launched.append(request)
        handle.update({k: request[k] for k in ('provider', 'model', 'parent_session_id', 'correlation_id')})
        handle.update(subagent_id='child', contract_version=1)
        return handle

    ctx = SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                          register_tool=lambda **kw: tools.update(kw),
                          subagent_lifecycle=SimpleNamespace(launch=launch, wait=lambda _: None,
                              result=lambda _: {'handle': handle, 'ready': True, 'terminal_state': 'SUCCEEDED',
                                                'summary': 'native delivery'}))
    plugin.register(ctx)
    args = {'task': 'deliver through native lifecycle', 'contract': {'native': True}}
    if profile:
        args['contract']['profile'] = profile
    ids = {'session_id': 'parent', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message='/advanced-router-orc --native deliver', **ids)
    assert hooks['pre_tool_call']('advanced_router_run', args, **ids) is None
    response = json.loads(tools['handler'](args, session_id='parent'))
    assert response['execution_status'] == 'SUCCEEDED', response
    assert response['acceptance_status'] == 'UNVERIFIED'
    assert response['summary'] == 'native delivery'
    assert len(launched) == 1
