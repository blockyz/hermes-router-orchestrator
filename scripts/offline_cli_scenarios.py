"""Synthetic public-CLI scenario data and independent ledger assertions."""
import json
import sqlite3
import time

SOURCE = 'def inclusive(n):\n    return list(range(1, n + 1))'
CASES = ('agentic', 'hybrid', 'low-rpm-oneshot', 'low-rpm-agentic',
         'queue', 'specialist-fallback', 'unknown')


def contract(case, home):
    spec = {'tasks': [{'id': 'solve', 'objective': 'compute 8+9', 'expected': '17'}]}
    if case in ('agentic', 'hybrid', 'low-rpm-agentic'):
        root = home / 'cache/scratch' / ('router-' + case)
        root.mkdir(parents=True)
        (root / 'source.py').write_text('def inclusive(n):\n    return list(range(1, n))\n')
        workspace = {'root': str(root), 'allowed': ['source.py', 'tests.json'],
                     'prohibited': 'all other paths', 'command': 'python-cases',
                     'function': 'inclusive', 'cases': [[1, [1]], [2, [1, 2]]],
                     'constraints': 'pure integer function', 'evidence': 'changes and tests'}
        spec['tasks'] = [{'id': 'fix', 'objective': 'Correct inclusive range', 'workspace': workspace}]
        if case == 'hybrid':
            spec['tasks'].append({'id': 'summary', 'objective': 'Return verified',
                                  'expected': 'verified', 'dependencies': ['fix']})
    if case == 'queue':
        spec.update(tasks=[{'id': 'alpha', 'objective': 'Return ALPHA', 'expected': 'ALPHA'},
                           {'id': 'beta', 'objective': 'Return BETA', 'expected': 'BETA'}],
                    parallel=True, wait=True, joined='ALPHA\nBETA')
    if case in ('specialist-fallback', 'unknown'):
        spec['recover'] = True
    return spec


def rows(case, route):
    z, a, main = route('z', 'koskon'), route('a', 'wowrouter'), route('sol xi', 'sealion')
    for item in (z, a, main):
        item['shared_quota_group'] += '-' + case
    if case in ('agentic', 'hybrid', 'low-rpm-agentic'):
        z.update(verified_method='AGENTIC', verified_capability='ROUTINE_CODING', tool_calling=True)
    if case in ('low-rpm-oneshot', 'low-rpm-agentic'):
        z['capacity']['rpm'] = 1
        return [z]
    if case in ('agentic', 'hybrid'):
        return [z, a]
    if case == 'queue':
        z['capacity']['concurrency'] = 1
        return [z]
    return [z, a, main]


def answer(case, body):
    messages = body.get('messages', [])
    if case in ('agentic', 'hybrid', 'low-rpm-agentic'):
        if body.get('model') == 'a':
            return {'role': 'assistant', 'content': 'verified'}
        if any(m.get('role') == 'tool' for m in messages):
            return {'role': 'assistant', 'content': json.dumps({'source': SOURCE})}
        return {'role': 'assistant', 'content': '', 'tool_calls': [
            {'id': 'check-inclusive', 'type': 'function', 'function': {
                'name': 'check_fix', 'arguments': json.dumps({'source': SOURCE})}}]}
    if case == 'queue':
        time.sleep(2)
        return {'role': 'assistant', 'content': 'BETA' if 'Return BETA' in json.dumps(messages) else 'ALPHA'}
    return {'role': 'assistant', 'content': '17'}


def check(case, record, stdout, events, snapshot, home):
    """Never weaken the oracle on a failing scenario; retain all checks."""
    workers = [e for e in events if not e['planner'] and e['path'].endswith('/chat/completions')]
    models = [e['model'] for e in workers]
    reports = [json.loads(r['report']) for r in snapshot.get('host_runs', []) if r.get('report')]
    report = reports[-1] if reports else {}
    accepted = report.get('parent_accepted') is True
    reservations = snapshot.get('quota_reservations', [])
    run = report.get('run_id')
    selected = [r for r in reservations if r.get('run_id') == run] if run else []
    expected = 'MANAGED_EXECUTION_UNKNOWN\n' if case == 'unknown' else 'MANAGED_EXECUTION_UNAVAILABLE\n' if case == 'low-rpm-agentic' else 'ALPHA\nBETA\n' if case == 'queue' else json.dumps({'source': SOURCE}) + '\nverified\n' if case == 'hybrid' else '17\n'
    checks = {'exit': record['exit_code'] == (1 if case in ('low-rpm-agentic', 'unknown') else 0)}
    if case == 'agentic':
        checks['output'] = record['exit_code'] == 0 and 'source' in stdout
    else:
        checks['output'] = stdout == expected
    checks['acceptance'] = not accepted if case in ('low-rpm-agentic', 'unknown') else accepted
    if case in ('agentic', 'hybrid'):
        checks['ordered_sends'] = models == (['z', 'z', 'a'] if case == 'hybrid' else ['z', 'z'])
        checks['fresh_continuation_admission'] = len(selected) == len(models) and len({r['id'] for r in selected}) == len(models) and all(r['status'] == 'CONSUMED' and r['dispatched_at'] for r in selected)
        checks['tool_feedback'] = len(workers) >= 2 and any(m.get('role') == 'tool' and json.loads(m.get('content', '{}')).get('passed') is True for m in workers[1]['messages'])
        checks['verified_file'] = (home/'cache/scratch'/('router-'+case)/'source.py').read_text().strip() == SOURCE
        checks['committed_before_each_send'] = len(workers) == len(selected) and all(
            any(r['id'] == reservation['id'] and r.get('dispatched_at')
                for r in event.get('dispatch_snapshot', []))
            for event, reservation in zip(workers, selected))
    elif case == 'low-rpm-agentic':
        checks['zero_worker_sends'] = models == []
    elif case == 'low-rpm-oneshot':
        checks['one_worker_send'] = models == ['z']
    elif case == 'specialist-fallback':
        checks['next_specialist_not_main'] = models == ['z', 'z', 'a']
        checks['counted_failed_and_successful'] = len(selected) == 3 and all(r['status'] == 'CONSUMED' for r in selected)
        checks['native_policy_retry'] = report.get('retries') == 1 and report.get('fallbacks') == 1
        checks['fresh_claims'] = len(workers) == len(selected) and all(
            any(r['id'] == reservation['id'] and r.get('dispatched_at')
                for r in event.get('dispatch_snapshot', []))
            for event, reservation in zip(workers, selected))
    elif case == 'queue':
        checks['both_branches'] = models == ['z', 'z']
        checks['parallel_graph_preserved'] = report.get('parallel_width') == 2 and all(not child['dependencies'] for child in report.get('task_outputs', {}).values())
        checks['serialized_receipts'] = len(workers) == 2 and workers[1]['received_at'] - workers[0]['received_at'] >= 2
    elif case == 'unknown':
        checks['single_send_no_fallback'] = models == ['z']
        checks['held_unknown'] = len(selected) == 1 and selected[0]['status'] == 'UNKNOWN_OUTCOME'
    return checks


def snapshot(path):
    if not path.exists():
        return {}
    with sqlite3.connect(f'file:{path}?mode=ro', uri=True) as db:
        tables = [r[0] for r in db.execute("select name from sqlite_master where type='table'")]
        return {table: [dict(zip([d[0] for d in cursor.description], row)) for row in cursor]
                for table in tables if (cursor := db.execute('select * from "'+table+'"')) is not None}
