"""Native requirement intake must qualify before any child launch."""
import sqlite3
import time

import pytest

from desktop_router.native_entry import invoke
from desktop_router.native_inventory import prepare
from desktop_router.test_native_inventory import row, write_catalog
from desktop_router.test_native_runtime import runtime  # noqa: F401
from router.scheduler import TaskContract


@pytest.mark.parametrize('requirement', [
    {'context_budget': 65536},
    {'required_context_tokens': 65536},
    {'required_output_tokens': 8192},
    {'required_repository_access': True},
    {'required_tools': ['read']},
    {'tools': ['read']},
])
def test_missing_route_requirement_evidence_blocks_child(runtime, requirement):  # noqa: F811
    db, scheduler, service, calls, bindings, _ = runtime
    report = invoke(service, scheduler, bindings,
                    {'task': 'work', 'contract': {'native': True, 'profile': {
                        'capability': 'ROUTINE_CODING', 'task_class': 'coding', **requirement}}},
                    db_path=db, session_id='parent', invocation_id='requirements-job')
    assert report['status'] == 'BLOCKED'
    assert report['managed_ready'] is False
    assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)


@pytest.mark.parametrize(('budget', 'explicit', 'evidence_tokens', 'eligible'), [
    (32768, 65536, 32768, False),
    (65536, 32768, 32768, False),
    (32768, 65536, 65536, True),
    (65536, 32768, 65536, True),
])
def test_public_context_alias_uses_strongest_requirement(
        runtime, budget, explicit, evidence_tokens, eligible):  # noqa: F811
    import json

    from router.requirement_evidence import install_requirement_evidence

    db, scheduler, service, calls, bindings, state = runtime
    state['routes'] = {'worker': 'route'}
    with sqlite3.connect(db) as conn:
        assert install_requirement_evidence(
            conn, model_id='worker', provider='provider', upstream_model_id='worker',
            route='route', adapter='AGENTIC', capability_group='ROUTINE_CODING',
            task_class='coding', evidence={**proof(), 'context_tokens': evidence_tokens})
    report = invoke(service, scheduler, bindings,
                    {'task': 'work', 'contract': {'native': True, 'profile': {
                        'capability': 'ROUTINE_CODING', 'task_class': 'coding',
                        'context_budget': budget, 'required_context_tokens': explicit}}},
                    db_path=db, session_id='parent', invocation_id='context-job')
    if eligible:
        assert report['execution_status'] == 'SUCCEEDED'
        checked = json.loads(calls[0]['context'])['task_contract']
        assert checked['context_budget'] == budget
        assert checked['required_context_tokens'] == max(budget, explicit)
    else:
        assert report['status'] == 'BLOCKED'
        assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (int(eligible),)


@pytest.mark.parametrize(('route', 'output_tokens', 'eligible'), [
    ('route', 8192, True), ('route', 8191, False), ('other-route', 8192, False),
])
def test_public_output_requirement_needs_exact_sufficient_proof(
        runtime, route, output_tokens, eligible):  # noqa: F811
    import json

    from router.requirement_evidence import install_requirement_evidence

    db, scheduler, service, calls, bindings, state = runtime
    state['routes'] = {'worker': 'route'}
    with sqlite3.connect(db) as conn:
        assert install_requirement_evidence(
            conn, model_id='worker', provider='provider', upstream_model_id='worker',
            route=route, adapter='AGENTIC', capability_group='ROUTINE_CODING',
            task_class='coding', evidence={**proof(), 'output_tokens': output_tokens})
    report = invoke(service, scheduler, bindings,
                    {'task': 'work', 'contract': {'native': True, 'profile': {
                        'capability': 'ROUTINE_CODING', 'task_class': 'coding',
                        'required_output_tokens': 8192, 'required_context_tokens': 65536}}},
                    db_path=db, session_id='parent', invocation_id='output-job')
    if eligible:
        assert report['execution_status'] == 'SUCCEEDED'
        assert len(calls) == 1
        checked = json.loads(calls[0]['context'])['task_contract']
        assert checked['required_output_tokens'] == 8192
        assert checked['required_context_tokens'] == 65536
        assert 'max_tokens' not in calls[0] and 'max_output_tokens' not in calls[0]
        assert report['settlement_status'] == 'UNKNOWN'
        assert report['fallback_eligible'] is False
    else:
        assert report['status'] == 'BLOCKED'
        assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (int(eligible),)


def proof():
    return {'state': 'VERIFIED', 'source': 'contained capability observation',
            'valid_until': int(time.time()) + 3600, 'context_tokens': 65536,
            'output_tokens': 8192, 'tools': ['read'], 'repository_access': True}


def required():
    return TaskContract(capability='REVIEW', task_class='review', required_tools=['read'],
                        required_context_tokens=65536, required_output_tokens=8192,
                        required_repository_access=True)


def test_native_provider_mismatch_does_not_project_or_qualify(tmp_path):
    item = row()
    item['requirement_evidence'] = proof()
    item['native_binding']['provider'] = 'other-provider'
    db = tmp_path / 'router.db'
    scheduler, bindings = prepare(write_catalog(tmp_path, [item]), db)
    assert bindings == {}
    assert scheduler.schedule(required(), 'job', 'task').selected_model is None
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM capability_evidence').fetchone() == (0,)


def test_prepared_native_inventory_projects_exact_requirement_evidence(tmp_path):
    item = row()
    item['requirement_evidence'] = proof()
    scheduler, _ = prepare(write_catalog(tmp_path, [item]), tmp_path / 'router.db')
    assert scheduler.schedule(required(), 'job', 'task').selected_model == 'worker'


@pytest.mark.parametrize('change', ['removed-proof', 'route', 'upstream', 'expired'])
def test_changed_requirement_evidence_revokes_prepared_eligibility(tmp_path, change):
    item = row()
    item['requirement_evidence'] = proof()
    catalog = write_catalog(tmp_path, [item])
    db = tmp_path / 'router.db'
    scheduler, _ = prepare(catalog, db)
    assert scheduler.schedule(required(), 'job', 'before').selected_model == 'worker'
    if change == 'removed-proof':
        del item['requirement_evidence']
    elif change == 'route':
        item['native_binding']['route'] = 'changed-route'
    elif change == 'upstream':
        item['native_binding']['model'] = 'changed-upstream'
    else:
        item['requirement_evidence']['valid_until'] = 1
    write_catalog(tmp_path, [item])
    assert scheduler.schedule(required(), 'job', 'after').selected_model is None
    if change in {'removed-proof', 'expired'}:
        refreshed, _ = prepare(catalog, db)
        assert refreshed.schedule(required(), 'job', 'refresh').selected_model is None
        with sqlite3.connect(db) as conn:
            assert conn.execute('SELECT count(*) FROM route_requirement_evidence').fetchone() == (0,)
