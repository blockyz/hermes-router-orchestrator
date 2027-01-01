"""Controlled public Windows CLI ctx.llm.complete same-route isolation probe.

Uses installed native facade, real loopback HTTP503, empty fallback lists.
No profile credentials, live inference, production changes, or custom retries.
"""
import hashlib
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

from bounded_llm_fixture import MARKER, TOOL
from native_cli_acceptance import load_script, wait_gateway

ROOT = Path(__file__).resolve().parents[1]
ANSWER = 'BOUNDED_MAIN_FALLBACK_OBSERVED'


def main():
    if os.name != 'nt':
        raise SystemExit('Installed public Windows CMD CLI required')
    exe = shutil.which('hermes.exe')
    if not exe:
        raise SystemExit('Installed hermes.exe required')
    output = ROOT / 'data/verification' / ('bounded-experiment-' + uuid.uuid4().hex[:12])
    home, injection = output / 'home', output / 'injection'
    home.mkdir(parents=True)
    injection.mkdir()
    fixture = home / 'plugins/bounded-llm-fixture'
    fixture.mkdir(parents=True)
    shutil.copyfile(ROOT / 'scripts/bounded_llm_fixture.py', fixture / '__init__.py')
    (fixture / 'plugin.yaml').write_text(
        'name: bounded-llm-fixture\nversion: 1.0.0\ndescription: Controlled bounded LLM isolation probe.\n',
        encoding='utf-8')
    events, commands = [], []

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2), encoding='utf-8')

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.respond({'data': [{'id': m} for m in ('planner', 'model-a')]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model, messages = body.get('model'), body.get('messages', [])
            # Only the fixture's exact user message identifies auxiliary traffic;
            # the later planner relay can contain the marker inside a tool result.
            bounded = any(m.get('role') == 'user' and str(m.get('content', '')).startswith(MARKER)
                          for m in messages)
            events.append({'model': model, 'path': self.path, 'time': time.time(),
                           'bounded_probe': bounded, 'messages': messages,
                           'tools': [t['function']['name'] for t in body.get('tools', [])],
                           'response_status': 503 if model == 'model-a' else 200})
            save('http.json', events)
            if model == 'model-a':
                self.respond({'error': {'message': 'controlled received failure',
                                        'type': 'server_error'}}, 503)
                return
            msg = {'role': 'assistant', 'content': ANSWER if bounded else 'NO_FIXTURE_TOOL'}
            if model == 'planner' and not bounded:
                replies = [m.get('content', '') for m in messages if m.get('role') == 'tool']
                if replies:
                    msg['content'] = replies[-1]
                else:
                    msg = {'role': 'assistant', 'content': '', 'tool_calls': [{
                        'id': 'bounded-controlled', 'type': 'function', 'function': {
                            'name': TOOL, 'arguments': '{}'}}]}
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
    # sitecustomize exceptions are otherwise ignored by Python: exit fail-closed.
    bootstrap = ('import asyncio,os,runpy\ntry:\n    runpy.run_path('
                 + repr(str(ROOT / 'scripts/offline_cli_guard.py')) + ')["install"]('
                 + repr(settings) + ')\nexcept BaseException:\n    os._exit(78)\n')
    (injection / 'sitecustomize.py').write_text(bootstrap, encoding='utf-8')
    env = load_script('offline_cli_acceptance').environment(home, Path(exe).resolve().parent.parent, injection)
    endpoint = f'http://127.0.0.1:{server.server_port}/v1'
    env.update(CUSTOM_API_KEY='synthetic-not-a-secret', OPENAI_BASE_URL=endpoint)

    def command(argv):
        return ('"' + env.get('COMSPEC', 'C:/Windows/System32/cmd.exe')
                + '" /d /s /c "' + subprocess.list2cmdline(list(map(str, argv))) + '"')

    def run(label, argv):
        started = time.monotonic()
        result = subprocess.run(command(argv), env=env, cwd=home, input='',
                                capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=180, check=False)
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
        config = {'plugins.enabled': ['bounded-llm-fixture'],
                  'plugins.entries.bounded-llm-fixture.llm': {
                      'allow_provider_override': True, 'allow_model_override': True,
                      'allowed_providers': ['custom'], 'allowed_models': ['model-a']},
                  'fallback_providers': [], 'fallback_models': [],
                  'model.default': 'planner', 'model.provider': 'custom', 'model.base_url': endpoint,
                  'tools.tool_search.enabled': False, 'agent.api_max_retries': 2,
                  'agent.auto_recovery_cycles': 0, 'display.streaming': False}
        save('fixture-settings.json', config)
        for i, (key, value) in enumerate(config.items()):
            run('config-' + str(i), [exe, 'config', 'set', key, json.dumps(value)
                                    if not isinstance(value, str) else value])
        run('version', [exe, '--version'])
        streams = [(output / ('gateway.' + suffix)).open('w', encoding='utf-8')
                   for suffix in ('stdout', 'stderr')]
        argv = [exe, 'gateway', 'run', '--sessions-only', '--listen', f'127.0.0.1:{gateway_port}']
        gateway = subprocess.Popen(command(argv), env=env, cwd=home,
                                   stdin=subprocess.DEVNULL, stdout=streams[0], stderr=streams[1])
        save('gateway-command.json', {'command': command(argv), 'pid': gateway.pid})
        save('gateway-readiness.json', wait_gateway(home, gateway))
        result = run('bounded', [exe, 'chat', '--provider', 'custom', '--base-url', endpoint,
                                 '-m', 'planner', '-t', 'bounded_fixture', '-Q', '-q',
                                 'Call bounded_llm_probe once and relay its actual result.'])
        facade = json.loads((output / 'facade.json').read_text(encoding='utf-8'))
        attempts = [e for e in events if e['bounded_probe']]
        a = [e for e in attempts if e['model'] == 'model-a']
        main = [e for e in attempts if e['model'] == 'planner']
        checks = {'explicit_a_reached_transport': bool(a),
                  'a_received_only_503': bool(a) and all(e['response_status'] == 503 for e in a),
                  'bounded_requests_toolless': bool(attempts) and all(not e['tools'] for e in attempts),
                  'main_fallback_observed': bool(main),
                  'a_before_main_fallback': bool(a and main) and a[-1]['time'] < main[0]['time'],
                  'actual_identity_returned': facade.get('result', {}).get('model') == 'planner',
                  'actual_fallback_result_delivered': ANSWER in result.stdout,
                  'facade_guard_active': facade.get('guard_installed') is True,
                  'no_other_model_sends': all(e['model'] in {None, 'planner', 'model-a'} for e in events)}
        payload = Path('C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent')
        hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [
            ROOT / 'scripts/bounded_llm_fixture.py', ROOT / 'scripts/native_bounded_experiment.py',
            payload / 'agent/plugin_llm.py', payload / 'agent/auxiliary_client.py']}
        save('result.json', {'controlled_transport_only': True, 'live_inference': 'NOT_TESTED',
                             'same_route_isolation': 'DISPROVED' if main else 'NOT_DISPROVED',
                             'checks': checks, 'bounded_model_sequence': [e['model'] for e in attempts],
                             'counts': {'a': len(a), 'main_auxiliary': len(main)}, 'sha256': hashes})
        print('EVIDENCE=' + str(output), flush=True)
        print(json.dumps(checks), flush=True)
        if not all(checks.values()):
            raise RuntimeError('Not all expected isolation-counterexample assertions established')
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
