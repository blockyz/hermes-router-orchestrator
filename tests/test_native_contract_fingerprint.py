"""Native history retains the exact Task contract digest, never its payload."""
import hashlib
import json
from dataclasses import asdict

from desktop_router.native_bridge import read_native_history
from desktop_router.native_runtime import execute_native
from router.scheduler import TaskContract

pytest_plugins = ['desktop_router.test_native_runtime']


def test_native_history_binds_original_task_contract_without_payload(runtime):
    db, scheduler, service, calls, bindings, _ = runtime
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task',
                            parent_request_id='job', objective='private objective',
                            allowed_execution_adapters=['AGENTIC'],
                            acceptance_criteria='private acceptance',
                            constraints={'original_reference': 'private reference'})
    expected = hashlib.sha256(json.dumps(asdict(contract), ensure_ascii=False,
                                         sort_keys=True).encode()).hexdigest()
    execute_native(service, scheduler, bindings, db_path=db, job='job', parent='parent',
                   objective=contract.objective, contract=contract)
    row = read_native_history(db)[0]
    assert row['task_contract_hash'] == expected
    assert not any(secret in json.dumps(row) for secret in
                   ('private objective', 'private acceptance', 'private reference'))
    assert len(calls) == 1
