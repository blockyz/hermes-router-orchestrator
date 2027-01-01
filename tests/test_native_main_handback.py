"""Original-session proposals are not dispatch, admission or replay permission."""
import sqlite3
from copy import deepcopy

import pytest

from desktop_router.native_entry import invoke
from desktop_router.test_native_runtime import runtime as runtime_fixture


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    return runtime_fixture.__wrapped__(tmp_path, monkeypatch)


@pytest.mark.parametrize('task_class', ['review', 'coding'])
def test_no_qualified_specialist_returns_original_session_proposal(runtime, task_class):
    db, scheduler, service, calls, bindings, _ = runtime
    args = {'task': 'Unchanged complete objective', 'contract': {'native': True, 'profile': {
        'capability': 'REVIEW', 'task_class': task_class, 'acceptance_criteria': 'Keep every requirement'}}}
    result = invoke(service, scheduler, bindings, args, db_path=db,
                    session_id='original-main', invocation_id='job')
    proposal = result['main_handback']
    assert proposal['ready'] is True
    assert proposal['target_session_id'] == 'original-main'
    assert proposal['kind'] == 'ORIGINAL_SESSION_MAIN_HANDBACK_PROPOSAL'
    assert proposal['objective'] == args['task']
    assert proposal['submitted_contract'] == args['contract']
    assert proposal['reason_code'] == 'NO_QUALIFIED_SPECIALIST'
    assert proposal['dispatch_authorized'] is False
    assert proposal['execution_state'] == 'REQUIRES_EXISTING_NATIVE_PERMISSIONS'
    assert proposal['no_dispatch_evidence']['reservation_created'] is False
    assert proposal['remaining_tasks'][0]['objective'] == args['task']
    assert proposal['remaining_tasks'][0]['requirements']['acceptance_criteria'] == 'Keep every requirement'
    assert result['managed_ready'] is False
    assert calls == []
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)

@pytest.mark.parametrize('case,expected', [
    ('capacity', 'CAPACITY_UNAVAILABLE'),
    ('binding', 'UNSUPPORTED_NATIVE_BINDING'),
    ('retained', 'RETAINED_ATTEMPT_REQUIRES_RECONCILIATION'),
    ('unknown', 'RETAINED_ATTEMPT_REQUIRES_RECONCILIATION'),
    ('empty_bindings', 'UNSUPPORTED_NATIVE_BINDINGS'),
])
def test_non_exhaustion_controls_never_offer_ready_handback(runtime, case, expected):
    db, scheduler, service, calls, bindings, _ = runtime
    profile = {}
    if case == 'capacity':
        scheduler.create_reservation('pool', 'other-job', 'worker')
    elif case == 'binding':
        bindings['worker']['rate_evidence'] = 'UNKNOWN'
    elif case == 'empty_bindings':
        bindings.clear()
    else:
        reservation = scheduler.create_reservation('pool', 'job', 'worker',
                                                    idempotency_key='another-attempt')
        if case == 'unknown':
            scheduler.mark_unknown_outcome(reservation['reservation_id'])
        profile = {'capability': 'REVIEW', 'task_class': 'review'}
    result = invoke(service, scheduler, bindings,
                    {'task': 'unchanged', 'contract': {'native': True, **({'profile': profile} if profile else {})}},
                    db_path=db, session_id='main', invocation_id='job')
    proposal = result['main_handback']
    assert proposal['ready'] is False
    assert proposal['reason_code'] == expected
    assert proposal['execution_state'] == 'BLOCKED'
    assert proposal['dispatch_authorized'] is False
    assert calls == []


def test_batch_preserves_accepted_outputs_and_returns_unfinished_work(runtime, monkeypatch):
    db, scheduler, service, calls, bindings, _ = runtime
    from desktop_router import native_runtime
    execute = native_runtime.execute_native
    accepted = {'task_id': 'accepted', 'execution_status': 'SUCCEEDED', 'summary': 'keep exact bytes',
                'managed_ready': True, 'settlement_status': 'SETTLED', 'acceptance_status': 'VERIFIED'}

    def first_accepted(*a, **kw):
        if kw['contract'].task_id == 'accepted':
            return deepcopy(accepted)
        return execute(*a, **kw)

    monkeypatch.setattr(native_runtime, 'execute_native', first_accepted)
    tasks = [{'id': 'accepted', 'objective': 'already done'},
             {'id': 'unavailable', 'objective': 'original review', 'dependencies': ['accepted'],
              'profile': {'capability': 'REVIEW', 'task_class': 'review'}},
             {'id': 'later', 'objective': 'must not dispatch'}]
    result = invoke(service, scheduler, bindings,
                    {'task': 'complete objective', 'contract': {'native': True, 'tasks': tasks}},
                    db_path=db, session_id='main', invocation_id='job')
    proposal = result['main_handback']
    assert proposal['accepted_prior_outputs'] == {'accepted': accepted}
    assert [t['id'] for t in proposal['remaining_tasks']] == ['unavailable', 'later']
    assert proposal['remaining_tasks'][0]['requirements']['dependencies'] == ['accepted']
    assert proposal['remaining_tasks'][0]['dependency_outputs'] == {'accepted': 'keep exact bytes'}
    assert calls == []

