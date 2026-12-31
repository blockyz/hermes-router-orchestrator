"""Real Scheduler -> reservation -> public lifecycle bridge (contained service)."""
import sqlite3
import time
from types import SimpleNamespace

import pytest

from desktop_router.native_runtime import execute_native
from router import registry
from router.scheduler import Scheduler


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    db = tmp_path / 'router.db'
    monkeypatch.setattr(registry, 'ROUTER_DB', str(db))
    registry.init_router_db()
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO catalog VALUES('worker','provider','pool','worker','worker','AVAILABLE',1,0,NULL)")
        conn.execute("INSERT INTO access_policy VALUES('worker','NORMAL',NULL)")
        conn.execute("INSERT INTO capability_evidence(model_id,capability_group,task_class,adapter,tool_calling,evidence_state) "
                     "VALUES('worker','ROUTINE_CODING','coding','AGENTIC','VERIFIED','VERIFIED')")
    state = {'providers': {'provider': True}, 'models': {'worker': 'provider'},
             'bindings': {'worker': 'pool'}, 'allocations': {'pool': {
                 'local_policy': True, 'observed_at': int(time.time()), 'rpm': 5,
                 'width': 1, 'remaining': 100, 'window_seconds': 60}}}
    scheduler = Scheduler(str(db), state_provider=lambda: state)
    scheduler.inventory_order = ('worker',)
    calls = []
    handle = {}

    def launch(request):
        calls.append(request)
        handle.update({k: request[k] for k in ('provider', 'model', 'parent_session_id', 'correlation_id')})
        # Real native shape has contract_version, not a synthetic version.
        handle.update(subagent_id='child', contract_version=1)
        return dict(handle)

    service = SimpleNamespace(launch=launch, wait=lambda _: None,
                              result=lambda _: {'handle': dict(handle), 'ready': True,
                                                'terminal_state': 'SUCCEEDED', 'summary': 'native result'})
    bindings = {'worker': {'provider': 'provider', 'model': 'worker', 'route': 'route',
                            'rate_evidence': 'contained enforcing transport'}}
    return db, scheduler, service, calls, bindings, state


def test_native_scheduler_reservation_execution_and_no_replay(runtime):
    db, scheduler, service, calls, bindings, _ = runtime
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out.execution_status == 'SUCCEEDED'
    assert out.acceptance_status == 'UNVERIFIED'
    assert calls[0]['goal'] == 'work'
    assert out.settlement_status == 'UNKNOWN'
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == ('UNKNOWN_OUTCOME',)
    repeated = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert repeated['status'] == 'BLOCKED'
    assert len(calls) == 1


def test_low_rate_route_rejected_before_launch(runtime):
    db, scheduler, service, calls, bindings, state = runtime
    state['allocations']['pool']['rpm'] = 1
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out['status'] == 'BLOCKED'
    assert calls == []


def test_unknown_result_holds_pool_and_never_falls_back(runtime):
    db, scheduler, service, calls, bindings, _ = runtime
    service.result = lambda _: {'handle': {}, 'ready': False}
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out.execution_status == 'UNKNOWN'
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == ('UNKNOWN_OUTCOME',)
    blocked = execute_native(service, scheduler, bindings, db_path=db, job='other', parent='parent', objective='work')
    assert blocked['status'] == 'BLOCKED'
    assert len(calls) == 1

@pytest.mark.parametrize('value', ['UNKNOWN', ' unknown ', '', None, 1])
def test_unresolved_rate_evidence_blocks_before_reservation(runtime, value):
    db, scheduler, service, calls, bindings, _ = runtime
    bindings['worker']['rate_evidence'] = value
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out['status'] == 'BLOCKED'
    assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)

@pytest.mark.parametrize('terminal', ['FAILED', 'CANCELLED', 'INTERRUPTED', 'SUCCEEDED'])
def test_all_unsettled_terminal_results_hold_pool(runtime, terminal):
    db, scheduler, service, calls, bindings, _ = runtime
    result = service.result
    service.result = lambda handle: {**result(handle), 'terminal_state': terminal}
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out.settlement_status == 'UNKNOWN'
    assert out.fallback_eligible is False
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == ('UNKNOWN_OUTCOME',)
        assert conn.execute('SELECT finished FROM pool_calls').fetchone() == (None,)
    blocked = execute_native(service, scheduler, bindings, db_path=db, job='other', parent='parent', objective='work')
    assert blocked['status'] == 'BLOCKED'
    assert len(calls) == 1


def test_unfinished_report_missing_database_does_not_create_it(tmp_path):
    from desktop_router.native_runtime import unfinished_native_calls

    path = tmp_path / 'absent.db'
    with pytest.raises(sqlite3.OperationalError):
        unfinished_native_calls(path)
    assert not path.exists()
