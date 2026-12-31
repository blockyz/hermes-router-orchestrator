"""Claim revalidates route identity, not merely the still-open shared pool."""
import json
import sqlite3
from contextlib import closing
from copy import deepcopy

import pytest

from desktop_router.native_inventory import prepare
from desktop_router.test_native_inventory import row
from router.capacity import available
from router.scheduler import TaskContract


def _reserved(tmp_path):
    selected = row()
    sibling = deepcopy(selected)
    sibling['model_id'] = 'sibling'
    sibling['provider'] = 'sibling-provider'
    sibling['native_binding']['provider'] = 'sibling-provider'
    sibling['native_binding']['model'] = 'sibling'
    catalog = tmp_path / 'catalog.json'
    catalog.write_text(json.dumps({'models': [selected, sibling]}), encoding='utf-8')
    db_path = tmp_path / 'router.db'
    scheduler, _ = prepare(catalog, db_path)
    scheduler.inventory_order = ('worker', 'sibling')
    decision = scheduler.schedule(TaskContract(capability='REVIEW', task_class='review'), 'job', 'task')
    assert decision.selected_model == 'worker'
    reservation = scheduler.create_reservation(decision.quota_identity, 'job', decision.selected_model)
    return scheduler, catalog, db_path, [selected, sibling], reservation['reservation_id']


@pytest.mark.parametrize('change', [
    'removed', 'disabled', 'provider', 'model', 'pool', 'native_provider',
    'native_model', 'native_route', 'duplicate',
])
def test_inventory_revoked_after_reservation_blocks_claim_with_open_pool(tmp_path, change):
    scheduler, catalog, db_path, rows, reservation = _reserved(tmp_path)
    selected = rows[0]
    if change == 'removed':
        rows.pop(0)
    elif change == 'disabled':
        selected['enabled'] = False
    elif change in {'provider', 'model', 'pool'}:
        selected[{'provider': 'provider', 'model': 'model_id', 'pool': 'shared_quota_group'}[change]] = 'rebound'
    elif change == 'duplicate':
        rows.append(deepcopy(selected))
    else:
        selected['native_binding'][change.removeprefix('native_')] = 'rebound'
    catalog.write_text(json.dumps({'models': rows}), encoding='utf-8')
    # The sibling keeps the original allocation valid. A capacity-only claim
    # would dispatch the stale selected binding despite this revocation.
    state = scheduler._state()
    with closing(sqlite3.connect(db_path)) as db:
        assert available(db, 'pool', state['allocations']['pool'], 0)
    with pytest.raises(ValueError, match='Route identity no longer available'):
        scheduler.claim_dispatch(reservation)
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)
        assert db.execute('SELECT status,dispatched_at FROM quota_reservations WHERE id=?',
                          (reservation,)).fetchone() == ('RELEASED', None)

@pytest.mark.parametrize('change', ['provider_disabled', 'model_removed', 'provider_rebound',
                                    'pool_rebound', 'catalog_provider', 'catalog_pool', 'catalog_removed'])
def test_claim_revalidates_current_projection_against_catalog(tmp_path, change):
    scheduler, _, db_path, _, reservation = _reserved(tmp_path)
    state = scheduler._state()
    scheduler._state_provider = lambda: state
    if change == 'provider_disabled':
        state['providers']['provider'] = False
    elif change == 'model_removed':
        del state['models']['worker']
    elif change == 'provider_rebound':
        state['providers']['rebound'] = True
        state['models']['worker'] = 'rebound'
    elif change == 'pool_rebound':
        state['bindings']['worker'] = 'rebound'
        state['allocations']['rebound'] = state['allocations']['pool']
    else:
        with closing(sqlite3.connect(db_path)) as db, db:
            if change == 'catalog_removed':
                db.execute("DELETE FROM catalog WHERE model_id='worker'")
            else:
                column = 'provider' if change == 'catalog_provider' else 'credential_identity'
                db.execute(f"UPDATE catalog SET {column}='rebound' WHERE model_id='worker'")
    with pytest.raises(ValueError, match='Route identity no longer available'):
        scheduler.claim_dispatch(reservation)
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)
        assert db.execute('SELECT dispatched_at FROM quota_reservations WHERE id=?',
                          (reservation,)).fetchone() == (None,)


def test_unchanged_route_claims_once_and_revocation_does_not_replay(tmp_path):
    scheduler, catalog, db_path, rows, reservation = _reserved(tmp_path)
    assert scheduler.claim_dispatch(reservation)['already_dispatched'] is False
    catalog.write_text(json.dumps({'models': [rows[1]]}), encoding='utf-8')
    assert scheduler.claim_dispatch(reservation)['already_dispatched'] is True
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT count(*) FROM pool_calls').fetchone() == (1,)
        assert db.execute('SELECT status FROM quota_reservations WHERE id=?',
                          (reservation,)).fetchone() == ('RESERVED',)
