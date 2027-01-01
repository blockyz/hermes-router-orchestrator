"""Legacy lifecycle must retain requirement authorization until atomic claim."""
import importlib.util
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from desktop_router.test_native_runtime import runtime  # noqa: F401
from orchestrator.contracts import ExecutionMode, TaskContract
from orchestrator.integration import (
    ExecutionIntegrationCoordinator,
    IntegrationError,
    SchedulerAdapter,
    SchedulerReservationAPI,
)
from orchestrator.lifecycle import ExecutionLifecycleCoordinator, LifecycleError
from orchestrator.tests.test_execution_trace import (
    FakeExecutionAdapter,
    FakeReservationAPI,
)
from tests.test_requirement_claim_revalidation import required_runtime, revoke


@pytest.mark.parametrize('change', ['delete', 'expire', 'replace'])
@pytest.mark.parametrize('injected', [False, True, 'legacy'])
def test_legacy_revoked_requirement_proof_never_sends(runtime, change, injected):  # noqa: F811
    db, scheduler, _, _, _, _, _ = required_runtime(runtime)
    adapter = SchedulerAdapter(scheduler)
    execution = FakeExecutionAdapter()
    reservation_api = FakeReservationAPI() if injected == 'legacy' else SchedulerReservationAPI(adapter)
    lifecycle = ExecutionLifecycleCoordinator(execution, reservation_api) if injected else None
    coordinator = ExecutionIntegrationCoordinator(execution, adapter, lifecycle)
    contract = TaskContract(task_id='task', parent_request_id='job', objective='work',
        required_capability='ROUTINE_CODING', task_class='coding',
        execution_mode_requirement=ExecutionMode.AGENTIC, tools=['read'],
        constraints={'required_context_tokens': 65536, 'required_output_tokens': 8192,
                     'required_repository_access': True})
    coordinator.execute_task(contract, 'job')
    revoke(db, change)
    with pytest.raises(LifecycleError, match='[Rr]equirement'):
        coordinator.start_execution(contract)
    assert execution.invocations == []
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)
        assert conn.execute('SELECT dispatched_at FROM quota_reservations').fetchone() == (None,)


@pytest.mark.parametrize(('field', 'value', 'reason'), [
    ('required_context_tokens', 65536, 'insufficient_context_tokens_evidence'),
    ('required_output_tokens', 8192, 'insufficient_output_tokens_evidence'),
    ('required_repository_access', True, 'unverified_repository_access'),
])
def test_explicit_fit_without_tools_requires_proof(runtime, field, value, reason):  # noqa: F811
    db, scheduler, _, _, _, _ = runtime
    execution = FakeExecutionAdapter()
    coordinator = ExecutionIntegrationCoordinator(execution, SchedulerAdapter(scheduler))
    contract = TaskContract(task_id='task', parent_request_id='job', objective='work',
        required_capability='ROUTINE_CODING', task_class='coding',
        execution_mode_requirement=ExecutionMode.AGENTIC, constraints={field: value})
    assert contract.tools == []
    checked, decision = coordinator.scheduler_adapter.get_checked_schedule_decision(contract, 'job', 'task')
    assert decision.selected_model is None
    assert reason in str(decision.candidates)
    assert getattr(checked, field) == value
    with pytest.raises(IntegrationError, match='No eligible model'):
        coordinator.execute_task(contract, 'job')
    assert execution.invocations == []
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)


@pytest.mark.parametrize(('field', 'value'), [
    ('required_context_tokens', 0), ('required_context_tokens', True),
    ('required_context_tokens', '65536'), ('required_context_tokens', -1),
    ('required_output_tokens', 0), ('required_output_tokens', False),
    ('required_output_tokens', 1.5), ('required_output_tokens', '8192'),
    ('required_repository_access', 'false'), ('required_repository_access', 1),
    ('required_repository_access', None),
])
def test_invalid_explicit_fit_is_rejected(field, value):
    contract = TaskContract(constraints={field: value})
    with pytest.raises(IntegrationError, match=field):
        SchedulerAdapter()._convert_contract(contract)


def test_legacy_context_budget_is_not_an_explicit_fit_requirement():
    checked = SchedulerAdapter()._convert_contract(TaskContract(constraints={'context_budget': 99999}))
    assert checked.required_context_tokens is None
    assert checked.required_output_tokens is None
    assert checked.required_repository_access is False


@pytest.mark.parametrize('source', ['constraints', 'contract'])
def test_explicit_fit_is_projected_without_changing_constraints(source):
    requirements = {'required_context_tokens': 65536, 'required_output_tokens': 8192,
                    'required_repository_access': True}
    contract = TaskContract(constraints=dict(requirements) if source == 'constraints' else None)
    if source == 'contract':
        for key, value in requirements.items():
            setattr(contract, key, value)
    checked = SchedulerAdapter()._convert_contract(contract)
    assert {key: getattr(checked, key) for key in requirements} == requirements
    assert checked.constraints == contract.constraints


