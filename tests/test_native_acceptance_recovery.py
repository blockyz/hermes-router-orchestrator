"""A settled content rejection is not native transport retry exhaustion."""
import sqlite3

import pytest

from desktop_router.test_native_runtime import evidence
from tests.test_native_qualified_recovery import add_route

pytest_plugins = ['desktop_router.test_native_runtime']


def test_settled_rejected_content_uses_next_route_without_exhaustion(runtime):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    # A content failure says nothing about shared provider capacity.
    add_route(runtime, 'backup', 'pool')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task',
                            parent_request_id='job', objective='work',
                            allowed_execution_adapters=['AGENTIC'],
                            fallback_policy='exhaust')
    out = execute_native_recovery(
        service, scheduler, bindings, db_path=db, job='job', parent='parent',
        objective='work', contract=contract, settlement_verifier=evidence,
        verifier=lambda binding, _: binding.model == 'backup')
    assert [call['model'] for call in calls] == ['worker', 'backup']
    assert out.managed_ready is True
    with sqlite3.connect(db) as conn:
        rows = conn.execute('SELECT acceptance_status,exhaustion_status '
                            'FROM native_bridge_attempts ORDER BY created_at').fetchall()
    assert rows == [('REJECTED', 'UNKNOWN'), ('VERIFIED', 'UNKNOWN')]


@pytest.mark.parametrize('settled,accepted', [(False, False), (True, None)])
def test_unsettled_or_unverified_content_never_falls_back(runtime, settled, accepted):
    from desktop_router.native_runtime import execute_native_recovery
    from router.scheduler import TaskContract

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task',
                            parent_request_id='job', objective='work',
                            allowed_execution_adapters=['AGENTIC'],
                            fallback_policy='exhaust')
    execute_native_recovery(
        service, scheduler, bindings, db_path=db, job='job', parent='parent',
        objective='work', contract=contract,
        settlement_verifier=evidence if settled else None,
        verifier=lambda *_: accepted)
    assert len(calls) == 1
