"""Contained public Windows CLI native-lifecycle fixture, not live qualification.

Uses a fresh retained home, the canonical provisioner and the offline Python
socket/subprocess guard. No installed core or active profile is modified. This
is Python-level containment, not an OS firewall or arbitrary-tool sandbox.
"""
import argparse
import hashlib
import http.server
import importlib.util
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = 'NATIVE_CLI_FIXTURE_OUTPUT'


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gateway_state(home):
    """Read this disposable home's non-secret native startup status only."""
    try:
        value = json.loads((home / 'gateway_state.json').read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def wait_gateway(home, process, timeout=120):
    """Bounded readiness wait, never a model invocation/retry or acceptance."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError('Fixture Gateway exited before readiness')
        state = gateway_state(home)
        recorded_home = state.get('hermes_home')
        if (state.get('gateway_state') == 'running' and isinstance(recorded_home, str)
                and Path(recorded_home).resolve() == home.resolve()):
            return {'gateway_state': 'running', 'home_matches': True}
        time.sleep(0.5)
    raise RuntimeError('Fixture Gateway readiness timeout; no chat sent')


def inventory(review=False, requirements=False, proof=True):
    """Explicit synthetic suitability/capacity; never claims Provider evidence."""
    result = {'models': [{
        'model_id': 'worker', 'provider': 'custom', 'enabled': True,
        'usage_mode': 'active', 'verification_status': 'verified',
        'access_policy': 'NORMAL', 'tool_calling': True,
        'verified_method': 'AGENTIC', 'verified_capability': 'ROUTINE_CODING',
        'verified_task_class': 'coding', 'shared_quota_group': 'contained-pool',
        'evidence_source': 'contained synthetic CLI fixture, not live qualification',
        'capacity': {'observed_at': int(time.time()), 'remaining': 100, 'rpm': 5,
                     'concurrency': 1, 'source': 'contained synthetic capacity',
                     'allocation_type': 'rolling-local'},
        'native_binding': {'provider': 'custom', 'model': 'worker', 'route': 'fixture',
                           'rate_evidence': 'contained synthetic 5 RPM fixture'},
    }]}
    if review:
        row = result['models'][0]
        row.update(model_id='review-worker', provider='custom', verified_capability='REVIEW',
                   verified_task_class='review', shared_quota_group='contained-review-pool')
        row['native_binding']['model'] = 'review-worker'
    if requirements:
        row = result['models'][0]
        model = 'requirements-worker' if proof else 'missing-proof-worker'
        row['model_id'] = model
        row['shared_quota_group'] = ('contained-requirements-pool' if proof
                                     else 'contained-missing-proof-pool')
        row['native_binding']['model'] = model
        if proof:
            row['requirement_evidence'] = {
                'state': 'VERIFIED', 'source': 'contained synthetic exact fit proof, not live qualification',
                'valid_until': int(time.time()) + 3600,
                'context_tokens': 65536, 'output_tokens': 8192,
            }
    return result


def tool_arguments(review=False, requirements=False, multi=False):
    if multi:
        return {'task': 'Produce two independent reports', 'contract': {'native': True, 'tasks': [
            {'id': 'first', 'objective': 'Return ' + EXPECTED + ' only; do not use tools.'},
            {'id': 'second', 'objective': 'Return ' + EXPECTED + ' only; do not use tools.',
             'profile': {'capability': 'REVIEW', 'task_class': 'review'}}]}}
    contract = {'native': True}
    if review:
        contract['profile'] = {'capability': 'REVIEW', 'task_class': 'review'}
    if requirements:
        contract['profile'] = {'capability': 'ROUTINE_CODING', 'task_class': 'coding',
                               'required_context_tokens': 65536, 'required_output_tokens': 8192}
    return {'task': 'Return ' + EXPECTED + ' only; do not use tools.', 'contract': contract}


def constraint_tool_arguments():
    """Exercise nested fit input without weakening the existing direct scenario."""
    args = tool_arguments(requirements=True)
    profile = args['contract']['profile']
    profile['constraints'] = {name: profile.pop(name) for name in (
        'required_context_tokens', 'required_output_tokens')}
    return args


def snapshot(path):
    if not path.exists():
        return {}
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        names = [r['name'] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        result = {}
        for name in names:
            quoted = '"' + name.replace('"', '""') + '"'
            schema = [dict(row) for row in db.execute('PRAGMA table_info(' + quoted + ')')]
            result[name] = {'schema': schema,
                            'rows': [dict(row) for row in db.execute('SELECT * FROM ' + quoted)]}
        return result


def rows(data, table):
    return data.get(table, {}).get('rows', [])


def checks(record, stdout, events, ledger, parity, child_model='worker'):
    attempts = rows(ledger, 'native_bridge_attempts')
    reservations = rows(ledger, 'quota_reservations')
    children = [e for e in events if e.get('model') == child_model]
    replies = [m.get('content', '') for e in events if e.get('model') == 'planner'
               for m in e.get('messages', []) if m.get('role') == 'tool']
    reports = []
    for reply in replies:
        try:
            reports.append(json.loads(reply))
        except (ValueError, TypeError):
            pass
    digest = hashlib.sha256(EXPECTED.encode()).hexdigest()
    return {
        'cli_exit_zero': record['exit_code'] == 0,
        'caller_output_parity': stdout.strip() == EXPECTED,
        'installed_source_parity': bool(parity) and all(p['equal'] for p in parity),
        'one_native_child_send': len(children) == 1,
        'planner_tool_and_relay': any(r.get('summary') == EXPECTED
                                      and r.get('acceptance_status') == 'UNVERIFIED'
                                      and r.get('settlement_status') == 'UNKNOWN' for r in reports),
        'one_successful_native_attempt': len(attempts) == 1
            and attempts[0]['state'] == 'SUCCEEDED'
            and attempts[0]['native_state'] == 'SUCCEEDED',
        'acceptance_unverified': len(attempts) == 1
            and attempts[0]['acceptance_status'] == 'UNVERIFIED',
        'output_hash_parity': len(attempts) == 1 and attempts[0]['result_hash'] == digest,
        'unknown_reservation_held': len(reservations) == 1
            and reservations[0]['status'] == 'UNKNOWN_OUTCOME'
            and reservations[0]['dispatched_at'] is not None,
        'committed_launch_before_child_send': len(children) == 1
            and any(r['state'] == 'LAUNCH_INTENT' for r in
                    rows(children[0].get('dispatch_snapshot', {}), 'native_bridge_attempts')),
    }


def review_checks(record, stdout, events, ledger, parity):
    result = checks(record, stdout, events, ledger, parity, child_model='review-worker')
    arguments = []
    for event in events:
        if event.get('model') != 'planner':
            continue
        for message in event.get('messages', []):
            for call in message.get('tool_calls', []):
                function = call.get('function', {})
                if function.get('name') == 'advanced_router_run':
                    try:
                        arguments.append(json.loads(function.get('arguments', '')))
                    except (ValueError, TypeError):
                        pass
    result['explicit_review_profile_reached_handler'] = any(
        arg.get('contract') == tool_arguments(review=True)['contract'] for arg in arguments)
    result['no_coding_child_substitution'] = not any(e.get('model') == 'worker' for e in events)
    return result


def requirements_checks(record, stdout, events, ledger, parity, missing=False, constraints=False):
    """Check public fit intake and trusted projection without claiming acceptance."""
    events = [e for e in events if not (e.get('model') is None
              and e.get('path') == '/api/show' and not e.get('messages') and not e.get('tools'))]
    arguments, reports = [], []
    for event in events:
        if event.get('model') != 'planner':
            continue
        for message in event.get('messages', []):
            for call in message.get('tool_calls', []):
                function = call.get('function', {})
                if function.get('name') == 'advanced_router_run':
                    try:
                        arguments.append(json.loads(function.get('arguments', '')))
                    except (ValueError, TypeError):
                        pass
            if message.get('role') == 'tool':
                try:
                    reports.append(json.loads(message.get('content', '')))
                except (ValueError, TypeError):
                    pass
    if missing:
        result = {
            'cli_exit_zero': record['exit_code'] == 0,
            'installed_source_parity': bool(parity) and all(p['equal'] for p in parity),
            'blocked_report_not_accepted': any(isinstance(r, dict)
                and r.get('status') == 'BLOCKED' and r.get('managed_ready') is False
                and r.get('acceptance') == 'NOT_EVALUATED' for r in reports),
            'zero_child_sends': not any(e.get('model') != 'planner' for e in events),
            'zero_new_attempts': not rows(ledger, 'native_bridge_attempts'),
            'zero_new_reservations': not rows(ledger, 'quota_reservations'),
            'zero_new_pool_calls': not rows(ledger, 'pool_calls'),
            # A blocked proposal preserves the objective, which may itself quote
            # EXPECTED. An echoed requirement is not a delivered success summary.
            'no_success_output': stdout.strip() != EXPECTED and not any(
                isinstance(r, dict) and r.get('summary') == EXPECTED for r in reports),
        }
    else:
        result = checks(record, stdout, events, ledger, parity, child_model='requirements-worker')
        proofs = rows(ledger, 'route_requirement_evidence')
        exact = []
        for row in proofs:
            try:
                proof = json.loads(row.get('evidence', ''))
            except (ValueError, TypeError):
                continue
            if (all(row.get(k) == v for k, v in {
                    'model_id': 'requirements-worker', 'provider': 'custom',
                    'upstream_model_id': 'requirements-worker', 'route': 'fixture',
                    'adapter': 'AGENTIC', 'capability_group': 'ROUTINE_CODING',
                    'task_class': 'coding'}.items()) and isinstance(proof, dict)):
                exact.append(proof)
        result['exact_trusted_fit_proof_projected'] = any(
            p.get('state') == 'VERIFIED' and p.get('context_tokens') == 65536
            and p.get('output_tokens') == 8192 and type(p.get('valid_until')) is int
            and p['valid_until'] > time.time()
            and p.get('source') == 'contained synthetic exact fit proof, not live qualification'
            for p in exact)
        result['no_other_child_substitution'] = not any(
            e.get('model') not in {'planner', 'requirements-worker'} for e in events)
    expected_contract = (constraint_tool_arguments() if constraints else tool_arguments(requirements=True))['contract']
    result['explicit_fit_profile_reached_handler'] = any(isinstance(arg, dict)
        and arg.get('contract') == expected_contract for arg in arguments)
    return result


def control_script(plugin, database):
    """Supplemental installed API controls, not public CLI execution evidence."""
    return f'''import importlib.util, json, sys, types
from pathlib import Path
plugin = Path({str(plugin)!r})
package = types.ModuleType('native_acceptance_plugin')
package.__path__ = [str(plugin)]
sys.modules[package.__name__] = package
from native_acceptance_plugin.native import NativeBinding, NativeUnknown
from native_acceptance_plugin.native_bridge import read_native_history, NativeExecutionBridge
db = Path({str(database)!r})
before = db.read_bytes()
history = read_native_history(db)
read_only = db.read_bytes() == before
class NoLaunch:
    calls = 0
    def launch(self, request):
        self.calls += 1
        raise AssertionError('duplicate attempted a native launch')
service = NoLaunch()
bridge = NativeExecutionBridge(service, db)
blocked = 0
for row in history:
    try:
        bridge.run(NativeBinding(**row['binding']), 'never replay retained attempt')
    except NativeUnknown:
        blocked += 1
missing = db.parent / 'missing-native-history.db'
missing_failed = False
try:
    read_native_history(missing)
except Exception:
    missing_failed = True
print(json.dumps({{'attempt_count': len(history), 'history': history, 'checks': {{
    'fresh_process_history_read_only': read_only,
    'duplicate_attempts_refused': bool(history) and blocked == len(history),
    'zero_replay_launches': service.calls == 0,
    'duplicate_controls_preserve_database': db.read_bytes() == before,
    'missing_history_not_created': missing_failed and not missing.exists(),
    'history_remains_unknown_settlement': bool(history) and all(
        row['settlement_status'] == 'UNKNOWN' for row in history),
}}}}))
'''


def installation_parity(home):
    plugin = home / 'plugins/advanced-router-orc'
    entries = []
    for installed in sorted(plugin.rglob('*')):
        if not installed.is_file() or '__pycache__' in installed.parts:
            continue
        relative = installed.relative_to(plugin)
        source = (ROOT / relative.relative_to('runtime') if relative.parts[0] == 'runtime'
                  else ROOT / 'desktop_router' / relative)
        entries.append({'path': str(installed.relative_to(home)),
                        'equal': source.is_file() and installed.read_bytes() == source.read_bytes(),
                        'sha256': hashlib.sha256(installed.read_bytes()).hexdigest()})
    # Missing native modules must fail parity too, not disappear from enumeration.
    for name in ('native.py', 'native_bridge.py', 'native_entry.py', 'native_inventory.py',
                 'native_runtime.py'):
        if not (plugin / name).is_file():
            entries.append({'path': str(plugin / name), 'equal': False, 'missing': True})
    skill = home / 'skills/advanced-router-orc/SKILL.md'
    entries.append({'path': str(skill.relative_to(home)),
                    'equal': skill.is_file() and skill.read_bytes() ==
                    (ROOT / 'skills/advanced-router-orc/SKILL.md').read_bytes()})
    return entries


def public_prompt(*, multi=False, natural=False):
    prefix = '/advanced-router-orc ' + ('' if natural else '--native ')
    if multi:
        return (prefix + 'Produce two independent reports: explain supplied API behavior '
                'and review its risks. Return both results.')
    return prefix + 'Return ' + EXPECTED + ' only; do not use tools.'


def simple_checks(record, stdout, events, before, after):
    tables = ('native_bridge_attempts', 'quota_reservations', 'pool_calls')
    return {
        'cli_exit_zero': record['exit_code'] == 0,
        'caller_output_parity': stdout.strip() == EXPECTED,
        'main_only_inference': bool(events) and all(e.get('model') in {None, 'planner'} for e in events),
        'one_main_request': sum(e.get('model') == 'planner' for e in events) == 1,
        'no_tool_results': not any(m.get('role') == 'tool' for e in events
                                   for m in e.get('messages', [])),
        'no_new_execution_rows': all(rows(before, t) == rows(after, t) for t in tables),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--handback', action='store_true', help='Exercise unsent original-session Main handback proposal')
    parser.add_argument('--natural', action='store_true', help='Use plain natural-language Skill intake without adapter flags')
    parser.add_argument('--simple', action='store_true', help='Add direct Main/no-child control on the same Skill ingress')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--multi', action='store_true', help='Exercise two independent sequential native Tasks')
    parser.add_argument('--constraint-requirements', action='store_true',
                        help='Exercise context/output requirements nested in profile.constraints')
    parser.add_argument('--requirements', action='store_true',
                        help='Add explicit context/output proof and missing-proof CLI scenarios')
    parser.add_argument('--review', action='store_true', help='Add explicit review-profile CLI scenario')
    parser.add_argument('--controls', action='store_true', help='Add installed history/no-replay API controls')
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('Native Windows CMD and installed hermes.exe required')
    output = (args.output or ROOT / 'data/verification' /
              ('native-cli-' + uuid.uuid4().hex[:12])).resolve()
    if not output.is_relative_to(ROOT / 'data/verification') or output.exists():
        raise SystemExit('Output must be NEW under canonical data/verification')
    exe = shutil.which('hermes.exe')
    if not exe:
        raise SystemExit('Installed public hermes.exe required')
    output.mkdir(parents=True)
    home = output / 'home'
    home.mkdir()
    injection = output / 'injection'
    injection.mkdir()
    offline = load_script('offline_cli_acceptance')
    provisioner = load_script('cli_acceptance')
    ledger_path = home / 'advanced-router-runtime/router.db'
    events, records = [], []
    active_scenario = {'review': False, 'requirements': False, 'multi': args.multi}
    direct_main = {'active': False}
    nested_fit = {'active': False}

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2, default=str), encoding='utf-8')

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            models = ('planner', 'worker', 'review-worker', 'requirements-worker', 'missing-proof-worker')
            self.respond({'data': [{'id': m} for m in models]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model = body.get('model')
            messages = body.get('messages') or []
            tools = [t['function']['name'] for t in body.get('tools', [])]
            event = {'model': model, 'messages': messages, 'tools': tools, 'path': self.path}
            if model in {'worker', 'review-worker', 'multi-review-worker', 'requirements-worker', 'missing-proof-worker'}:
                event['dispatch_snapshot'] = snapshot(ledger_path)
            events.append(event)
            save('http.json', events)
            msg = {'role': 'assistant', 'content': 'NATIVE_FIXTURE_NO_TOOL'}
            if (model in {'worker', 'review-worker', 'multi-review-worker', 'requirements-worker', 'missing-proof-worker'}
                    or model == 'planner' and direct_main['active']):
                msg['content'] = EXPECTED
            elif model == 'planner':
                received = [m['content'] for m in messages if m.get('role') == 'tool']
                if received:
                    # Relay actual child summary only, never synthesize success.
                    msg['content'] = str(received[-1])
                    try:
                        report = json.loads(received[-1])
                        if isinstance(report.get('summary'), str):
                            msg['content'] = report['summary']
                        elif isinstance(report.get('tasks'), list):
                            msg['content'] = '\n'.join(str(r.get('summary', r.get('reason', '')))
                                                       for r in report['tasks'])
                    except (ValueError, TypeError, AttributeError):
                        pass
                elif 'advanced_router_run' in tools:
                    msg = {'role': 'assistant', 'content': '', 'tool_calls': [{
                        'id': 'native-fixture-call', 'type': 'function', 'function': {
                            'name': 'advanced_router_run', 'arguments': json.dumps(
                                constraint_tool_arguments() if nested_fit['active']
                                else tool_arguments(**active_scenario))}}]}
            response = {'id': 'contained-' + uuid.uuid4().hex, 'object': 'chat.completion',
                        'created': int(time.time()), 'model': model,
                        'choices': [{'index': 0, 'message': msg,
                                     'finish_reason': 'tool_calls' if 'tool_calls' in msg else 'stop'}],
                        'usage': {'prompt_tokens': 11, 'completion_tokens': 7, 'total_tokens': 18}}
            if body.get('stream'):
                delta = dict(msg)
                if 'tool_calls' in delta:
                    delta['tool_calls'][0]['index'] = 0
                chunk = dict(response, object='chat.completion.chunk',
                             choices=[{'index': 0, 'delta': delta, 'finish_reason': None}])
                end = dict(response, object='chat.completion.chunk', choices=[{
                    'index': 0, 'delta': {}, 'finish_reason': response['choices'][0]['finish_reason']}])
                data = ('data: ' + json.dumps(chunk) + '\n\ndata: ' + json.dumps(end) +
                        '\n\ndata: [DONE]\n\n').encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.respond(response)

        def respond(self, body):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        gateway_port = probe.getsockname()[1]
    settings = {'port': server.server_port, 'gateway_port': gateway_port,
                'log': str(output / 'containment.jsonl')}
    guard = ROOT / 'scripts/offline_cli_guard.py'
    # Fail closed if sitecustomize cannot install containment; Python otherwise
    # prints its error and continues importing the application unguarded.
    bootstrap = ('import asyncio, os, runpy\ntry:\n    runpy.run_path(' + repr(str(guard)) +
                 ')["install"](' + repr(settings) + ')\nexcept BaseException:\n    os._exit(78)\n')
    (injection / 'sitecustomize.py').write_text(bootstrap, encoding='utf-8')
    env = offline.environment(home, Path(exe).resolve().parent.parent, injection)
    # Explicit synthetic custom credential, independent of any real auth pool.
    env['CUSTOM_API_KEY'] = 'synthetic-not-a-secret'
    env['OPENAI_BASE_URL'] = f'http://127.0.0.1:{server.server_port}/v1'
    gateway = None
    gateway_files = []

    def command_line(argv):
        return ('"' + env.get('COMSPEC', 'C:/Windows/System32/cmd.exe') +
                '" /d /s /c "' + subprocess.list2cmdline(list(map(str, argv))) + '"')

    def run(label, argv, timeout=90):
        actual = command_line(argv)
        started = time.monotonic()
        try:
            proc = subprocess.run(actual, env=env, cwd=home, input='', capture_output=True,
                                  text=True, encoding='utf-8', errors='replace', timeout=timeout,
                                  check=False)
            code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            code = 'TIMEOUT'
            stdout = exc.stdout or b''
            stderr = exc.stderr or b''
            stdout = stdout.decode('utf-8', 'replace') if isinstance(stdout, bytes) else stdout
            stderr = stderr.decode('utf-8', 'replace') if isinstance(stderr, bytes) else stderr
        (output / (label + '.stdout')).write_text(stdout, encoding='utf-8')
        (output / (label + '.stderr')).write_text(stderr, encoding='utf-8')
        record = {'label': label, 'command': actual, 'exit_code': code,
                  'duration_s': round(time.monotonic() - started, 3)}
        records.append(record)
        save('commands.json', records)
        print(json.dumps(record), flush=True)
        return SimpleNamespace(returncode=code, stdout=stdout, stderr=stderr), record

    try:
        # The canonical provisioner supplies the manifest. Route every config
        # command through CMD while preserving its subprocess-compatible result.
        provisioner.HOME = home
        counter = iter(range(100))
        provisioner.subprocess = SimpleNamespace(run=lambda argv, **kwargs:
                                                run('provision-' + str(next(counter)), argv)[0])
        provisioner.provision(exe, env)
        parity = installation_parity(home)
        save('parity.json', parity)
        if not all(p['equal'] for p in parity):
            raise RuntimeError('Provision manifest missing/different native modules; see parity.json')
        for key, value in [('model.default', 'planner'), ('model.base_url', env['OPENAI_BASE_URL']),
                           ('agent.api_max_retries', '1'), ('display.streaming', 'false')]:
            proc, _ = run('config-' + key, [exe, 'config', 'set', key, value])
            if proc.returncode != 0:
                raise RuntimeError('Config failed: ' + key)
        catalog = home / 'skills/model-routing-policy/registry.json'
        catalog.parent.mkdir(parents=True, exist_ok=True)
        supplied_inventory = inventory()
        if args.multi:
            # Two launch exposures remain UNKNOWN; do not fake settlement to
            # reopen a concurrency-one pool between independent Tasks.
            supplied_inventory['models'][0]['capacity']['concurrency'] = 2
            second = inventory(review=True)['models'][0]
            second['provider'] = second['native_binding']['provider'] = 'openai'
            second['model_id'] = second['native_binding']['model'] = 'multi-review-worker'
            second['shared_quota_group'] = 'contained-multi-review-pool'
            supplied_inventory['models'].append(second)
        catalog.write_text(json.dumps(supplied_inventory), encoding='utf-8')
        proc, _ = run('version', [exe, '--version'])
        if proc.returncode != 0 or not Path(settings['log']).exists():
            raise RuntimeError('Public executable or early Python guard not verified')
        gateway_files = [(output / ('gateway.' + suffix)).open('w', encoding='utf-8')
                         for suffix in ('stdout', 'stderr')]
        gateway_command = command_line([exe, 'gateway', 'run', '--sessions-only', '--listen',
                                        f'127.0.0.1:{gateway_port}'])
        gateway = subprocess.Popen(gateway_command, env=env, cwd=home, stdin=subprocess.DEVNULL,
                                   stdout=gateway_files[0], stderr=gateway_files[1])
        records.append({'label': 'gateway-start', 'command': gateway_command, 'pid': gateway.pid})
        save('gateway-readiness.json', wait_gateway(home, gateway))
        proc, record = run('native', [exe, 'chat', '--provider', 'custom', '--base-url',
                                     env['OPENAI_BASE_URL'], '-m', 'planner',
                                     '-s', 'advanced-router-orc', '-t', 'advanced_router',
                                     '-Q', '-q', public_prompt(multi=args.multi, natural=args.natural)])
        ledger = snapshot(ledger_path)
        save('ledger.json', ledger)
        result = checks(record, proc.stdout, events, ledger, parity)
        if args.multi:
            attempts = rows(ledger, 'native_bridge_attempts')
            bindings = [json.loads(r['binding']) for r in attempts]
            children = [e for e in events if e.get('model') in {'worker', 'multi-review-worker'}]
            result = {
                'cli_exit_zero': record['exit_code'] == 0,
                'two_results_delivered': proc.stdout.strip() == f'{EXPECTED}\n{EXPECTED}',
                'two_native_child_sends': len(children) == 2,
                'two_task_identities': [b['task'] for b in bindings] == ['first', 'second'],
                'same_job_preserved': len({b['job'] for b in bindings}) == 1,
                'native_succeeded': len(attempts) == 2 and all(r['state'] == 'SUCCEEDED' for r in attempts),
                'unknown_holds_preserved': len(rows(ledger, 'quota_reservations')) == 2 and all(
                    r['status'] == 'UNKNOWN_OUTCOME' for r in rows(ledger, 'quota_reservations')),
                'installed_source_parity': all(p['equal'] for p in parity),
            }
        active_scenario['multi'] = False
        if args.review:
            # Same real synthetic provider; replace the per-scenario catalog
            # rather than pretending distinct provider aliases avoid pool policy.
            catalog.write_text(json.dumps(inventory(review=True)), encoding='utf-8')
            active_scenario['review'] = True
            start = len(events)
            proc, review_record = run('review', [exe, 'chat', '--provider', 'custom', '--base-url',
                env['OPENAI_BASE_URL'], '-m', 'planner', '-s', 'advanced-router-orc',
                '-t', 'advanced_router', '-Q', '-q',
                '/advanced-router-orc --native Review the fixture using contract.profile '
                'capability REVIEW and task_class review. Return ' + EXPECTED + ' only.'])
            review_ledger = snapshot(ledger_path)
            save('review-ledger.json', review_ledger)
            # Evaluate this scenario's new rows, retaining the full ledger separately.
            subset = dict(review_ledger)
            for table in ('native_bridge_attempts', 'quota_reservations'):
                previous = rows(ledger, table)
                subset[table] = {'rows': [r for r in rows(review_ledger, table) if r not in previous]}
            reviewed = review_checks(review_record, proc.stdout, events[start:], subset, parity)
            save('review-checks.json', reviewed)
            result.update({'review_' + key: value for key, value in reviewed.items()})
        if args.requirements or args.constraint_requirements:
            nested_fit['active'] = args.constraint_requirements
            active_scenario.update(review=False, requirements=True)
            prompt = ('/advanced-router-orc --native Use contract.profile.constraints fit requirements. Return '
                      + EXPECTED + ' only.' if nested_fit['active'] else
                      '/advanced-router-orc --native Use contract.profile required_context_tokens '
                      '65536 and required_output_tokens 8192. Return ' + EXPECTED + ' only.')
            for label, proof in (('requirements', True), ('missing-proof', False)):
                # New identities and a replacement catalog preserve all earlier
                # UNKNOWN holds. Missing proof is not tested by replaying a child.
                before = snapshot(ledger_path)
                catalog.write_text(json.dumps(inventory(requirements=True, proof=proof)),
                                   encoding='utf-8')
                save(label + '-inventory.json', json.loads(catalog.read_text(encoding='utf-8')))
                start = len(events)
                proc, fit_record = run(label, [exe, 'chat', '--provider', 'custom', '--base-url',
                    env['OPENAI_BASE_URL'], '-m', 'planner', '-s', 'advanced-router-orc',
                    '-t', 'advanced_router', '-Q', '-q', prompt])
                fit_ledger = snapshot(ledger_path)
                save(label + '-ledger.json', fit_ledger)
                subset = dict(fit_ledger)
                for table in ('native_bridge_attempts', 'quota_reservations', 'pool_calls'):
                    subset[table] = {'rows': [r for r in rows(fit_ledger, table)
                                               if r not in rows(before, table)]}
                fitted = requirements_checks(fit_record, proc.stdout, events[start:], subset,
                                              parity, missing=not proof, constraints=nested_fit['active'])
                save(label + '-checks.json', fitted)
                result.update({label.replace('-', '_') + '_' + key: value
                               for key, value in fitted.items()})
        nested_fit['active'] = False
        if args.handback:
            active_scenario.update(review=True, requirements=False, multi=False)
            before = snapshot(ledger_path)
            catalog.write_text(json.dumps(inventory()), encoding='utf-8')
            start = len(events)
            hand_proc, hand_record = run('handback', [exe, 'chat', '--provider', 'custom',
                '--base-url', env['OPENAI_BASE_URL'], '-m', 'planner', '-s', 'advanced-router-orc',
                '-t', 'advanced_router', '-Q', '-q',
                '/advanced-router-orc Review the supplied API and return any unfinished work to this session.'])
            after = snapshot(ledger_path)
            hand_events = events[start:]
            proposals = []
            for event in hand_events:
                for message in event.get('messages', []):
                    if message.get('role') == 'tool':
                        try:
                            report = json.loads(message.get('content', ''))
                            if 'main_handback' in report:
                                proposals.append(report['main_handback'])
                        except (ValueError, TypeError):
                            pass
            proposal = proposals[-1] if proposals else {}
            hand_checks = {
                'cli_exit_zero': hand_record['exit_code'] == 0,
                'proposal_delivered': bool(proposal) and hand_proc.stdout.strip() != EXPECTED,
                'ready_unsent_no_specialist': proposal.get('ready') is True
                    and proposal.get('reason_code') == 'NO_QUALIFIED_SPECIALIST',
                'original_session_target': bool(proposal.get('target_session_id')) and
                    json.loads(proposal['invocation_id'])[0] == proposal['target_session_id'],
                'contract_preserved': proposal.get('submitted_contract') == tool_arguments(review=True)['contract'],
                'no_permission_granted': all(proposal.get(k) is False for k in (
                    'dispatch_authorized', 'fresh_admission_granted', 'replay_authorized')),
                'zero_child_sends': all(e.get('model') in {None, 'planner'} for e in hand_events),
                'zero_new_execution_rows': all(rows(before, t) == rows(after, t) for t in (
                    'native_bridge_attempts', 'quota_reservations', 'pool_calls')),
            }
            save('handback-proposal.json', proposal)
            save('handback-checks.json', hand_checks)
            result.update({'handback_' + k: v for k, v in hand_checks.items()})
        if args.simple:
            direct_main['active'] = True
            before = snapshot(ledger_path)
            start = len(events)
            simple_proc, simple_record = run('simple', [exe, 'chat', '--provider', 'custom',
                '--base-url', env['OPENAI_BASE_URL'], '-m', 'planner', '-s', 'advanced-router-orc',
                '-t', 'advanced_router', '-Q', '-q', public_prompt(natural=True)])
            after = snapshot(ledger_path)
            simple = simple_checks(simple_record, simple_proc.stdout, events[start:], before, after)
            save('simple-checks.json', simple)
            result.update({'simple_' + key: value for key, value in simple.items()})
            direct_main['active'] = False
        if args.controls:
            control_path = output / 'history-controls.py'
            control_path.write_text(bootstrap + control_script(
                home / 'plugins/advanced-router-orc', ledger_path), encoding='utf-8')
            count_before = len(events)
            controlled, _ = run('history-controls', [sys.executable, '-IB', control_path])
            control_report = json.loads(controlled.stdout) if controlled.returncode == 0 else {}
            save('history-controls.json', control_report)
            controls = control_report.get('checks', {})
            result['controls_exit_zero'] = controlled.returncode == 0
            result['controls_present'] = bool(controls)
            result['controls_no_transport'] = len(events) == count_before
            result.update({'controls_' + key: value for key, value in controls.items()})
        save('checks.json', result)
        save('commands.json', records)
        save('result.json', {'surface': 'public hermes.exe via Windows CMD',
                             'fixture_only': True, 'live_qualification': 'NOT_TESTED',
                             'acceptance': 'UNVERIFIED', 'checks': result,
                             'passed': all(result.values())})
        print('EVIDENCE=' + str(output), flush=True)
        if not all(result.values()):
            raise RuntimeError('Native CLI fixture assertions failed; inspect checks/HTTP/ledger evidence')
    except Exception as exc:
        save('blocker.json', {'type': type(exc).__name__, 'message': str(exc)})
        save('commands.json', records)
        print('EVIDENCE=' + str(output), flush=True)
        raise
    finally:
        if gateway is not None and gateway.poll() is None:
            killed = subprocess.run(['taskkill.exe', '/PID', str(gateway.pid), '/T', '/F'],
                                    capture_output=True, text=True, check=False)
            (output / 'gateway-stop.txt').write_text(str(killed.returncode) + '\n' +
                                                    killed.stdout + killed.stderr, encoding='utf-8')
            gateway.wait(timeout=20)
        for stream in gateway_files:
            stream.close()
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
