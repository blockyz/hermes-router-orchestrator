"""Exact attributable native Task history filters, without aliasing or writes."""
import json

import pytest

from desktop_router.native import NativeBinding
from desktop_router.native_bridge import NativeExecutionBridge
from tests.test_native_intelligence_history import WORKER, invoke


@pytest.mark.parametrize('field', ['job', 'task', 'route', 'provider'])
def test_public_native_history_exact_identity_filter(tmp_path, field):
    db = tmp_path / 'advanced-router-runtime/router.db'
    db.parent.mkdir()
    bridge = NativeExecutionBridge(None, db)
    first = NativeBinding('job-a', 'task-a', 'attempt-a', 'route-a', 'provider-a', 'model', 'parent')
    second = NativeBinding('job-b', 'task-b', 'attempt-b', 'route-b', 'provider-b', 'model', 'parent')
    bridge._claim(first)
    bridge._claim(second)
    before = db.read_bytes()
    for value, expected in ((getattr(first, field), 1), (getattr(first, field).upper(), 0),
                            ("x' OR 1=1 --", 0)):
        result = invoke(WORKER, tmp_path, {'native_history': {field: value}})
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert report['attempt_count'] == expected
        assert all(row['binding'][field] == value for row in report['attempts'])
    assert db.read_bytes() == before


def test_public_native_history_filters_are_conjunctive(tmp_path):
    db = tmp_path / 'advanced-router-runtime/router.db'
    db.parent.mkdir()
    bridge = NativeExecutionBridge(None, db)
    bridge._claim(NativeBinding('job-a', 'task-a', 'a', 'route-a', 'provider', 'model', 'parent'))
    bridge._claim(NativeBinding('job-a', 'task-b', 'b', 'route-b', 'provider', 'model', 'parent'))
    before = db.read_bytes()
    for options, expected in (({'job': 'job-a', 'task': 'task-b'}, 1),
                              ({'job': 'job-a', 'task': 'task-b', 'route': 'route-a'}, 0),
                              ({'job': 'job-a', 'model': 'model'}, 2)):
        result = invoke(WORKER, tmp_path, {'native_history': options})
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)['attempt_count'] == expected
    assert db.read_bytes() == before


@pytest.mark.parametrize('field', ['job', 'task', 'route', 'provider'])
@pytest.mark.parametrize('value', ['', ' ', None, 7, True, [], {}])
def test_invalid_native_identity_filter_refuses_without_storage(tmp_path, field, value):
    result = invoke(WORKER, tmp_path, {'native_history': {field: value}})
    assert result.returncode != 0
    assert 'native_history' in result.stderr
    assert not (tmp_path / 'advanced-router-runtime').exists()