@pytest.mark.parametrize('empty', [False, True])
def test_registered_skill_handler_returns_proposal_to_checked_original_session(runtime, monkeypatch, tmp_path, empty):
    import json
    import sys
    from types import SimpleNamespace

    import desktop_router as plugin
    from desktop_router import native_inventory

    db, scheduler, service, calls, bindings, _ = runtime
    state_dir = tmp_path / 'advanced-router-runtime'
    state_dir.mkdir()
    # The registered handler normally obtains this same Scheduler from prepare.
    monkeypatch.setattr(native_inventory, 'prepare', lambda *a: (scheduler, {} if empty else bindings))
    monkeypatch.setitem(sys.modules, 'hermes_constants', SimpleNamespace(get_hermes_home=lambda: tmp_path))
    monkeypatch.setitem(sys.modules, 'approval.context', SimpleNamespace(current_tool_call_id=lambda: 'call'))
    # Use the existing ledger path chosen by the public handler, not an alternate ledger.
    import shutil
    shutil.copyfile(db, state_dir / 'router.db')
    scheduler.db_path = str(state_dir / 'router.db')
    hooks, tools = {}, {}
    ctx = SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                          register_tool=lambda **kw: tools.update(kw), subagent_lifecycle=service)
    plugin.register(ctx)
    args = {'task': 'review unchanged supplied facts', 'contract': {'native': True, 'profile': {
        'capability': 'REVIEW', 'task_class': 'review'}}}
    ids = {'session_id': 'original-main', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message='/advanced-router-orc review unchanged supplied facts', **ids)
    assert hooks['pre_tool_call']('advanced_router_run', args, **ids) is None
    result = json.loads(tools['handler'](args, session_id='original-main'))
    assert result['main_handback']['ready'] is (not empty)
    assert result['main_handback']['target_session_id'] == 'original-main'
    assert result['main_handback']['dispatch_authorized'] is False
    assert calls == []
    assert json.loads(tools['handler'](args, session_id='original-main')) == {'error': 'No checked invocation'}

def test_orphan_native_attempt_fences_no_candidate_proposal(runtime):
    import json
    db, scheduler, service, calls, bindings, _ = runtime
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE native_bridge_attempts (binding TEXT NOT NULL)')
        conn.execute('INSERT INTO native_bridge_attempts VALUES(?)',
                     (json.dumps({'job': 'job', 'task': 'other', 'parent': 'main'}),))
    result = invoke(service, scheduler, bindings, {'task': 'work', 'contract': {'native': True,
                    'profile': {'capability': 'REVIEW', 'task_class': 'review'}}},
                    db_path=db, session_id='main', invocation_id='job')
    assert result['main_handback']['ready'] is False
    assert result['main_handback']['reason_code'] == 'RETAINED_ATTEMPT_REQUIRES_RECONCILIATION'
    assert calls == []


def test_missing_ledger_produces_diagnostic_not_no_send(runtime, monkeypatch, tmp_path):
    from desktop_router import native_runtime
    _db, scheduler, service, _calls, bindings, _ = runtime
    monkeypatch.setattr(native_runtime, 'execute_native', lambda *a, **k: {
        'status': 'BLOCKED', 'managed_ready': False, 'handback_diagnostic': 'NO_QUALIFIED_SPECIALIST'})
    absent = tmp_path / 'absent.db'
    result = invoke(service, scheduler, bindings, {'task': 'work', 'contract': {'native': True}},
                    db_path=absent, session_id='main', invocation_id='job')
    proposal = result['main_handback']
    assert proposal['ready'] is False
    assert proposal['no_dispatch_evidence'] is None
    assert proposal['reason_code'] == 'NO_DISPATCH_EVIDENCE_UNAVAILABLE'
    assert not absent.exists()

@pytest.mark.parametrize('case', ['exact_retained', 'unknown_reason', 'low_rate', 'bad_history'])
def test_uncertain_prerequisites_remain_blocked(runtime, case):
    from desktop_router.native import NativeBinding
    db, scheduler, service, calls, bindings, state = runtime
    profile = {'capability': 'REVIEW', 'task_class': 'review'}
    if case == 'exact_retained':
        correlation = NativeBinding('job', 'task', 'native-1', 'r', 'p', 'm', 'main').correlation
        scheduler.create_reservation('pool', 'job', 'worker', idempotency_key=correlation)
        scheduler.schedule = lambda *a: pytest.fail('Retained Attempt must be fenced before Scheduler')
    elif case == 'unknown_reason':
        profile = {}  # Match the registered task class so access diagnostics are reached.
        with sqlite3.connect(db) as conn:
            conn.execute("UPDATE access_policy SET policy='UNRESOLVED'")
    elif case == 'low_rate':
        state['allocations']['pool']['rpm'] = 1
        profile = {}
    else:
        with sqlite3.connect(db) as conn:
            conn.execute('CREATE TABLE native_bridge_attempts (binding TEXT NOT NULL)')
            conn.execute("INSERT INTO native_bridge_attempts VALUES('not json')")
    result = invoke(service, scheduler, bindings,
                    {'task': 'original objective', 'contract': {'native': True,
                     **({'profile': profile} if profile else {})}},
                    db_path=db, session_id='main', invocation_id='job')
    assert result['main_handback']['ready'] is False
    assert result['main_handback']['dispatch_authorized'] is False
    assert result['main_handback']['execution_state'] == 'BLOCKED'
    assert calls == []
