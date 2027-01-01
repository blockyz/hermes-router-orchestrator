"""Only literal managed readiness may unlock accepted dependency outputs."""
import pytest

from desktop_router.native_entry import invoke


@pytest.mark.parametrize('ready', [1, 'true', 'false', [True], {'verified': True}])
def test_truthy_non_boolean_readiness_never_unlocks_dependency(monkeypatch, tmp_path, ready):
    calls = []

    def execute(*args, **kwargs):
        calls.append(kwargs['contract'].task_id)
        return {'execution_status': 'SUCCEEDED', 'summary': 'unverified output',
                'acceptance_status': 'UNVERIFIED', 'settlement_status': 'UNKNOWN',
                'managed_ready': ready}

    monkeypatch.setattr('desktop_router.native_runtime.execute_native', execute)
    result = invoke(None, None, {}, {'task': 'Preserve dependency acceptance', 'contract': {
        'native': True, 'tasks': [{'id': 'producer', 'objective': 'produce'},
                                 {'id': 'consumer', 'objective': 'consume',
                                  'dependencies': ['producer']}]}},
        db_path=tmp_path / 'db', session_id='main', invocation_id='job')
    assert calls == ['producer']
    assert result['tasks'][1]['execution_status'] == 'BLOCKED'
    assert result['tasks'][0]['summary'] == 'unverified output'
    assert result['managed_ready'] is False
    assert result['acceptance_status'] == 'UNVERIFIED'


@pytest.mark.parametrize('ready', [1, 'true', 'false', [True], {'verified': True}])
def test_batch_acceptance_requires_literal_managed_readiness(monkeypatch, tmp_path, ready):
    monkeypatch.setattr('desktop_router.native_runtime.execute_native', lambda *a, **k: {
        'execution_status': 'SUCCEEDED', 'summary': 'preserved result',
        'acceptance_status': 'UNVERIFIED', 'settlement_status': 'UNKNOWN',
        'managed_ready': ready})
    result = invoke(None, None, {}, {'task': 'Do not promote unverified results', 'contract': {
        'native': True, 'tasks': [{'id': 'producer', 'objective': 'produce'}]}},
        db_path=tmp_path / 'db', session_id='main', invocation_id='job')
    assert result['acceptance_status'] == 'UNVERIFIED'
    assert result['managed_ready'] is False
    assert result['tasks'][0]['summary'] == 'preserved result'
