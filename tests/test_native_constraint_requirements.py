"""Native intake must not drop explicit fit requirements inside constraints."""
import sqlite3

import pytest

from desktop_router.native_entry import invoke, native_contract
from desktop_router.test_native_runtime import runtime  # noqa: F401


@pytest.mark.parametrize('field,value', [
    ('required_context_tokens', 65536), ('required_output_tokens', 8192),
    ('required_repository_access', True),
])
@pytest.mark.parametrize('batch', [False, True])
def test_constraint_requirements_block_unqualified_native_launch(runtime, field, value, batch):  # noqa: F811
    db, scheduler, service, calls, bindings, _ = runtime
    profile = {'capability': 'ROUTINE_CODING', 'task_class': 'coding',
               'constraints': {field: value}}
    contract = {'native': True, 'tasks': [{'id': 'work', 'objective': 'work', 'profile': profile}]} if batch else {
        'native': True, 'profile': profile}
    result = invoke(service, scheduler, bindings, {'task': 'work', 'contract': contract},
                    db_path=db, session_id='parent', invocation_id='job')
    assert calls == []
    report = result['tasks'][0] if batch else result
    assert report['status'] == 'BLOCKED'
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM quota_reservations').fetchone() == (0,)
        assert conn.execute('SELECT count(*) FROM pool_calls').fetchone() == (0,)


@pytest.mark.parametrize('field,value', [
    ('required_context_tokens', True), ('required_context_tokens', 0),
    ('required_context_tokens', '65536'), ('required_output_tokens', -1),
    ('required_output_tokens', False), ('required_repository_access', 'false'),
    ('required_repository_access', None),
])
def test_invalid_constraint_fit_rejected_before_any_task(field, value):
    assert native_contract({'native': True, 'tasks': [
        {'id': 'first', 'objective': 'valid'},
        {'id': 'second', 'objective': 'invalid', 'profile': {
            'capability': 'ROUTINE_CODING', 'task_class': 'coding',
            'constraints': {field: value}}}]}) is False


@pytest.mark.parametrize('field,lower,higher', [
    ('required_context_tokens', 32768, 65536), ('required_output_tokens', 4096, 8192),
    ('required_repository_access', False, True),
])
@pytest.mark.parametrize('reverse', [False, True])
def test_requirement_sources_keep_stricter_value_and_original_constraints(monkeypatch, tmp_path, field, lower, higher, reverse):
    captured = []
    monkeypatch.setattr('desktop_router.native_runtime.execute_native', lambda *a, **kw: (
        captured.append(kw['contract']) or {'execution_status': 'SUCCEEDED', 'managed_ready': False}))
    direct, nested = (higher, lower) if reverse else (lower, higher)
    profile = {'capability': 'ROUTINE_CODING', 'task_class': 'coding',
               field: direct, 'constraints': {field: nested, 'custom_requirement': 'preserve'}}
    invoke(None, None, {}, {'task': 'work', 'contract': {'native': True, 'profile': profile}},
           db_path=tmp_path / 'absent.db', session_id='parent', invocation_id='job')
    assert getattr(captured[0], field) == higher
    assert captured[0].constraints == profile['constraints']
    assert profile[field] == direct


def test_exact_route_proof_allows_nested_requirements(runtime):  # noqa: F811
    from tests.test_requirement_claim_revalidation import required_runtime
    db, scheduler, service, calls, bindings, _, _ = required_runtime(runtime)
    result = invoke(service, scheduler, bindings, {'task': 'work', 'contract': {
        'native': True, 'profile': {'capability': 'ROUTINE_CODING', 'task_class': 'coding',
            'constraints': {'required_context_tokens': 65536, 'required_output_tokens': 8192,
                            'required_repository_access': True}}}},
        db_path=db, session_id='parent', invocation_id='job')
    assert result['execution_status'] == 'SUCCEEDED'
    assert result['settlement_status'] == 'UNKNOWN'
    assert len(calls) == 1
