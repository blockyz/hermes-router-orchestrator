"""Claim-time requirement revocation: synthetic evidence, no provider calls."""
import json
import sqlite3
import time
from contextlib import closing

import pytest

from desktop_router.native_runtime import execute_native
from desktop_router.test_native_runtime import runtime  # noqa: F401
from router.requirement_evidence import install_requirement_evidence
from router.scheduler import TaskContract


def required_runtime(runtime):  # noqa: F811
    db, scheduler, service, calls, bindings, state = runtime
    state['routes'] = {'worker': 'route'}
    with closing(sqlite3.connect(db)) as conn, conn:
        assert install_requirement_evidence(
            conn, model_id='worker', provider='provider', upstream_model_id='worker',
            route='route', adapter='AGENTIC', capability_group='ROUTINE_CODING',
            task_class='coding', evidence={'state': 'VERIFIED', 'source': 'synthetic',
                'valid_until': int(time.time()) + 3600, 'context_tokens': 65536,
                'output_tokens': 8192, 'repository_access': True, 'tools': ['read']})
    contract = TaskContract(capability='ROUTINE_CODING', task_class='coding', task_id='task',
        parent_request_id='job', objective='work', allowed_execution_adapters=['AGENTIC'],
        required_context_tokens=65536, required_output_tokens=8192,
        required_repository_access=True, required_tools=['read'])
    return db, scheduler, service, calls, bindings, state, contract


def revoke(db, change):
    with closing(sqlite3.connect(db)) as conn, conn:
        if change == 'delete':
            conn.execute('DELETE FROM route_requirement_evidence')
        else:
            proof = json.loads(conn.execute('SELECT evidence FROM route_requirement_evidence').fetchone()[0])
            proof['valid_until' if change == 'expire' else 'source'] = 1 if change == 'expire' else 'replacement'
            conn.execute('UPDATE route_requirement_evidence SET evidence=?', (json.dumps(proof, sort_keys=True),))


@pytest.mark.parametrize('change', ['delete', 'expire', 'replace'])
def test_native_revoked_proof_between_schedule_and_claim_never_launches(runtime, monkeypatch, change):  # noqa: F811
    db, scheduler, service, calls, bindings, _, contract = required_runtime(runtime)
    reserve = scheduler.create_reservation

    def racing_reservation(*args, **kwargs):
        reservation = reserve(*args, **kwargs)
        revoke(db, change)
        return reservation

    monkeypatch.setattr(scheduler, 'create_reservation', racing_reservation)
    with pytest.raises(ValueError, match='[Rr]equirement'):
        execute_native(service, scheduler, bindings, contract=contract, db_path=db,
                       job='job', parent='parent', objective='work')
    assert calls == []
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)
        assert conn.execute('SELECT status,dispatched_at FROM quota_reservations').fetchone() == ('RELEASED', None)


def test_native_binding_provider_mismatch_blocks_before_reservation(runtime):  # noqa: F811
    db, scheduler, service, calls, bindings, _ = runtime
    bindings['worker']['provider'] = 'other-provider'
    out = execute_native(service, scheduler, bindings, db_path=db,
                         job='job', parent='parent', objective='work')
    assert out['status'] == 'BLOCKED'
    assert calls == []
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)


@pytest.mark.parametrize('field', ['model', 'route'])
def test_native_launch_identity_must_match_reviewed_requirement_route(runtime, field):  # noqa: F811
    db, scheduler, service, calls, bindings, _, contract = required_runtime(runtime)
    bindings['worker'][field] = 'different-identity'
    out = execute_native(service, scheduler, bindings, contract=contract, db_path=db,
                         job='job', parent='parent', objective='work')
    assert out['status'] == 'BLOCKED'
    assert calls == []
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)


def test_fresh_proof_launches_once_unknown_stays_fenced(runtime):  # noqa: F811
    db, scheduler, service, calls, bindings, _, contract = required_runtime(runtime)
    result = execute_native(service, scheduler, bindings, contract=contract, db_path=db,
                            job='job', parent='parent', objective='work')
    assert result.execution_status == 'SUCCEEDED'
    revoke(db, 'delete')
    repeated = execute_native(service, scheduler, bindings, contract=contract, db_path=db,
                              job='job', parent='parent', objective='work')
    assert repeated['status'] == 'UNKNOWN'
    assert len(calls) == 1
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (1,)
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == ('UNKNOWN_OUTCOME',)


@pytest.mark.parametrize('change', ['upstream', 'profile', 'route', 'tools'])
def test_checked_claim_reloads_catalog_and_live_state(runtime, change):  # noqa: F811
    db, scheduler, _, _, _, state, contract = required_runtime(runtime)
    decision = scheduler.schedule(contract, 'job', 'task')
    assert decision.selected_model == 'worker'
    selected = next(c for c in decision.candidates if c['model_id'] == decision.selected_model)
    rid = scheduler.create_reservation('pool', 'job', 'worker')['reservation_id']
    if change == 'route':
        state['routes']['worker'] = 'different'
    else:
        with closing(sqlite3.connect(db)) as conn, conn:
            if change == 'upstream':
                conn.execute("UPDATE catalog SET upstream_model_id='different'")
            elif change == 'profile':
                conn.execute("UPDATE capability_evidence SET adapter='ONE_SHOT'")
            else:
                conn.execute("UPDATE capability_evidence SET tool_calling='UNVERIFIED'")
    with pytest.raises(ValueError, match='[Rr]equirement'):
        scheduler.claim_dispatch(rid, contract=contract, selected_candidate=selected)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)
        assert conn.execute('SELECT dispatched_at FROM quota_reservations').fetchone() == (None,)


def test_checked_repeated_claim_does_not_erase_retained_send(runtime):  # noqa: F811
    db, scheduler, _, _, _, _, contract = required_runtime(runtime)
    decision = scheduler.schedule(contract, 'job', 'task')
    selected = decision.candidates[0]
    rid = scheduler.create_reservation('pool', 'job', 'worker')['reservation_id']
    assert scheduler.claim_dispatch(rid, contract=contract, selected_candidate=selected)['already_dispatched'] is False
    revoke(db, 'delete')
    assert scheduler.claim_dispatch(rid, contract=contract, selected_candidate=selected)['already_dispatched'] is True
    scheduler.mark_unknown_outcome(rid)
    with pytest.raises(ValueError, match='UNKNOWN_OUTCOME'):
        scheduler.claim_dispatch(rid, contract=contract, selected_candidate=selected)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (1,)
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == ('UNKNOWN_OUTCOME',)
