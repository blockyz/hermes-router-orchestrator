"""Contained native Windows Skill -> Scheduler -> native read_file experiment.

Only synthetic HTTP responses; native file tool and permissions are unchanged.
Python socket/subprocess containment is not an OS sandbox. Semantic acceptance
and whole-attempt settlement remain UNVERIFIED/UNKNOWN, even on a green run.
"""
import argparse
import http.server
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('native_cli_acceptance',
    ROOT / 'scripts/native_cli_acceptance.py')
native = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(native)


def tool_inventory(proof=True):
    value = native.inventory()
    if proof:
        value['models'][0]['requirement_evidence'] = {
            'state': 'VERIFIED', 'source': 'contained synthetic named-tool proof, not live qualification',
            'valid_until': int(time.time()) + 3600, 'tools': ['read_file']}
    return value


def arguments(path):
    return {'task': f'Read the approved harmless file {path} using read_file. '
            'Return READ_CONFIRMED: followed by the exact file content, stripped of whitespace.',
            'contract': {'native': True, 'profile': {'capability': 'ROUTINE_CODING',
            'task_class': 'coding', 'tools': ['read_file'], 'required_tools': ['read_file']}}}


def call(name, args, identity):
    return {'role': 'assistant', 'content': '', 'tool_calls': [{
        'id': identity, 'type': 'function',
        'function': {'name': name, 'arguments': json.dumps(args)}}]}


def approved_results(messages, path):
    """Pair actual transcript tool results with the exact approved public call."""
    ids = set()
    results = []
    for message in messages:
        for tool in message.get('tool_calls', []):
            function = tool.get('function', {})
            try:
                args = json.loads(function.get('arguments', ''))
            except (TypeError, ValueError):
                continue
            if function.get('name') == 'read_file' and args == {'path': path}:
                ids.add(tool.get('id'))
        if message.get('role') == 'tool' and message.get('tool_call_id') in ids:
            results.append(str(message.get('content', '')))
    return results


