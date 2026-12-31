"""Qualified recovery component; contained lifecycle, never live qualification."""
import json
import sqlite3
from dataclasses import asdict

import pytest

from desktop_router.test_native_runtime import evidence

pytest_plugins = ['desktop_router.test_native_runtime']


def add_route(runtime, model, pool, capability='ROUTINE_CODING'):
    db, scheduler, _, _, bindings, state = runtime
    with sqlite3.connect(db) as conn:
        conn.execute('INSERT INTO catalog VALUES(?,?,?,?,?,?,1,0,NULL)',
                     (model, 'provider', pool, model, model, 'AVAILABLE'))
        conn.execute("INSERT INTO access_policy VALUES(?,'NORMAL',NULL)", (model,))
        conn.execute("INSERT INTO capability_evidence(model_id,capability_group,task_class,adapter,tool_calling,evidence_state) "
                     "VALUES(?,?,'coding','AGENTIC','VERIFIED','VERIFIED')", (model, capability))
    state['models'][model] = 'provider'
    state['bindings'][model] = pool
    state['allocations'][pool] = dict(state['allocations']['pool'])
    bindings[model] = dict(bindings['worker'], model=model, route='route-' + model)
    scheduler.inventory_order += (model,)


def test_settled_exhaustion_selects_next_qualified_specialist(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'incompatible', 'wrong', 'REVIEW')
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state=(
        'FAILED' if h['model'] == 'worker' else 'SUCCEEDED'))
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'],
                            acceptance_criteria='unchanged', fallback_policy='exhaust')
    original = asdict(contract)
    out = execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                                  parent='parent', objective='work', contract=contract,
                                  settlement_verifier=evidence, exhaustion_verifier=evidence,
                                  verifier=lambda *_: True)
    assert out.managed_ready is True
    assert [c['model'] for c in calls] == ['worker', 'backup']
    assert len({c['correlation_id'] for c in calls}) == 2
    assert [json.loads(c['context'])['task_contract'] for c in calls] == [original, original]
    assert asdict(contract) == original
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT count(*) FROM quota_reservations WHERE status='CONSUMED'").fetchone() == (2,)
        rows = conn.execute('SELECT binding FROM native_bridge_attempts ORDER BY created_at').fetchall()
        assert [json.loads(r[0])['attempt'] for r in rows] == ['native-1', 'native-1/fallback-1']
    assert scheduler.excluded is None and scheduler.rejected_pools == set()


@pytest.mark.parametrize('settled,exhausted', [(False, False), (True, False), (False, True)])
def test_uncertified_failure_never_falls_back(runtime, settled, exhausted):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state='FAILED')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    out = execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                                  parent='parent', objective='work', contract=contract,
                                  settlement_verifier=evidence if settled else None,
                                  exhaustion_verifier=evidence if exhausted else None)
    assert out.fallback_eligible is False
    assert len(calls) == 1


@pytest.mark.parametrize('allow_main', [False, True])
def test_specialists_then_authorized_main_once(runtime, allow_main):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'main', 'main-pool')
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state='FAILED')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                            parent='parent', objective='work', contract=contract,
                            main_model='main', allow_main=allow_main,
                            settlement_verifier=evidence, exhaustion_verifier=evidence)
    assert [c['model'] for c in calls] == ['worker', 'backup'] + (['main'] if allow_main else [])
    assert scheduler.main_model is None


def test_no_fallback_permission_leaves_native_lifecycle_untouched(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state='FAILED')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'])
    out = execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                                  parent='parent', objective='work', contract=contract,
                                  settlement_verifier=evidence, exhaustion_verifier=evidence)
    assert out.execution_status == 'FAILED'
    assert len(calls) == 1
    assert not {'retry', 'max_retries', 'timeout', 'max_iterations'} & calls[0].keys()


@pytest.mark.parametrize('route_drift', [False, True])
def test_recovery_restart_does_not_replay_any_prior_attempt(runtime, route_drift):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state=(
        'FAILED' if h['model'] == 'worker' else 'SUCCEEDED'))
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    kwargs = {'db_path': db, 'job': 'job', 'parent': 'parent', 'objective': 'work',
              'contract': contract, 'settlement_verifier': evidence, 'exhaustion_verifier': evidence}
    execute_native_recovery(service, scheduler, bindings, **kwargs)
    with sqlite3.connect(db) as conn:
        retained = conn.execute('SELECT * FROM quota_reservations ORDER BY id').fetchall()
        history = conn.execute('SELECT * FROM native_bridge_attempts ORDER BY correlation').fetchall()
    if route_drift:
        runtime[5]['models'].pop('worker')
    repeated = execute_native_recovery(service, scheduler, bindings, **kwargs)
    assert repeated['managed_ready'] is False
    assert len(calls) == 2
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT * FROM quota_reservations ORDER BY id').fetchall() == retained
        assert conn.execute('SELECT * FROM native_bridge_attempts ORDER BY correlation').fetchall() == history


@pytest.mark.parametrize('inventory', [(), ('worker',)])
def test_existing_scheduler_main_cannot_lose_consent_boundary(runtime, inventory):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    scheduler.main_model = 'worker'
    scheduler.inventory_order = inventory
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    out = execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                                  parent='parent', objective='work', contract=contract)
    assert out['status'] == 'BLOCKED'
    assert calls == []


def test_incoming_exclusion_survives_later_failure(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    scheduler.excluded = ('worker', 'pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state='FAILED')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                            parent='parent', objective='work', contract=contract,
                            settlement_verifier=evidence, exhaustion_verifier=evidence)
    assert [c['model'] for c in calls] == ['backup']


def test_failed_identity_stays_excluded_after_pool_rebind(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, state = runtime
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result

    def failed(handle):
        if handle['model'] == 'backup':
            state['bindings']['worker'] = 'new-pool'
            state['allocations']['new-pool'] = dict(state['allocations']['pool'])
            with sqlite3.connect(db) as conn:
                conn.execute("UPDATE catalog SET quota_identity='new-pool' WHERE model_id='worker'")
        return dict(result(handle), terminal_state='FAILED')

    service.result = failed
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='work', allowed_execution_adapters=['AGENTIC'], fallback_policy='exhaust')
    execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                            parent='parent', objective='work', contract=contract,
                            settlement_verifier=evidence, exhaustion_verifier=evidence)
    assert [c['model'] for c in calls] == ['worker', 'backup']


@pytest.mark.parametrize('main', [None, '', ' UNKNOWN ', 'CONFLICTING'])
def test_main_permission_requires_resolved_identity(runtime, main):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    with pytest.raises(ValueError, match='resolved session Main'):
        execute_native_recovery(service, scheduler, bindings, contract=TaskContract('x', 'x'),
                                main_model=main, allow_main=True, db_path=db, job='job',
                                parent='parent', objective='work')
    assert calls == []


def test_conflicting_main_identity_refused_before_launch(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    scheduler.main_model = 'worker'
    contract = TaskContract('ROUTINE_CODING', 'coding')
    with pytest.raises(ValueError, match='cannot be reassigned'):
        execute_native_recovery(service, scheduler, bindings, db_path=db, job='job',
                                parent='parent', objective='work', contract=contract,
                                main_model='different', allow_main=True)
    assert calls == []
