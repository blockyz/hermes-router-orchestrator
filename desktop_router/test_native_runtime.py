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
    assert repeated['status'] == 'UNKNOWN'
    assert repeated['managed_ready'] is False
    assert len(calls) == 1


@pytest.mark.parametrize('concurrent', [False, True])
def test_retained_attempt_fenced_before_route_drift_launch(runtime, concurrent):
    from desktop_router.native import NativeBinding

    db, scheduler, service, calls, bindings, _ = runtime
    correlation = NativeBinding('job', 'task', 'native-1', 'r', 'p', 'm', 'parent').correlation
    reserve = scheduler.create_reservation
    if concurrent:
        def racing_reservation(*args, **kwargs):
            reserve('pool', 'job', 'other-model', idempotency_key=correlation)
            return reserve(*args, **kwargs)
        scheduler.create_reservation = racing_reservation
    else:
        reserve('pool', 'job', 'other-model', idempotency_key=correlation)
        scheduler.schedule = lambda *_: pytest.fail('Retained Attempt must precede scheduling')
    out = execute_native(service, scheduler, bindings, db_path=db, job='job',
                         parent='parent', objective='work')
    assert out['status'] == 'UNKNOWN'
    assert out['managed_ready'] is False
    assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT model_id,dispatched_at FROM quota_reservations').fetchall() == [
            ('other-model', None)]
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)


def test_low_rate_route_rejected_before_launch(runtime):
    db, scheduler, service, calls, bindings, state = runtime
    state['allocations']['pool']['rpm'] = 1
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent', objective='work')
    assert out['status'] == 'BLOCKED'
    assert out['managed_ready'] is False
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


def evidence(binding, result):
    from desktop_router.native_bridge import NativeEvidence

    return NativeEvidence(binding, True, 'independent test ledger', 'settled exact attempt')


@pytest.mark.parametrize('terminal', ['SUCCEEDED', 'FAILED', 'CANCELLED', 'INTERRUPTED'])
def test_trusted_settlement_releases_only_definitive_launch_accounting(runtime, terminal):
    db, scheduler, service, calls, bindings, _ = runtime
    result = service.result
    service.result = lambda handle: {**result(handle), 'terminal_state': terminal}
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                         objective='work', settlement_verifier=evidence,
                         exhaustion_verifier=evidence, verifier=lambda *_: True)
    definitive = terminal in {'SUCCEEDED', 'FAILED'}
    assert out.settlement_status == 'SETTLED'
    assert out.managed_ready is (terminal == 'SUCCEEDED')
    assert out.fallback_eligible is (terminal == 'FAILED')
    # Settlement does not attest physical request or token counts.
    assert out.api_calls is None
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT status FROM quota_reservations').fetchone() == (
            'CONSUMED' if definitive else 'UNKNOWN_OUTCOME',)
        finished = conn.execute('SELECT finished FROM pool_calls').fetchone()[0]
        assert (finished is not None) is definitive
    assert len(calls) == 1  # Eligibility never launches fallback.


@pytest.mark.parametrize('accepted,settled', [(True, False), (False, True), (None, True)])
def test_managed_ready_requires_verified_acceptance_and_settlement(runtime, accepted, settled):
    from dataclasses import FrozenInstanceError, asdict

    db, scheduler, service, _, bindings, _ = runtime
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                         objective='work', verifier=lambda *_: accepted,
                         settlement_verifier=evidence if settled else None)
    assert out.managed_ready is False
    assert asdict(out)['managed_ready'] is False
    with pytest.raises(FrozenInstanceError):
        out.managed_ready = True