def evaluate(record, stdout, events, ledger, parity, path, token):
    expected = 'READ_CONFIRMED:' + token
    # Existing evaluator supplies lifecycle/hash/UNKNOWN assertions unchanged.
    prior = native.EXPECTED
    native.EXPECTED = expected
    try:
        result = native.checks(record, stdout, events, ledger, parity)
    finally:
        native.EXPECTED = prior
    children = [e for e in events if e.get('model') == 'worker']
    result.pop('one_native_child_send')  # Agentic tool continuation is another send.
    result['two_child_inference_requests'] = len(children) == 2
    result['committed_launch_before_child_send'] = bool(children) and any(
        r.get('state') == 'LAUNCH_INTENT' for r in
        native.rows(children[0].get('dispatch_snapshot', {}), 'native_bridge_attempts'))
    result['native_read_file_advertised'] = bool(children) and 'read_file' in children[0].get('tools', [])
    result['approved_read_call_and_matching_result'] = any(
        token in content for child in children
        for content in approved_results(child.get('messages', []), path))
    result['nonce_absent_before_native_read'] = bool(children) and token not in json.dumps(
        children[0].get('messages', []))
    profiles = []
    for event in events:
        if event.get('model') != 'planner':
            continue
        for message in event.get('messages', []):
            for tool in message.get('tool_calls', []):
                function = tool.get('function', {})
                if function.get('name') == 'advanced_router_run':
                    try:
                        profiles.append(json.loads(function.get('arguments', '')))
                    except (ValueError, TypeError):
                        pass
    result['required_tool_profile_reached_handler'] = arguments(path) in profiles
    exact = []
    for row in native.rows(ledger, 'route_requirement_evidence'):
        if all(row.get(k) == v for k, v in {
            'model_id': 'worker', 'provider': 'custom', 'upstream_model_id': 'worker',
            'route': 'fixture', 'adapter': 'AGENTIC', 'capability_group': 'ROUTINE_CODING',
            'task_class': 'coding'}.items()):
            try:
                exact.append(json.loads(row.get('evidence', '')))
            except (ValueError, TypeError):
                pass
    result['exact_named_tool_qualification_retained'] = any(
        p.get('state') == 'VERIFIED' and p.get('tools') == ['read_file']
        and p.get('valid_until', 0) > time.time() for p in exact)
    result['no_other_route_sent'] = all(e.get('model') in {None, 'planner', 'worker'} for e in events)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    exe = shutil.which('hermes.exe')
    if os.name != 'nt' or not exe:
        raise SystemExit('Installed public Windows hermes.exe and CMD required')
    output = (args.output or ROOT / 'data/verification' /
              ('native-tool-' + uuid.uuid4().hex[:12])).resolve()
    if output.exists() or not output.is_relative_to(ROOT / 'data/verification'):
        raise SystemExit('Output must be NEW under canonical data/verification')
    output.mkdir(parents=True)
    home, injection = output / 'home', output / 'injection'
    home.mkdir()
    injection.mkdir()
    approved = home / 'approved-harmless.txt'
    token = uuid.uuid4().hex
    approved.write_text(token + '\n', encoding='utf-8')
    approved_path = str(approved)
    ledger_path = home / 'advanced-router-runtime/router.db'
    events, records = [], []

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2, default=str), encoding='utf-8')

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, value, streaming=False):
            if streaming:
                msg = value['choices'][0]['message']
                delta = json.loads(json.dumps(msg))
                if 'tool_calls' in delta:
                    delta['tool_calls'][0]['index'] = 0
                chunk = dict(value, object='chat.completion.chunk', choices=[{
                    'index': 0, 'delta': delta, 'finish_reason': None}])
                end = dict(value, object='chat.completion.chunk', choices=[{
                    'index': 0, 'delta': {}, 'finish_reason': value['choices'][0]['finish_reason']}])
                data = ('data: ' + json.dumps(chunk) + '\n\ndata: ' + json.dumps(end)
                        + '\n\ndata: [DONE]\n\n').encode()
            else:
                data = json.dumps(value).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream' if streaming else 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.respond({'data': [{'id': m} for m in ('planner', 'worker')]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model, messages = body.get('model'), body.get('messages', [])
            event = {'model': model, 'messages': messages, 'path': self.path,
                     'tools': [t['function']['name'] for t in body.get('tools', [])],
                     'tool_schemas': body.get('tools', [])}
            if model == 'worker':
                event['dispatch_snapshot'] = native.snapshot(ledger_path)
            events.append(event)
            save('http.json', events)
            msg = {'role': 'assistant', 'content': 'NATIVE_TOOL_NOT_OBSERVED'}
            if model == 'planner':
                received = [m.get('content', '') for m in messages if m.get('role') == 'tool']
                if received:
                    try:
                        msg['content'] = json.loads(received[-1]).get('summary', str(received[-1]))
                    except (ValueError, TypeError):
                        msg['content'] = str(received[-1])
                elif 'advanced_router_run' in event['tools']:
                    msg = call('advanced_router_run', arguments(approved_path), 'managed-read')
            elif model == 'worker':
                observed = approved_results(messages, approved_path)
                if observed:
                    # Derive summary ONLY from the actual native read result.
                    try:
                        content = json.loads(observed[-1])['content']
                    except (ValueError, TypeError, KeyError):
                        content = observed[-1]
                    lines = [line.partition('|')[2] for line in content.splitlines() if '|' in line]
                    msg['content'] = 'READ_CONFIRMED:' + '\n'.join(lines).strip()
                elif 'read_file' in event['tools']:
                    msg = call('read_file', {'path': approved_path}, 'approved-read')
            self.respond({'id': 'contained-' + uuid.uuid4().hex, 'object': 'chat.completion',
                'created': int(time.time()), 'model': model,
                'choices': [{'index': 0, 'message': msg,
                 'finish_reason': 'tool_calls' if 'tool_calls' in msg else 'stop'}],
                'usage': {'prompt_tokens': 11, 'completion_tokens': 7, 'total_tokens': 18}},
                body.get('stream', False))

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        gateway_port = probe.getsockname()[1]
    settings = {'port': server.server_port, 'gateway_port': gateway_port,
                'log': str(output / 'containment.jsonl')}
    # Windows native read_file uses the existing bash backend (not in-process
    # file I/O). Extend only the disposable test guard for bundled no-op probes
    # and the native compound read for this approved path. This is harness
    # containment, NOT a native permission grant or arbitrary-shell sandbox.
    bash_candidates = sorted((Path(exe).resolve().parent.parent / 'tools').glob('git-*/usr/bin/bash.exe'))
    if len(bash_candidates) != 1:
        raise RuntimeError('Unambiguous bundled bash required for contained no-op preflight')
    shell_probes = [[str(bash_candidates[0]), '-c', value] for value in ('exit 0', 'true')]
    bootstrap = ('import asyncio,os,runpy,subprocess\n_original_popen=subprocess.Popen\ntry:\n'
        '    runpy.run_path(' + repr(str(ROOT / 'scripts/offline_cli_guard.py')) +
        ')["install"](' + repr(settings) + ')\nexcept BaseException:\n    os._exit(78)\n'
        '_guarded_popen=subprocess.Popen\n'
        'def _native_file_preflight(args,*a,**kw):\n'

        '    read_path=' + repr('/' + approved.drive[0].lower() + approved.as_posix()[2:]) + '\n'
        '    approved_read=isinstance(args,(list,tuple)) and read_path in str(args[-1]) and "__HERMES_RF_" in str(args[-1])\n'
        '    native_shell=isinstance(args,(list,tuple)) and bool(args) and args[0]==' + repr(str(bash_candidates[0])) + '\n'
        '    if native_shell and (list(args) in ' + repr(shell_probes) + ' or approved_read):\n'
        '        with open(' + repr(settings['log']) + ',"a",encoding="utf-8") as f:\n'
        '            f.write(__import__("json").dumps({"kind":"allowed_native_read_shell",'
        '"pid":os.getpid(),"command":args})+"\\n")\n'
        '        return _original_popen(args,*a,**kw)\n'
        '    if native_shell:\n'
        '        with open(' + repr(settings['log']) + ',"a",encoding="utf-8") as f:\n'
        '            f.write(__import__("json").dumps({"kind":"denied_native_shell", "command":args})+"\\n")\n'
        '    return _guarded_popen(args,*a,**kw)\n'
        'subprocess.Popen=_native_file_preflight\n')
    (injection / 'sitecustomize.py').write_text(bootstrap, encoding='utf-8')
    env = native.load_script('offline_cli_acceptance').environment(
        home, Path(exe).resolve().parent.parent, injection)
    env.update(CUSTOM_API_KEY='synthetic-not-a-secret',
               OPENAI_BASE_URL=f'http://127.0.0.1:{server.server_port}/v1')

    def command(argv):
        return ('"' + env.get('COMSPEC', 'C:/Windows/System32/cmd.exe') +
                '" /d /s /c "' + subprocess.list2cmdline(list(map(str, argv))) + '"')

    def run(label, argv):
        actual = command(argv)
        started = time.monotonic()
        proc = subprocess.run(actual, env=env, cwd=home, input='', capture_output=True,
            text=True, encoding='utf-8', errors='replace', timeout=120, check=False)
        for suffix in ('stdout', 'stderr'):
            (output / (label + '.' + suffix)).write_text(getattr(proc, suffix), encoding='utf-8')
        record = {'label': label, 'command': actual, 'exit_code': proc.returncode,
                  'duration_s': round(time.monotonic() - started, 3)}
        records.append(record)
        save('commands.json', records)
        return proc

    gateway, streams = None, []
    try:
        provisioner = native.load_script('cli_acceptance')
        provisioner.HOME = home
        counter = iter(range(100))
        provisioner.subprocess = SimpleNamespace(run=lambda argv, **kwargs:
            run('provision-' + str(next(counter)), argv))
        provisioner.provision(exe, env)
        parity = native.installation_parity(home)
        save('parity.json', parity)
        if not parity or not all(p['equal'] for p in parity):
            raise RuntimeError('Installed source parity failed')
        for key, value in [('model.default', 'planner'), ('model.base_url', env['OPENAI_BASE_URL']),
                           ('display.streaming', 'false')]:
            if run('config-' + key, [exe, 'config', 'set', key, value]).returncode:
                raise RuntimeError('Configuration failed: ' + key)
        supplied = tool_inventory()
        catalog = home / 'skills/model-routing-policy/registry.json'
        catalog.parent.mkdir(parents=True, exist_ok=True)
        catalog.write_text(json.dumps(supplied), encoding='utf-8')
        save('inventory.json', supplied)
        if run('version', [exe, '--version']).returncode or not Path(settings['log']).exists():
            raise RuntimeError('Early containment guard not established; no chat sent')
        streams = [(output / ('gateway.' + suffix)).open('w', encoding='utf-8')
                   for suffix in ('stdout', 'stderr')]
        gateway_command = command([exe, 'gateway', 'run', '--sessions-only', '--listen',
                                   f'127.0.0.1:{gateway_port}'])
        gateway = subprocess.Popen(gateway_command, env=env, cwd=home, stdin=subprocess.DEVNULL,
                                   stdout=streams[0], stderr=streams[1])
        save('gateway.json', {'command': gateway_command, 'pid': gateway.pid,
                             'readiness': native.wait_gateway(home, gateway)})
        proc = run('native-tool', [exe, 'chat', '--provider', 'custom', '--base-url',
            env['OPENAI_BASE_URL'], '-m', 'planner', '-s', 'advanced-router-orc',
            '-t', 'advanced_router,file', '-Q', '-q',
            '/advanced-router-orc Read the approved harmless file ' + approved_path +
            ' using native read_file and report its content.'])
        ledger = native.snapshot(ledger_path)
        save('ledger.json', ledger)
        checks = evaluate(records[-1], proc.stdout, events, ledger, parity, approved_path, token)
        checks['approved_file_unchanged'] = approved.read_text(encoding='utf-8') == token + '\n'
        checks['post_execution_source_parity'] = all(p['equal'] for p in native.installation_parity(home))
        containment = [json.loads(line) for line in Path(settings['log']).read_text(
            encoding='utf-8').splitlines()]
        shell_reads = [e for e in containment if e.get('kind') == 'allowed_native_read_shell'
                       and '__HERMES_RF_' in str(e.get('command'))]
        checks['one_actual_native_shell_read'] = len(shell_reads) == 1
        checks['containment_installed_before_chat'] = any(
            e.get('kind') == 'guard_installed' for e in containment)
        save('checks.json', checks)
        save('result.json', {'surface': 'public hermes.exe via Windows CMD', 'fixture_only': True,
            'acceptance': 'UNVERIFIED', 'settlement': 'UNKNOWN', 'live_qualification': 'NOT_TESTED',
            'checks': checks, 'passed': all(checks.values())})
        print(json.dumps({'evidence': str(output), 'checks': checks}), flush=True)
        if not all(checks.values()):
            raise RuntimeError('Controlled native tool evidence incomplete; inspect retained artifacts')
    except Exception as exc:
        save('blocker.json', {'type': type(exc).__name__, 'message': str(exc)})
        print('EVIDENCE=' + str(output), flush=True)
        raise
    finally:
        if gateway is not None and gateway.poll() is None:
            stopped = subprocess.run(['taskkill.exe', '/PID', str(gateway.pid), '/T', '/F'],
                                     capture_output=True, text=True, check=False)
            save('gateway-stop.json', {'exit_code': stopped.returncode,
                                      'stdout': stopped.stdout, 'stderr': stopped.stderr})
            gateway.wait(timeout=20)
        for stream in streams:
            stream.close()
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
