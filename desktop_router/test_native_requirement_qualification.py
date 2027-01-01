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