def test_checked_contract_is_preserved_as_descriptive_context(runtime):
    import json
    from copy import deepcopy
    from dataclasses import asdict

    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, state = runtime
    from router.requirement_evidence import install_requirement_evidence

    state['routes'] = {'worker': 'route'}
    with sqlite3.connect(db) as conn:
        assert install_requirement_evidence(
            conn, model_id='worker', provider='provider', upstream_model_id='worker',
            route='route', adapter='AGENTIC', capability_group='ROUTINE_CODING',
            task_class='coding', evidence={'state': 'VERIFIED', 'source': 'contained read proof',
                'valid_until': int(time.time()) + 3600, 'tools': ['read']})
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='checked-task',
                            parent_request_id='job', objective='work',
                            allowed_execution_adapters=['AGENTIC'],
                            acceptance_criteria='independent tests', tools=['read'],
                            constraints={'original_input': ['reference'], 'permission': 'not a grant'},
                            dependencies=['accepted-input'], expected_artifacts=['report'])
    original = deepcopy(asdict(contract))
    seen = []
    schedule = scheduler.schedule
    scheduler.schedule = lambda c, *args: (seen.append(asdict(c)), schedule(c, *args))[1]
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                         objective='work', contract=contract, context='caller context', attempt_id='native-2')
    assert out.execution_status == 'SUCCEEDED'
    assert seen == [original]
    envelope = json.loads(calls[0]['context'])
    assert envelope['caller_context'] == 'caller context'
    assert envelope['task_contract'] == original
    assert envelope['authority'] == 'DESCRIPTIVE_ONLY_NOT_PERMISSION'
    assert calls[0]['metadata']['router']['attempt'] == 'native-2'
    assert calls[0]['metadata']['router']['task'] == 'checked-task'
    assert 'tools' not in calls[0] and 'permissions' not in calls[0]
    assert asdict(contract) == original


@pytest.mark.parametrize('change', [
    {'task_id': 'other'}, {'parent_request_id': 'other'}, {'objective': 'other'},
    {'allowed_execution_adapters': ['ONE_SHOT']}, {'allowed_execution_adapters': []},
    {'allowed_execution_adapters': ['AGENTIC', 'ONE_SHOT']},
])
def test_checked_contract_inconsistency_rejected_before_reservation(runtime, change):
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    values = {'capability': 'ROUTINE_CODING', 'task_class': 'coding', 'task_id': 'task',
              'parent_request_id': 'job', 'objective': 'work', 'allowed_execution_adapters': ['AGENTIC']}
    contract = TaskContract(**(values | change))
    with pytest.raises(ValueError):
        execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                       task_id='task', objective='work', contract=contract)
    assert not calls
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)


def test_settled_attempt_never_replayed_when_pool_is_free(runtime):
    db, scheduler, service, calls, bindings, _ = runtime
    kwargs = {'db_path': db, 'job': 'job', 'parent': 'parent', 'objective': 'work',
              'settlement_verifier': evidence}
    execute_native(service, scheduler, bindings, **kwargs)
    repeated = execute_native(service, scheduler, bindings, **kwargs)
    assert repeated['managed_ready'] is False
    assert len(calls) == 1
    # A new explicit Attempt requires and obtains its own admission.
    execute_native(service, scheduler, bindings, **kwargs, attempt_id='native-2')
    assert len(calls) == 2


@pytest.mark.parametrize('name', ['settlement_verifier', 'exhaustion_verifier'])
def test_evidence_dependencies_are_callable_not_json(runtime, name):
    db, scheduler, service, calls, bindings, _ = runtime
    with pytest.raises(TypeError, match='trusted callable'):
        execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                       objective='work', **{name: {'confirmed': True}})
    assert not calls
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)


@pytest.mark.parametrize('confirmed', [False, True])
def test_settled_failure_needs_separate_exhaustion_for_eligibility(runtime, confirmed):
    db, scheduler, service, calls, bindings, _ = runtime
    result = service.result
    service.result = lambda handle: {**result(handle), 'terminal_state': 'FAILED'}
    out = execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                         objective='work', settlement_verifier=evidence,
                         exhaustion_verifier=evidence if confirmed else None)
    assert out.execution_status == 'FAILED'
    assert out.fallback_eligible is confirmed
    assert out.exhaustion_status == ('CONFIRMED' if confirmed else 'UNKNOWN')
    assert out.managed_ready is False
    assert len(calls) == 1


def test_unfinished_report_missing_database_does_not_create_it(tmp_path):
    from desktop_router.native_runtime import unfinished_native_calls

    path = tmp_path / 'absent.db'
    with pytest.raises(sqlite3.OperationalError):
        unfinished_native_calls(path)
    assert not path.exists()
