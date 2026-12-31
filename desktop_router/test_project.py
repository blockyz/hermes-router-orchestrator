"""Operator-approved project edits, staged checks and guarded final delivery."""
import json
import sys

import pytest

from desktop_router.project import Project
from desktop_router.test_managed import job  # noqa: F401


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.setenv('HERMES_HOME', str(home))
    root = tmp_path / 'repo'
    root.mkdir()
    (root / 'calc.py').write_text('def add(a, b):\n    return a - b\n')
    (root / 'verify.py').write_text('import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).parent))\nfrom calc import add\nassert add(2, 3) == 5\n')
    approval = {'root': str(root), 'allowed': ['calc.py'], 'inputs': ['verify.py'],
                'checks': [[sys.executable, '-IB', 'verify.py']], 'execute_generated_code': True}
    (home / 'router-projects.json').write_text(json.dumps({'demo': approval}))
    scope = Project({'project': 'demo'}, 'build')
    return scope, root, home


def test_project_prompt_names_only_available_tool(project):
    scope, _root, _home = project
    scope.before['calc.py'] = 'آجر پازلی'.encode()
    prompt = scope.prompt('Repair addition')
    assert 'آجر پازلی' in prompt
    assert 'The only available tool is check_fix.' in prompt
    assert 'Do not emit example or placeholder tool calls.' in prompt
    assert 'Call it once per round' in prompt


def test_project_stage_then_commit(project):
    scope, root, _home = project
    old = (root / 'calc.py').read_text()
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    outcome = scope.check_candidate(json.dumps(files))
    assert outcome['passed'], outcome
    assert (root / 'calc.py').read_text() == old
    from types import SimpleNamespace
    task = SimpleNamespace(task_id='build', constraints={'workspace': scope.spec},
                           acceptance_criteria=[SimpleNamespace(expected_result=scope.spec)])
    assert scope.verify(task, json.dumps({'files': files}))
    assert (root / 'calc.py').read_text() == files['calc.py']
    assert scope.report['exit'] == 0


def test_exact_edits_checked_as_complete_files(project):
    scope, root, _ = project
    old = (root / 'calc.py').read_bytes()
    result = scope.check_candidate(json.dumps({'calc.py': [['a - b', 'a + b']]}))
    assert result['passed'] and scope.checked == {'calc.py': old.decode().replace('a - b', 'a + b')}
    assert (root / 'calc.py').read_bytes() == old
    for invalid in [[], [['', 'x']], [['a', 'x']], [['missing', 'x']], [['b', 1]],
                    [['a - b', 'a + b'], ['a + b', 'a - b']]]:
        with pytest.raises(ValueError):
            scope.check_candidate(json.dumps({'calc.py': invalid}))
        assert scope.checked is None
    with pytest.raises(ValueError):
        scope.check_candidate(json.dumps({'verify.py': [['assert', 'pass']]}))


def test_project_rejects_unapproved_path(project):
    scope, _root, _home = project
    with pytest.raises(ValueError):
        scope.check_candidate(json.dumps({'../escape.py': 'x=1'}))


def test_project_rejects_concurrent_change(project):
    scope, root, _home = project
    (root / 'calc.py').write_text('owner changed this\n')
    with pytest.raises(ValueError):
        scope.check_candidate(json.dumps({'calc.py': 'def add(a,b): return a+b'}))


def test_project_failed_checks_do_not_write(project):
    scope, root, _home = project
    before = (root / 'calc.py').read_bytes()
    assert not scope.check_candidate(json.dumps({'calc.py': 'def add(a,b): return 0'}))['passed']
    assert (root / 'calc.py').read_bytes() == before


def test_project_requires_explicit_execution_permission(project):
    _scope, _root, home = project
    manifest = home / 'router-projects.json'
    data = json.loads(manifest.read_text())
    data['demo']['execute_generated_code'] = False
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        Project({'project': 'demo'}, 'build')