@pytest.mark.parametrize('subclassed', [False, True])
def test_aliased_scheduler_uses_claim_owner_contract(runtime, monkeypatch, subclassed):  # noqa: F811
    db, scheduler, _, _, _, state, _ = required_runtime(runtime)
    alias = 'legacy_requirement_scheduler'
    spec = importlib.util.spec_from_file_location(
        alias, Path(__file__).resolve().parents[1] / 'router' / 'scheduler.py')
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, alias, module)
    spec.loader.exec_module(module)
    scheduler_type = type('ExternalScheduler', (module.Scheduler,), {'__module__': __name__}) if subclassed else module.Scheduler
    aliased = scheduler_type(str(db), state_provider=lambda: state)
    aliased.inventory_order = scheduler.inventory_order
    adapter = SchedulerAdapter(aliased)
    contract = TaskContract(task_id='task', parent_request_id='job', objective='work',
        required_capability='ROUTINE_CODING', task_class='coding',
        execution_mode_requirement=ExecutionMode.AGENTIC,
        constraints={'required_context_tokens': 65536})
    checked, decision = adapter.get_checked_schedule_decision(contract, 'job', 'task')
    assert type(checked) is module.TaskContract
    rid = aliased.create_reservation('pool', 'job', 'worker')['reservation_id']
    api = SchedulerReservationAPI(adapter)
    api.bind_claim(rid, checked, decision)
    assert api.claim_dispatch(rid)['already_dispatched'] is False
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (1,)


@pytest.mark.parametrize('scheduler', [Mock(), SimpleNamespace(schedule=Mock())])
def test_mock_scheduler_uses_canonical_contract(scheduler):
    from router.scheduler import TaskContract as SchedulerTaskContract

    checked = SchedulerAdapter(scheduler)._convert_contract(TaskContract())
    assert type(checked) is SchedulerTaskContract


def test_checked_claim_contexts_are_reservation_bound_and_snapshotted(runtime):  # noqa: F811
    _, scheduler, _, _, _, _, checked = required_runtime(runtime)
    decision = scheduler.schedule(checked, 'job', 'task')
    api = SchedulerReservationAPI(SchedulerAdapter(scheduler))
    api.bind_claim('first', checked, decision)
    checked.task_id = 'second'
    api.bind_claim('second', checked, decision)
    decision.candidates[0]['requirement_evidence'] = {'tampered': True}
    observed = []

    def claim(rid, *, contract, selected_candidate):
        observed.append((rid, contract.task_id, selected_candidate))
        return {'already_dispatched': False}

    scheduler.claim_dispatch = claim
    api.claim_dispatch('second')
    api.claim_dispatch('first')
    assert [(rid, task) for rid, task, _ in observed] == [('second', 'second'), ('first', 'task')]
    assert all(candidate['requirement_evidence'] != {'tampered': True} for _, _, candidate in observed)


def test_checked_claim_missing_context_fails_closed(runtime):  # noqa: F811
    _, scheduler, _, _, _, _ = runtime
    with pytest.raises(ValueError, match='attempt-bound'):
        SchedulerReservationAPI(SchedulerAdapter(scheduler)).claim_dispatch('unbound')


def test_legacy_injected_one_argument_claim_remains_compatible():
    scheduler = FakeReservationAPI()
    api = SchedulerReservationAPI(SchedulerAdapter(scheduler))
    reservation = scheduler.create_reservation('pool', 'job', 'worker')
    api.bind_claim(reservation['reservation_id'], None, None)
    assert api.claim_dispatch(reservation['reservation_id'])['already_dispatched'] is False


def test_checked_claim_type_error_is_not_retried_unchecked(runtime):  # noqa: F811
    _, scheduler, _, _, _, _, checked = required_runtime(runtime)
    decision = scheduler.schedule(checked, 'job', 'task')
    api = SchedulerReservationAPI(SchedulerAdapter(scheduler))
    api.bind_claim('rid', checked, decision)
    calls = []

    def claim(rid, *, contract=None, selected_candidate=None):
        calls.append((rid, contract, selected_candidate))
        raise TypeError('internal claim failure')

    scheduler.claim_dispatch = claim
    with pytest.raises(TypeError, match='internal claim failure'):
        api.claim_dispatch('rid')
    assert len(calls) == 1
    assert calls[0][1] == checked
    assert calls[0][2] == decision.candidates[0]
