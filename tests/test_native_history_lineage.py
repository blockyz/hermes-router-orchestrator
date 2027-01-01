"""Explicit native fallback lineage; never infer links from Attempt names."""
import hashlib
import json
import sqlite3
from dataclasses import replace

import pytest

from desktop_router.native_bridge import read_native_history
from desktop_router.test_native_runtime import evidence
from router.scheduler import TaskContract
from tests.test_native_qualified_recovery import add_route

pytest_plugins = ['desktop_router.test_native_runtime']


@pytest.mark.parametrize('rejected', [False, True])
def test_recovery_retains_exact_predecessor_and_reason(runtime, rejected):
    from desktop_router.native_runtime import execute_native_recovery

    db, scheduler, service, calls, bindings, _ = runtime
    add_route(runtime, 'backup', 'backup-pool')
    result = service.result
    service.result = lambda h: dict(result(h), terminal_state=(
        'SUCCEEDED' if rejected or h['model'] == 'backup' else 'FAILED'))
    contract = TaskContract('ROUTINE_CODING', 'coding', task_id='task', parent_request_id='job',
                            objective='private-goal', allowed_execution_adapters=['AGENTIC'],
                            fallback_policy='exhaust')
    out = execute_native_recovery(
        service, scheduler, bindings, db_path=db, job='job', parent='parent',
        objective='private-goal', contract=contract, attempt_id='arbitrary/fallback-9',
        settlement_verifier=evidence, exhaustion_verifier=evidence,
        verifier=lambda b, _: b.model == 'backup')
    assert out.managed_ready is True and len(calls) == 2
    before = db.read_bytes()
    first, second = read_native_history(db)
    assert first['predecessor_correlation'] is None
    assert first['attempt_reason'] == 'INITIAL'
    assert second['predecessor_correlation'] == first['correlation']
    assert second['attempt_reason'] == ('CONTENT_REJECTED' if rejected else 'NATIVE_EXHAUSTED')
    assert second['task_contract_hash'] == first['task_contract_hash']
    assert len(first['task_contract_hash']) == len(hashlib.sha256().hexdigest())
    assert db.read_bytes() == before
    from tests.test_native_intelligence_history import WORKER, invoke

    home = db.parent / 'report-home'
    target = home / 'advanced-router-runtime/router.db'
    target.parent.mkdir(parents=True)
    target.write_bytes(before)
    public = invoke(WORKER, home, {'native_history': True})
    assert public.returncode == 0, public.stderr
    assert json.loads(public.stdout)['attempts'] == [first, second]
    assert target.read_bytes() == before


@pytest.mark.parametrize('damage', ['missing', 'contract', 'task', 'unsettled', 'unexhausted', 'reason'])
def test_invalid_predecessor_blocks_before_launch(tmp_path, damage):
    from desktop_router.native import NativeBinding, NativeUnknown
    from desktop_router.native_bridge import BridgeOutcome, NativeExecutionBridge

    path = tmp_path / 'history.db'
    bridge = NativeExecutionBridge(None, path)
    binding = NativeBinding('job', 'task', 'first', 'route', 'provider', 'model', 'parent')
    digest = hashlib.sha256(b'contract').hexdigest()
    bridge._claim(binding, digest)
    bridge._finish(binding, BridgeOutcome('FAILED', settlement_status='SETTLED',
                                         exhaustion_status='CONFIRMED'))
    if damage in {'unsettled', 'unexhausted'}:
        column = 'settlement_status' if damage == 'unsettled' else 'exhaustion_status'
        with sqlite3.connect(path) as db:
            db.execute(f"UPDATE native_bridge_attempts SET {column}='UNKNOWN'")
    next_binding = replace(binding, attempt='next', task='other' if damage == 'task' else 'task')
    before = path.read_bytes()
    with pytest.raises(NativeUnknown):
        bridge.run(next_binding, 'private', task_contract_hash=(
            hashlib.sha256(b'other').hexdigest() if damage == 'contract' else digest),
            predecessor_correlation='absent' if damage == 'missing' else binding.correlation,
            attempt_reason='CONTENT_REJECTED' if damage == 'reason' else 'NATIVE_EXHAUSTED')
    assert path.read_bytes() == before
    assert len(read_native_history(path)) == 1


def test_legacy_history_does_not_infer_lineage_from_attempt_name(tmp_path):
    from desktop_router.native import NativeBinding

    path = tmp_path / 'legacy.db'
    binding = NativeBinding('job', 'task', 'first/fallback-1', 'route', 'provider', 'model', 'parent')
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE native_bridge_attempts '
                   '(correlation TEXT,binding TEXT,state TEXT,created_at REAL)')
        db.execute('INSERT INTO native_bridge_attempts VALUES(?,?,?,?)',
                   (binding.correlation, json.dumps(binding.__dict__), 'FAILED', 1.0))
    before = path.read_bytes()
    row, = read_native_history(path)
    assert row['predecessor_correlation'] is None and row['attempt_reason'] == 'UNKNOWN'
    assert path.read_bytes() == before