def test_project_worker_lifecycle(project, job):  # noqa: F811
    from desktop_router.test_managed import child, reply, route
    _scope, root, home = project
    run, rows, wire = job
    os_home = str(home)
    import os
    os.environ['HERMES_HOME'] = os_home
    rows[:] = [route('z', 'koskon', 'AGENTIC'), route('sealion coding', 'sealion', 'AGENTIC')]
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    calls = [{'id': 'project-check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    wire.post.side_effect = [reply(None, calls=calls), reply(json.dumps({'files': files}))]
    task = child(workspace={'project': 'demo'})
    task.pop('expected')
    result = run(task, recover=True)
    assert result['parent_accepted'], result
    assert result['workspace']['changed'] == ['calc.py']
    assert (root / 'calc.py').read_text() == files['calc.py']
    assert [call.args[3] for call in wire.post.call_args_list] == [100, 100]


def test_project_operator_output_budget_reaches_dispatch(project, job, monkeypatch):  # noqa: F811
    from desktop_router.test_managed import child, reply, route
    _scope, _root, home = project
    manifest = home / 'router-projects.json'
    policy = json.loads(manifest.read_text())
    policy['demo']['max_output_tokens'] = 4096
    manifest.write_text(json.dumps(policy))
    run, rows, wire = job
    import os
    os.environ['HERMES_HOME'] = str(home)
    rows[:] = [route('sealion coding', 'sealion', 'AGENTIC')]
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    calls = [{'id': 'budget-check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    import time
    from types import SimpleNamespace

    from desktop_router import worker

    elapsed = [0]
    monkeypatch.setattr(worker, 'time', SimpleNamespace(time=time.time,
                        monotonic=lambda: time.monotonic() + elapsed[0]))

    def slow_first(*args):
        if elapsed[0] == 0:
            elapsed[0] = 130
            return reply(None, calls=calls)
        return reply(json.dumps({'files': files}))

    wire.post.side_effect = slow_first

    task = child(workspace={'project': 'demo'})
    task.pop('expected')
    result = run(task, recover=True)
    assert result['parent_accepted'], result
    assert len(wire.post.call_args_list) == 2
    assert [call.args[3] for call in wire.post.call_args_list] == [150, 150]
    assert all(json.loads(call.args[2])['max_tokens'] == 4096
               for call in wire.post.call_args_list)


def test_unspecified_project_budget_uses_strictest_route_limit(job, project):  # noqa: F811
    from desktop_router.test_managed import reply, route
    run, rows, wire = job
    row = route('z', 'koskon', 'AGENTIC')
    row['max_output_tokens'] = 24000
    row['capacity']['max_output_tokens'] = 12000
    rows[:] = [row]
    wire.post.return_value = reply('invalid')
    run({'id': 'fix', 'objective': 'repair', 'workspace': {'project': 'demo'}})
    assert json.loads(wire.post.call_args.args[2])['max_tokens'] == 12000


@pytest.mark.parametrize('budget,cap', [(16384, 12000), (16384, 24000)])
def test_project_route_ceiling(job, project, budget, cap):  # noqa: F811
    from desktop_router.test_managed import reply, route
    _, _, home = project
    manifest = home / 'router-projects.json'
    policy = json.loads(manifest.read_text())
    policy['demo']['max_output_tokens'] = budget
    manifest.write_text(json.dumps(policy))
    run, rows, wire = job
    rows[:] = [dict(route('z', 'koskon', 'AGENTIC'), max_output_tokens=cap)]
    wire.post.return_value = reply('invalid')
    run({'id': 'fix', 'objective': 'repair', 'workspace': {'project': 'demo'}})
    assert json.loads(wire.post.call_args.args[2])['max_tokens'] == min(budget, cap)


@pytest.mark.parametrize('fragment', ['', 'unfinished draft'])
def test_length_then_qualified_fallback(job, project, fragment):  # noqa: F811
    from desktop_router.test_managed import reply, route
    from orchestrator.cliproxy_adapter import HttpResponse
    run, rows, wire = job
    rows[:] = [route('z', 'koskon', 'AGENTIC'), route('a', 'wowrouter', 'AGENTIC')]
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    calls = [{'id': 'fix', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    truncated = HttpResponse(200, {}, reply(fragment).body.replace(b'"stop"', b'"length"'))
    wire.post.side_effect = [truncated, truncated, reply(None, calls=calls), reply(json.dumps({'files': files}))]
    result = run({'id': 'fix', 'objective': 'repair', 'workspace': {'project': 'demo'}}, recover=True)
    assert result['parent_accepted'] and result['fallbacks'] == 1
    requests = [json.loads(c.args[2]) for c in wire.post.call_args_list]
    first, second, third, last = requests
    assert first['model'] == second['model'] != third['model'] == last['model']
    assert len(second['messages']) > len(first['messages'])
    assert first['messages'] == third['messages']
    attempts = result['task_outputs']['fix']['attempts']
    assert len({a['reservation_id'] for a in attempts}) == 4
    assert [a['kind'] for a in attempts] == ['initial', 'continuation', 'fallback', 'continuation']
    assert all(a['settlement'] == 'CONSUMED' for a in attempts)


@pytest.mark.parametrize('budget', [True, 0, -1, 2**63, '4096'])
def test_project_rejects_invalid_operator_output_budget(project, budget):
    _scope, _root, home = project
    manifest = home / 'router-projects.json'
    policy = json.loads(manifest.read_text())
    policy['demo']['max_output_tokens'] = budget
    manifest.write_text(json.dumps(policy))
    with pytest.raises(ValueError):
        Project({'project': 'demo'}, 'build')


def test_project_mixed_unknown_tool_batch_has_no_effects(project, job):  # noqa: F811
    from desktop_router.test_managed import child, reply, route
    _scope, root, home = project
    run, rows, wire = job
    import os
    os.environ['HERMES_HOME'] = str(home)
    rows[:] = [route('sealion coding', 'sealion', 'AGENTIC')]
    original = (root / 'calc.py').read_bytes()
    calls = [{'id': 'unknown', 'type': 'function', 'function': {
        'name': 'example_function_name', 'arguments': '{}'}},
        {'id': 'valid', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps({
            'calc.py': 'def add(a,b): return a+b\n'})})}}]
    wire.post.return_value = reply(None, calls=calls)
    task = child(workspace={'project': 'demo'})
    task.pop('expected')
    result = run(task, recover=True)
    assert not result['parent_accepted']
    assert result['model_calls'] == 1
    assert result['workspace']['passed'] == 0
    assert result['workspace']['changed'] == []
    assert (root / 'calc.py').read_bytes() == original


def test_project_repair_anchor_with_fresh_continuations(job, project):  # noqa: F811
    from desktop_router.test_managed import reply, route
    _, root, _ = project
    run, rows, wire = job
    rows[:] = [route('z', 'koskon', 'AGENTIC')]

    def edit(old, call_id):
        source = json.dumps({'calc.py': [[old, 'a + b']]})
        return reply(None, calls=[{'id': call_id, 'type': 'function', 'function': {
            'name': 'check_fix', 'arguments': json.dumps({'source': source})}}])

    def respond(url, headers, body, timeout):
        observations = [json.loads(m['content']) for m in json.loads(body)['messages']
                        if m['role'] == 'tool']
        assert 'a - b' in (root / 'calc.py').read_text()
        if not observations:
            return edit('missing', 'first')
        if len(observations) == 1:
            assert observations[0]['error'] == 'exact_edit_anchor_not_unique_or_missing'
            return edit('a - b', 'second')
        return reply(json.dumps({'checked_sha256': observations[-1]['checked_sha256']}))

    wire.post.side_effect = respond
    result = run({'id': 'fix', 'objective': 'repair', 'workspace': {'project': 'demo'}})
    assert result['parent_accepted'] and result['model_calls'] == 3
    attempts = result['task_outputs']['fix']['attempts']
    assert len({a['reservation_id'] for a in attempts}) == 3
    assert [a['kind'] for a in attempts] == ['initial', 'continuation', 'continuation']
    assert all(a['settlement'] == 'CONSUMED' for a in attempts)
    assert 'a + b' in (root / 'calc.py').read_text()


def test_project_mixed_chain_preserves_approved_check_log_input(project, job):  # noqa: F811
    """Host check capture must not overwrite a legitimately approved input."""
    import os
    import sqlite3

    from desktop_router.test_managed import child, reply, route
    from router import registry

    _scope, root, home = project
    os.environ['HERMES_HOME'] = str(home)
    log_name = 'router-check-output.log'
    (root / log_name).write_text('operator reference data\n')
    manifest = home / 'router-projects.json'
    policy = json.loads(manifest.read_text())
    policy['demo']['inputs'].append(log_name)
    manifest.write_text(json.dumps(policy))
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC'), route('writer', 'wowrouter')]
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    final = json.dumps({'files': files})
    calls = [{'id': 'mixed-check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]

    def respond(url, headers, body, timeout):
        payload = json.loads(body)
        if payload['model'] == 'writer':
            assert 'tools' not in payload
            inputs = json.loads(payload['messages'][-1]['content'])['inputs']
            assert len(inputs) == 1 and inputs[0]['producer'] == 'build'
            assert json.loads(inputs[0]['content']) == {'files': files}
            assert (root / 'calc.py').read_text() == files['calc.py']
            with sqlite3.connect(registry.ROUTER_DB) as db:
                assert db.execute('SELECT task,status FROM task_history').fetchall() == [('build', 'success')]
            return reply('verified')
        observations = [json.loads(m['content']) for m in payload['messages'] if m['role'] == 'tool']
        if observations:
            assert observations[-1]['passed']
            return reply(final)
        return reply(None, calls=calls)

    wire.post.side_effect = respond
    result = run({'id': 'build', 'objective': 'Repair addition', 'workspace': {'project': 'demo'}},
                 child('summary', dependencies=['build'], expected='verified'))
    assert result['parent_accepted'], result
    assert result['model_calls'] == 3
    assert result['task_outputs']['build']['execution_mode'] == 'AGENTIC'
    assert result['task_outputs']['summary']['execution_mode'] == 'ONE_SHOT'
    assert (root / log_name).read_text() == 'operator reference data\n'
    assert result['workspace']['changed'] == ['calc.py']


def test_hybrid_large_project_keeps_window_after_accepted_input(job, project):  # noqa: F811
    from desktop_router.test_managed import child, reply, route

    _, root, home = project
    manifest = home / 'router-projects.json'
    policy = json.loads(manifest.read_text())
    policy['demo']['max_output_tokens'] = 12000
    manifest.write_text(json.dumps(policy))
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC'), route('review', 'wowrouter')]
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    calls = [{'id': 'add', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    wire.post.side_effect = [reply('5'), reply(None, calls=calls), reply(json.dumps({'files': files}))]
    result = run(child('example', expected='5'), {'id': 'build', 'objective': 'repair',
                 'workspace': {'project': 'demo'}, 'dependencies': ['example']}, recover=True)
    assert result['parent_accepted']
    assert (root / 'calc.py').read_text() == files['calc.py']
    review, build, continuation = wire.post.call_args_list
    assert json.loads(build.args[2])['messages'][-1]['content'].find('example') >= 0
    assert [c.args[3] for c in (review, build, continuation)] == [100, 150, 150]


def test_project_mixed_chain_timeout_blocks_dependent_without_commit(project, job):  # noqa: F811
    import os

    from desktop_router.test_managed import child, reply, route

    _scope, root, home = project
    os.environ['HERMES_HOME'] = str(home)
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC'), route('writer', 'wowrouter')]
    original = (root / 'calc.py').read_bytes()
    files = {'calc.py': 'def add(a, b):\n    return a + b\n'}
    calls = [{'id': 'timeout-check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    wire.post.side_effect = [reply(None, calls=calls), TimeoutError()]
    result = run({'id': 'build', 'objective': 'Repair addition', 'workspace': {'project': 'demo'}},
                 child('summary', dependencies=['build'], expected='verified'), recover=True)
    assert not result['parent_accepted']
    assert result['model_calls'] == wire.post.call_count == 2
    assert result['fallbacks'] == 0
    assert result['task_outputs']['build']['attempts'][-1]['settlement'] == 'UNKNOWN_OUTCOME'
    assert result['task_outputs']['summary']['status'] == 'blocked'
    assert result['task_outputs']['summary']['attempts'] == []
    assert result['workspace']['changed'] == []
    assert (root / 'calc.py').read_bytes() == original


def test_project_input_symlink_rejected(project):
    _scope, root, _home = project
    target = root / 'verify.py'
    target.unlink()
    try:
        target.symlink_to(root / 'calc.py')
    except OSError:
        pytest.skip('symlink privilege unavailable')
    with pytest.raises(ValueError):
        Project({'project': 'demo'}, 'build')


@pytest.fixture
def fresh(project, monkeypatch):
    _, root, home = project
    monkeypatch.setenv('HERMES_HOME', str(home))
    target = root / 'new'
    check = 'from pathlib import Path; assert Path("src/doc.fa").read_bytes() == b"ok"'
    policy = {'root': str(target), 'create_tree': True, 'execute_generated_code': True,
              'checks': [[sys.executable, '-IB', '-c', check]]}
    (home / 'router-projects.json').write_text(json.dumps({'fresh': policy}))
    return target


def test_checked_digest_via_worker(job, fresh):  # noqa: F811
    import hashlib

    from desktop_router.test_managed import reply, route
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    files = {'src/doc.fa': 'ok', 'notes/intro': 'آجر'}
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    calls = [{'id': 'check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    wire.post.side_effect = [reply(None, calls=calls), reply(json.dumps({'checked_sha256': digest}))]
    result = run({'id': 'docs', 'objective': 'Write docs', 'workspace': {'project': 'fresh'}})
    assert result['parent_accepted'], result
    assert digest in str(wire.post.call_args)
    assert (fresh / 'notes/intro').read_text(encoding='utf-8') == 'آجر'


def test_stale_digest_rejected(fresh):
    from types import SimpleNamespace
    scope = Project({'project': 'fresh'}, 'docs')
    first = scope.check_candidate(json.dumps({'src/doc.fa': 'ok'}))
    assert scope.check_candidate(json.dumps({'src/doc.fa': 'ok', 'extra': 'new'}))['passed']
    task = SimpleNamespace(task_id='docs', constraints={'workspace': scope.spec},
                           acceptance_criteria=[SimpleNamespace(expected_result=scope.spec)])
    with pytest.raises(ValueError):
        scope.verify(task, json.dumps({'checked_sha256': first['checked_sha256']}))
    assert not fresh.exists()


def test_create_verified_tree_via_worker(job, fresh):  # noqa: F811
    from desktop_router.test_managed import reply, route
    run, rows, wire = job
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    files = {f'content/{n}.md': str(n) for n in range(40)}
    files['src/doc.fa'] = 'ok'
    calls = [{'id': 'tree-check', 'type': 'function', 'function': {
        'name': 'check_fix', 'arguments': json.dumps({'source': json.dumps(files)})}}]
    wire.post.side_effect = [reply(None, calls=calls), reply(json.dumps({'files': files}))]
    result = run({'id': 'docs', 'objective': 'Create a publication', 'workspace': {'project': 'fresh'}})
    assert result['parent_accepted'], result
    assert set(result['workspace']['changed']) == set(files)
    assert {f.relative_to(fresh).as_posix(): f.read_bytes() for f in fresh.rglob('*')
            if f.is_file()} == {k: v.encode() for k, v in files.items()}


@pytest.mark.parametrize('name', ['../outside', '/root', 'C:/temp', 'a:b', 'a//b', 'a/./b',
                                  'dir./x', 'dir /x', 'NUL.txt', '.env', 'a/.git/config', 'a\\b'])
def test_fresh_denies_unsafe_paths(fresh, name):
    scope = Project({'project': 'fresh'}, 'docs')
    with pytest.raises(ValueError):
        scope.check_candidate(json.dumps({name: 'x'}))
    assert not fresh.exists()


def test_fresh_checks_and_destination_race(fresh):
    from types import SimpleNamespace
    scope = Project({'project': 'fresh'}, 'docs')
    for files in ({'a': 'x', 'A': 'z'}, {'a': 'x', 'A/b': 'z'}):
        with pytest.raises(ValueError):
            scope.check_candidate(json.dumps(files))
    assert not scope.check_candidate(json.dumps({'src/doc.fa': 'wrong'}))['passed']
    files = {'src/doc.fa': 'ok'}
    assert scope.check_candidate(json.dumps(files))['passed']
    assert not fresh.exists()
    fresh.mkdir()
    (fresh / 'owner').write_bytes(b'keep')
    task = SimpleNamespace(task_id='docs', constraints={'workspace': scope.spec},
                           acceptance_criteria=[SimpleNamespace(expected_result=scope.spec)])
    with pytest.raises(ValueError):
        scope.verify(task, json.dumps({'files': files}))
    assert (fresh / 'owner').read_bytes() == b'keep'
    assert not (fresh / 'src').exists()


def test_distinct_mutations_are_task_bound(job, fresh):  # noqa: F811
    import os
    from pathlib import Path

    from desktop_router.test_managed import reply, route
    run, rows, wire = job
    manifest = Path(os.environ['HERMES_HOME']) / 'router-projects.json'
    data = json.loads(manifest.read_text())
    other = fresh.with_name('other')
    data['other'] = {**data['fresh'], 'root': str(other)}
    manifest.write_text(json.dumps(data))
    rows[:] = [route('coder', 'koskon', 'AGENTIC')]
    tasks = []
    responses = []
    for index, name in enumerate(('fresh', 'other')):
        files = {'src/doc.fa': 'ok', 'name.txt': name}
        calls = [{'id': name, 'type': 'function', 'function': {
            'name': f'check_fix_{index}', 'arguments': json.dumps({'source': json.dumps(files)})}}]
        responses.extend([reply(None, calls=calls), reply(json.dumps({'files': files}))])
        tasks.append({'id': name, 'objective': 'Create publication', 'workspace': {'project': name},
                      'dependencies': ['fresh'] if index else []})
    wire.post.side_effect = responses
    result = run(*tasks)
    assert result['parent_accepted'], json.dumps(result)
    for name, root in [('fresh', fresh), ('other', other)]:
        assert (root / 'name.txt').read_text() == name
        assert result['workspace']['by_task'][name]['exit'] == 0


def test_repeated_root_rejected_before_dispatch(job, fresh):  # noqa: F811
    run, _, wire = job
    with pytest.raises(ValueError, match='Overlapping mutable roots'):
        run(*[{'id': key, 'objective': key, 'workspace': {'project': 'fresh'}}
              for key in ('first', 'second')])
    assert not fresh.exists()
    wire.post.assert_not_called()
