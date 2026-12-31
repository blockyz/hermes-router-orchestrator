"""Inventory qualification is attributable, never inferred from native availability."""
import json
import sqlite3
import time

import pytest

from desktop_router.native_inventory import prepare
from router.scheduler import TaskContract


def row():
    return {
        'model_id': 'worker', 'provider': 'provider', 'enabled': True,
        'verification_status': 'verified', 'tool_calling': True, 'verified_method': 'AGENTIC',
        'verified_capability': 'REVIEW', 'verified_task_class': 'review',
        'shared_quota_group': 'pool', 'evidence_source': 'contained review observation',
        'capacity': {'observed_at': int(time.time()), 'remaining': 100, 'rpm': 5,
                     'source': 'contained', 'allocation_type': 'rolling-local'},
        'native_binding': {'provider': 'provider', 'model': 'worker', 'route': 'route',
                           'rate_evidence': 'contained rate observation'},
    }


def write_catalog(tmp_path, rows):
    path = tmp_path / 'catalog.json'
    path.write_text(json.dumps({'models': rows}), encoding='utf-8')
    return path


def test_capability_is_explicit_not_universal_coding(tmp_path):
    catalog = write_catalog(tmp_path, [row()])
    scheduler, _ = prepare(catalog, tmp_path / 'router.db')
    coding = scheduler.schedule(TaskContract(capability='ROUTINE_CODING', task_class='coding'), 'job', 'code')
    assert coding.selected_model is None
    review = scheduler.schedule(TaskContract(capability='REVIEW', task_class='review'), 'job', 'review')
    assert review.selected_model == 'worker'


def test_missing_suitability_does_not_invent_coding(tmp_path):
    item = row()
    del item['verified_capability']
    del item['verified_task_class']
    scheduler, bindings = prepare(write_catalog(tmp_path, [item]), tmp_path / 'router.db')
    assert bindings == {}
    assert scheduler.schedule(TaskContract(capability='ROUTINE_CODING', task_class='coding'), 'job', 't').selected_model is None


def test_refresh_invalidates_old_capability_without_erasing_history(tmp_path):
    catalog = write_catalog(tmp_path, [row()])
    db_path = tmp_path / 'router.db'
    prepare(catalog, db_path)
    changed = row()
    changed.update(verified_capability='ARCHITECTURE', verified_task_class='architecture')
    write_catalog(tmp_path, [changed])
    scheduler, _ = prepare(catalog, db_path)
    assert scheduler.schedule(TaskContract(capability='REVIEW', task_class='review'), 'job', 't').selected_model is None
    with sqlite3.connect(db_path) as db:
        assert db.execute("SELECT evidence_state FROM capability_evidence WHERE task_class='review'").fetchone() == ('UNVERIFIED',)

@pytest.mark.parametrize('field', ['rate_evidence', 'provider', 'model', 'route'])
@pytest.mark.parametrize('value', ['UNKNOWN', ' unknown ', '', None, 1])
def test_unresolved_binding_is_ineligible(tmp_path, field, value):
    item = row()
    item['native_binding'][field] = value
    _, bindings = prepare(write_catalog(tmp_path, [item]), tmp_path / 'router.db')
    assert bindings == {}


def test_revocation_clears_stale_live_evidence(tmp_path):
    catalog = write_catalog(tmp_path, [row()])
    db_path = tmp_path / 'router.db'
    prepare(catalog, db_path)
    write_catalog(tmp_path, [])
    prepare(catalog, db_path)
    with sqlite3.connect(db_path) as db:
        assert db.execute('SELECT live FROM catalog').fetchone() == (0,)
        assert db.execute('SELECT evidence_state FROM capability_evidence').fetchone() == ('UNVERIFIED',)

@pytest.mark.parametrize('change', ['revoked', 'capacity', 'duplicate'])
def test_changes_after_prepare_fail_closed(tmp_path, change):
    item = row()
    catalog = write_catalog(tmp_path, [item])
    scheduler, _ = prepare(catalog, tmp_path / 'router.db')
    if change == 'revoked':
        item['enabled'] = False
    elif change == 'capacity':
        item['capacity']['rpm'] = 1
    write_catalog(tmp_path, [item, item] if change == 'duplicate' else [item])
    decision = scheduler.schedule(TaskContract(capability='REVIEW', task_class='review'), 'job', 't')
    assert decision.selected_model is None
