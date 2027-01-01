"""Contained legacy-worker requirement projection; no real provider claims."""
import json
import sqlite3
import time
from contextlib import closing

import pytest

from desktop_router.test_managed import job, reply, route  # noqa: F401
from router import registry


def workspace_task(tmp_path):
    root = tmp_path / 'cache/scratch/router-requirement-proof'
    root.mkdir(parents=True)
    from desktop_router.test_workspace import BAD
    (root / 'source.py').write_text(BAD)
    return {'id': 'fix', 'objective': 'repair inclusive', 'workspace': {
        'root': str(root), 'allowed': ['source.py'], 'prohibited': 'all other paths',
        'command': 'python-cases', 'function': 'inclusive', 'cases': [[1, [1]]],
        'constraints': 'pure integer function', 'evidence': 'changes and tests'}}


def proof():
    return {'source': 'controlled synthetic named-tool fixture', 'state': 'VERIFIED',
            'valid_until': int(time.time()) + 300, 'tools': ['check_fix']}


def test_worker_projects_exact_trusted_requirement_binding(job, tmp_path):  # noqa: F811
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    rows[0]['upstream_model_id'] = 'underlying-model'
    rows[0]['requirement_evidence'] = proof()
    wire.post.return_value = reply(code=402)
    result = run(workspace_task(tmp_path))
    assert result['model_calls'] == 1
    state = json.loads((tmp_path / 'routes.json').read_text())
    assert state['routes'] == {'coder': 'coder'}
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        stored = db.execute('SELECT * FROM route_requirement_evidence').fetchone()
    assert stored[:7] == ('coder', 'koskon', 'underlying-model', 'coder', 'AGENTIC',
                          'ROUTINE_CODING', 'coding')
    assert json.loads(stored[7]) == rows[0]['requirement_evidence']


@pytest.mark.parametrize('change', ['missing', 'expired', 'other-tool', 'unverified'])
def test_worker_requires_current_named_tool_proof(job, tmp_path, change):  # noqa: F811
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    evidence = proof()
    if change == 'expired':
        evidence['valid_until'] = int(time.time()) - 1
    if change == 'other-tool':
        evidence['tools'] = ['unrelated']
    if change == 'unverified':
        evidence['state'] = 'UNKNOWN'
    rows[0]['requirement_evidence'] = None if change == 'missing' else evidence
    result = run(workspace_task(tmp_path))
    assert result['model_calls'] == 0
    assert result['task_outputs']['fix']['attempts'] == []
    assert 'unverified_named_tools' in result['task_outputs']['fix']['routing']['rejected'][0]['reasons']
    wire.post.assert_not_called()


def test_worker_refresh_removes_old_requirement_proof(job, tmp_path):  # noqa: F811
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    rows[0]['requirement_evidence'] = proof()
    task = workspace_task(tmp_path)
    wire.post.return_value = reply(code=402)
    assert run(task)['model_calls'] == 1
    rows[0].pop('requirement_evidence')
    wire.post.reset_mock()
    assert run(task)['model_calls'] == 0
    wire.post.assert_not_called()
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute('SELECT * FROM route_requirement_evidence').fetchall() == []
