"""Sequential native Tasks reuse existing Scheduler/lifecycle/history."""
import pytest

from desktop_router import native_entry


def test_native_multiple_independent_tasks_preserve_identity_and_results(monkeypatch, tmp_path):
    calls = []

    def execute(service, scheduler, bindings, **kwargs):
        calls.append(kwargs)
        return {'execution_status': 'SUCCEEDED', 'summary': kwargs['objective'],
                'acceptance_status': 'UNVERIFIED', 'settlement_status': 'UNKNOWN',
                'managed_ready': False}

    monkeypatch.setattr('desktop_router.native_runtime.execute_native', execute)
    contract = {'native': True, 'tasks': [
        {'id': 'review', 'objective': 'Review supplied API design',
         'profile': {'capability': 'REVIEW', 'task_class': 'review'}},
        {'id': 'docs', 'objective': 'Explain supplied protocol',
         'profile': {'capability': 'DOCUMENTATION', 'task_class': 'documentation'}},
    ]}
    assert native_entry.native_contract(contract)
    result = native_entry.invoke(None, None, {}, {'task': 'Two independent deliverables', 'contract': contract},
                                 db_path=tmp_path / 'db', session_id='main', invocation_id='job')
    assert [c['contract'].task_id for c in calls] == ['review', 'docs']
    assert [c['contract'].capability for c in calls] == ['REVIEW', 'DOCUMENTATION']
    assert all(c['job'] == 'job' and c['parent'] == 'main' for c in calls)
    assert [r['task_id'] for r in result['tasks']] == ['review', 'docs']
    assert [r['summary'] for r in result['tasks']] == ['Review supplied API design', 'Explain supplied protocol']
    assert result['execution_status'] == 'SUCCEEDED'
    assert result['acceptance_status'] == 'UNVERIFIED'
    assert result['settlement_status'] == 'UNKNOWN'
    assert result['managed_ready'] is False


@pytest.mark.parametrize('ready', [False, True])
def test_dependency_requires_managed_acceptance_before_consuming_output(monkeypatch, tmp_path, ready):
    calls = []

    def execute(service, scheduler, bindings, **kwargs):
        calls.append(kwargs)
        return {'execution_status': 'SUCCEEDED', 'summary': 'accepted-output',
                'acceptance_status': 'VERIFIED' if ready else 'UNVERIFIED',
                'settlement_status': 'SETTLED' if ready else 'UNKNOWN', 'managed_ready': ready}

    monkeypatch.setattr('desktop_router.native_runtime.execute_native', execute)
    result = native_entry.invoke(None, None, {}, {'task': 'dependent work', 'contract': {
        'native': True, 'tasks': [{'id': 'producer', 'objective': 'produce'},
                                 {'id': 'consumer', 'objective': 'consume', 'dependencies': ['producer']}]}},
        db_path=tmp_path / 'db', session_id='main', invocation_id='job')
    assert len(calls) == (2 if ready else 1)
    if ready:
        assert calls[1]['context']['dependency_outputs'] == {'producer': 'accepted-output'}
        assert calls[1]['contract'].dependencies == ['producer']
    else:
        assert result['tasks'][1]['execution_status'] == 'BLOCKED'
        assert result['execution_status'] == 'INCOMPLETE'
    assert result['tasks'][0]['summary'] == 'accepted-output'


@pytest.mark.parametrize('tasks', [[], [{'id': 'x', 'objective': 'x'}, {'id': 'x', 'objective': 'y'}],
    [{'id': 'x', 'objective': 'x', 'dependencies': ['later']}],
    [{'id': 'x', 'objective': 'x', 'model': 'untrusted'}],
    [{'id': 'x', 'objective': 'x', 'mode': 'ONE_SHOT'}]])
def test_invalid_native_tasks_refused(tasks):
    assert native_entry.native_contract({'native': True, 'tasks': tasks}) is False


@pytest.mark.parametrize('identity', ['UNKNOWN', 'unknown', 'UnKnOwN'])
def test_all_task_identities_validated_before_first_execution(monkeypatch, tmp_path, identity):
    calls = []
    monkeypatch.setattr('desktop_router.native_runtime.execute_native', lambda *a, **k: (
        calls.append(k) or {'execution_status': 'SUCCEEDED', 'managed_ready': False}))
    args = {'task': 'two tasks', 'contract': {'native': True, 'tasks': [
        {'id': 'first', 'objective': 'produce'}, {'id': identity, 'objective': 'invalid'}]}}
    with pytest.raises(ValueError):
        native_entry.invoke(None, None, {}, args, db_path=tmp_path / 'db',
                            session_id='main', invocation_id='job')
    assert calls == []


@pytest.mark.parametrize('error', [ValueError, OSError, RuntimeError])
def test_later_execution_exception_preserves_prior_result(monkeypatch, tmp_path, error):
    calls = []

    def execute(*args, **kwargs):
        calls.append(kwargs['contract'].task_id)
        if len(calls) == 2:
            raise error('private diagnostic must not be returned')
        return {'execution_status': 'SUCCEEDED', 'summary': 'retained result',
                'managed_ready': False, 'settlement_status': 'UNKNOWN'}

    monkeypatch.setattr('desktop_router.native_runtime.execute_native', execute)
    result = native_entry.invoke(None, None, {}, {'task': 'two tasks', 'contract': {
        'native': True, 'tasks': [{'id': 'first', 'objective': 'produce'},
                                 {'id': 'second', 'objective': 'fails'},
                                 {'id': 'third', 'objective': 'must not launch'}]}},
        db_path=tmp_path / 'db', session_id='main', invocation_id='job')
    assert calls == ['first', 'second']
    assert result['tasks'][0]['summary'] == 'retained result'
    assert result['tasks'][1]['execution_status'] == 'UNKNOWN'
    assert result['execution_status'] == 'INCOMPLETE'
    assert 'private diagnostic' not in str(result)


def test_public_schema_exposes_sequential_native_tasks():
    from desktop_router import SCHEMA

    options = SCHEMA['parameters']['properties']['contract']['oneOf']
    native = next(s for s in options if 'native' in s.get('required', []))
    assert native['properties']['tasks']['items'] == native_entry.NATIVE_TASK_SCHEMA
