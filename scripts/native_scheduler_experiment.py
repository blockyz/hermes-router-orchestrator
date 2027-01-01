"""Contained Windows CMD SDK Scheduler delegation experiment; no live inference.

Real existing Scheduler preselects a static native fallback chain from trusted
synthetic inventory. No production admission or fresh fallback selection claim.
"""
import copy
import http.server
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

from native_cli_acceptance import inventory, load_script, snapshot, wait_gateway

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = 'NATIVE_B_DELIVERED'


def main():
    if os.name != 'nt':
        raise SystemExit('Windows public CLI required')
    exe = shutil.which('hermes.exe')
    if not exe:
        raise SystemExit('Installed hermes.exe required')
    output = ROOT / 'data/verification' / ('scheduler-delegation-experiment-' + uuid.uuid4().hex[:12])
    home, injection = output / 'home', output / 'injection'
    home.mkdir(parents=True)
    injection.mkdir()
    fixture = home / 'plugins/scheduler-delegation-fixture'
    fixture.mkdir(parents=True)
    shutil.copyfile(ROOT / 'scripts/scheduler_delegation_fixture.py', fixture / '__init__.py')
    (fixture / 'plugin.yaml').write_text(
        'name: scheduler-delegation-fixture\nversion: 1.0.0\n'
        'description: Test-only real Scheduler provider.\n'
        'provides_delegation: [scheduler_fixture]\n', encoding='utf-8')
    catalog = {'models': []}
    for model in ('incompatible', 'model-a', 'model-b'):
        row = copy.deepcopy(inventory()['models'][0])
        row.update(model_id=model, shared_quota_group='synthetic-shared')
        row['native_binding'].update(model=model, route='contained-' + model)
        if model == 'incompatible':
            row.update(verified_capability='REVIEW')
        catalog['models'].append(row)
    (output / 'catalog.json').write_text(json.dumps(catalog, indent=2), encoding='utf-8')
    events, commands = [], []

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2), encoding='utf-8')

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.respond({'data': [{'id': m} for m in ('planner', 'model-a', 'model-b')]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model, messages = body.get('model'), body.get('messages', [])
            events.append({'model': model, 'path': self.path, 'time': time.time(),
                           'messages': messages, 'tools': [t['function']['name']
                                                          for t in body.get('tools', [])]})
            save('http.json', events)
            if model == 'model-a':
                self.respond({'error': {'message': 'controlled received failure',
                                        'type': 'server_error'}}, status=503)
                return
            msg = {'role': 'assistant', 'content': EXPECTED if model == 'model-b' else 'NO_DELEGATION'}
            if model == 'planner':
                replies = [m.get('content', '') for m in messages if m.get('role') == 'tool']
                if replies:
                    # Main relays only the actual delegation tool result.
                    msg['content'] = replies[-1]
                else:
                    msg = {'role': 'assistant', 'content': '', 'tool_calls': [{
                        'id': 'delegate-controlled', 'type': 'function', 'function': {
                            'name': 'delegate_task', 'arguments': json.dumps({'tasks': [{
                                'goal': 'Return ' + EXPECTED + ' only. Do not use tools.',
                                'context': 'controlled Scheduler qualification task'}]})}}]}
            finish = 'tool_calls' if 'tool_calls' in msg else 'stop'
            response = {'id': uuid.uuid4().hex, 'object': 'chat.completion',
                        'created': int(time.time()), 'model': model,
                        'choices': [{'index': 0, 'message': msg, 'finish_reason': finish}],
                        'usage': {'prompt_tokens': 11, 'completion_tokens': 7, 'total_tokens': 18}}
            if body.get('stream'):
                delta = dict(msg)
                if 'tool_calls' in delta:
                    delta['tool_calls'][0]['index'] = 0
                chunk = dict(response, object='chat.completion.chunk', choices=[{
                    'index': 0, 'delta': delta, 'finish_reason': None}])
                end = dict(response, object='chat.completion.chunk', choices=[{
                    'index': 0, 'delta': {}, 'finish_reason': finish}])
                data = ('data: ' + json.dumps(chunk) + '\n\ndata: ' + json.dumps(end)
                        + '\n\ndata: [DONE]\n\n').encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.respond(response)

        def respond(self, body, status=200):
            data = json.dumps(body).encode()
            self.send_response(status)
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
    bootstrap = ('import asyncio,os,runpy\ntry:\n    runpy.run_path('
                 + repr(str(ROOT / 'scripts/offline_cli_guard.py')) + ')["install"]('
                 + repr(settings) + ')\nexcept BaseException:\n    os._exit(78)\n')
    (injection / 'sitecustomize.py').write_text(bootstrap, encoding='utf-8')
    env = load_script('offline_cli_acceptance').environment(home, Path(exe).resolve().parent.parent, injection)
    endpoint = f'http://127.0.0.1:{server.server_port}/v1'
    env.update(CUSTOM_API_KEY='synthetic-not-a-secret', OPENAI_BASE_URL=endpoint,
               SCHEDULER_FIXTURE_ROOT=str(ROOT))

    def command(argv):
        return ('"' + env.get('COMSPEC', 'C:/Windows/System32/cmd.exe')
                + '" /d /s /c "' + subprocess.list2cmdline(list(map(str, argv))) + '"')

    def run(label, argv, timeout=180):
        started = time.monotonic()
        result = subprocess.run(command(argv), env=env, cwd=home, input='',
                                capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=timeout, check=False)
        (output / (label + '.stdout')).write_text(result.stdout, encoding='utf-8')
        (output / (label + '.stderr')).write_text(result.stderr, encoding='utf-8')
        commands.append({'label': label, 'command': command(argv), 'exit_code': result.returncode,
                         'duration_s': round(time.monotonic() - started, 3)})
        save('commands.json', commands)
        print(json.dumps(commands[-1]), flush=True)
        if result.returncode:
            raise RuntimeError('CLI failed: ' + label)
        return result

    gateway = None
    streams = []
    try:
        config = {'plugins.enabled': ['scheduler-delegation-fixture'],
                  'delegation.backend': 'scheduler_fixture',
                  'delegation.backends.scheduler_fixture.base_url': endpoint,
                  'fallback_providers': [],
                  'model.default': 'planner', 'model.provider': 'custom', 'model.base_url': endpoint,
                  'tools.tool_search.enabled': False, 'agent.api_max_retries': 2,
                  'agent.auto_recovery_cycles': 0, 'display.streaming': False}
        for i, (key, value) in enumerate(config.items()):
            run('config-' + str(i), [exe, 'config', 'set', key, json.dumps(value)
                                    if not isinstance(value, str) else value])
        run('version', [exe, '--version'])
        streams = [(output / ('gateway.' + suffix)).open('w', encoding='utf-8')
                   for suffix in ('stdout', 'stderr')]
        gateway = subprocess.Popen(command([exe, 'gateway', 'run', '--sessions-only', '--listen',
                                            f'127.0.0.1:{gateway_port}']), env=env, cwd=home,
                                   stdin=subprocess.DEVNULL, stdout=streams[0], stderr=streams[1])
        save('gateway-readiness.json', wait_gateway(home, gateway))
        result = run('delegation', [exe, 'chat', '--provider', 'custom', '--base-url', endpoint,
                                    '-m', 'planner', '-t', 'delegation', '-Q', '-q',
                                    'Delegate one bounded text task through scheduler_fixture and relay its actual result.'])
        a = [e for e in events if e['model'] == 'model-a']
        b = [e for e in events if e['model'] == 'model-b']
        tool_results = [m.get('content', '') for e in events if e['model'] == 'planner'
                        for m in e['messages'] if m.get('role') == 'tool']
        checks = {'native_a_retried': len(a) >= 2, 'b_received': bool(b),
                  'a_before_b': bool(a and b) and max(e['time'] for e in a) < min(e['time'] for e in b),
                  'result_delivered_to_main': any(EXPECTED in str(r) for r in tool_results),
                  'result_delivered_to_cli': EXPECTED in result.stdout}
        records_path = output / 'scheduler-decisions.jsonl'
        records = [json.loads(line) for line in records_path.read_text(encoding='utf-8').splitlines()]
        ledger = snapshot(output / 'scheduler.db')
        save('scheduler-snapshot.json', ledger)
        rejected = [r for rec in records for d in rec['decisions'] for r in d['rejected']]
        checks.update({
            'one_route_task_call_static_chain': len(records) == 1,
            'scheduler_selected_a_then_b': len(records) == 1 and records[0]['native_chain'] == ['model-a', 'model-b'],
            'incompatible_rejected': any(r['model_id'] == 'incompatible' and r['reasons'] for r in rejected),
            'incompatible_zero_sends': not any(e['model'] == 'incompatible' for e in events),
            'decision_sqlite_persisted': len(ledger.get('fixture_scheduler_decisions', {}).get('rows', [])) == 1,
            'no_production_admission_claim': all(rec['fresh_fallback_admission'] is False for rec in records),
        })
        save('result.json', {'controlled_transport_only': True, 'live_inference': 'NOT_TESTED',
                             'scheduler_qualification': 'SYNTHETIC_REAL_SCHEDULER', 'checks': checks,
                             'counts': {'a': len(a), 'b': len(b), 'route_task': len(records)},
                             'limits': ['Static native fallback chain, not fresh Scheduler admission',
                                        'Synthetic capacity/evidence, not live route qualification',
                                        'HTTP request attribution only; not production Task/Attempt accounting',
                                        'Python socket/subprocess guard, not OS firewall'],
                             'usage': 'SYNTHETIC_NOT_PROVIDER_BILLING'})
        print('EVIDENCE=' + str(output), flush=True)
        print(json.dumps(checks), flush=True)
        if not all(checks.values()):
            raise RuntimeError('Experiment did not establish complete native retry/failover delivery')
    finally:
        if gateway is not None and gateway.poll() is None:
            subprocess.run(['taskkill.exe', '/PID', str(gateway.pid), '/T', '/F'],
                           capture_output=True, check=False)
            gateway.wait(timeout=20)
        for stream in streams:
            stream.close()
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()