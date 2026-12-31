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


def inventory():
    """Explicit synthetic suitability/capacity; never claims Provider evidence."""
    return {'models': [{
        'model_id': 'worker', 'provider': 'contained', 'enabled': True,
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


def checks(record, stdout, events, ledger, parity):
    attempts = rows(ledger, 'native_bridge_attempts')
    reservations = rows(ledger, 'quota_reservations')
    children = [e for e in events if e.get('model') == 'worker']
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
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

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2, default=str), encoding='utf-8')

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.respond({'data': [{'id': 'planner'}, {'id': 'worker'}]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model = body.get('model')
            messages = body.get('messages') or []
            tools = [t['function']['name'] for t in body.get('tools', [])]
            event = {'model': model, 'messages': messages, 'tools': tools, 'path': self.path}
            if model == 'worker':
                event['dispatch_snapshot'] = snapshot(ledger_path)
            events.append(event)
            save('http.json', events)
            msg = {'role': 'assistant', 'content': 'NATIVE_FIXTURE_NO_TOOL'}
            if model == 'worker':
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
                    except (ValueError, TypeError, AttributeError):
                        pass
                elif 'advanced_router_run' in tools:
                    msg = {'role': 'assistant', 'content': '', 'tool_calls': [{
                        'id': 'native-fixture-call', 'type': 'function', 'function': {
                            'name': 'advanced_router_run', 'arguments': json.dumps({
                                'task': 'Return ' + EXPECTED + ' only; do not use tools.',
                                'contract': {'native': True}})}}]}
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
        catalog.write_text(json.dumps(inventory()), encoding='utf-8')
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
        time.sleep(25)
        proc, record = run('native', [exe, 'chat', '--provider', 'custom', '--base-url',
                                     env['OPENAI_BASE_URL'], '-m', 'planner',
                                     '-s', 'advanced-router-orc', '-t', 'advanced_router',
                                     '-Q', '-q', '/advanced-router-orc --native Return ' +
                                     EXPECTED + ' only; do not use tools.'])
        ledger = snapshot(ledger_path)
        save('ledger.json', ledger)
        result = checks(record, proc.stdout, events, ledger, parity)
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
