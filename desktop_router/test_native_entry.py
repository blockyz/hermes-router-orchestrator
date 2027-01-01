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
    *[{'native': True, 'profile': {'capability': 'REVIEW', 'task_class': 'review', **extra}}
      for extra in (
          {'fallback_policy': 'exhaust'}, {'allow_main': True},
          {'allowed_execution_adapters': ['ONE_SHOT']}, {'dependencies': ['unaccepted']},
          {'task_id': 'planner-owned'}, {'parent_request_id': 'other'},
          {'objective': 'substituted'}, {'settlement_verifier': True},
          {'tools': 'shell'}, {'required_tools': [1]}, {'constraints': []},
          {'context_budget': True}, {'context_budget': 0},
          {'required_repository_access': 1}, {'risk_level': 'UNKNOWN'},
          {'acceptance_criteria': None}, {'verification': {}},
          {'acceptance_criteria_structured': ['invalid']}, {'expected_artifacts': [1]},
          {'constraints': {'not_json': object()}}, {'constraints': {'nonfinite': float('nan')}},
      )],
])
def test_native_profile_cannot_grant_route_or_omit_requirements(contract):
    from desktop_router.native_entry import native_contract

    assert native_contract(contract) is False


@pytest.mark.parametrize('field', ['required_context_tokens', 'required_output_tokens'])
@pytest.mark.parametrize('value', [None, True, False, 0, -1, 1.5, '8192', [], {}])
def test_native_explicit_fit_requirements_reject_nonpositive_nonintegers(field, value):
    from desktop_router.native_entry import native_contract

    assert native_contract({'native': True, 'profile': {
        'capability': 'REVIEW', 'task_class': 'review', field: value}}) is False


@pytest.mark.parametrize('field', ['required_context_tokens', 'required_output_tokens'])
@pytest.mark.parametrize('value', [1, 8192])
def test_native_explicit_fit_requirement_schema_and_validation(field, value):
    from desktop_router.native_entry import PROFILE_SCHEMA, native_contract

    assert PROFILE_SCHEMA['properties'][field] == {'type': 'integer', 'minimum': 1}
    assert native_contract({'native': True, 'profile': {
        'capability': 'REVIEW', 'task_class': 'review', field: value}}) is True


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


def test_native_descriptive_requirements_reach_scheduler_and_child(tmp_path):
    """The public intake must not discard acceptance, tools or routing constraints."""
    from dataclasses import asdict

    from desktop_router.native_entry import invoke
    from desktop_router.test_native_runtime import runtime

    # Reuse the real Scheduler/SQLite fixture without a provider call.
    with pytest.MonkeyPatch.context() as monkeypatch:
        db, scheduler, service, calls, bindings, state = runtime.__wrapped__(tmp_path, monkeypatch)
        import sqlite3

        from router.requirement_evidence import install_requirement_evidence

        state['routes'] = {'worker': 'route'}
        with sqlite3.connect(db) as conn:
            assert install_requirement_evidence(
                conn, model_id='worker', provider='provider', upstream_model_id='worker',
                route='route', adapter='AGENTIC', capability_group='ROUTINE_CODING',
                task_class='coding', evidence={
                    'state': 'VERIFIED', 'source': 'contained independent capability fixture',
                    'valid_until': int(time.time()) + 3600, 'context_tokens': 65536,
                    'tools': ['read'], 'repository_access': True})
        seen = []
        schedule = scheduler.schedule
        scheduler.schedule = lambda c, *a: (seen.append(c), schedule(c, *a))[1]
        profile = {
            'capability': 'ROUTINE_CODING', 'task_class': 'coding',
            'acceptance_criteria': 'All independent checks pass',
            'acceptance_criteria_structured': [{'description': 'Keep UNKNOWN fenced', 'mandatory': True}],
            'tools': ['read'], 'required_tools': ['read'],
            'constraints': {'original_input': ['reference'], 'scope': 'description, not permission'},
            'expected_artifacts': ['report'], 'verification': 'independent tests',
            'required_repository_access': True, 'side_effect_scope': 'read-only',
            'output_kind': 'report', 'risk_level': 'high', 'context_budget': 65536,
        }
        result = invoke(service, scheduler, bindings,
                        {'task': 'work', 'contract': {'native': True, 'profile': profile}},
                        db_path=db, session_id='parent', invocation_id='job')
        assert result['execution_status'] == 'SUCCEEDED'
        assert len(seen) == 1
        checked = asdict(seen[0])
        assert all(checked[key] == value for key, value in profile.items())
        assert checked['parent_request_id'] == 'job'
        assert checked['objective'] == 'work'
        assert checked['allowed_execution_adapters'] == ['AGENTIC']
        envelope = json.loads(calls[0]['context'])
        assert envelope['task_contract'] == checked
        assert envelope['authority'] == 'DESCRIPTIVE_ONLY_NOT_PERMISSION'
        assert 'tools' not in calls[0] and 'permissions' not in calls[0]
        assert result['settlement_status'] == 'UNKNOWN'
        assert result['fallback_eligible'] is False
        assert checked['required_context_tokens'] == 65536
        assert 'qualification_limitations' not in result
