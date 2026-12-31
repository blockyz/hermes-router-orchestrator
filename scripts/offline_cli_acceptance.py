"""Public hermes.exe via Windows CMD; synthetic HTTP only, fresh retained home.

Never reads a profile or calls a real provider. Python-level containment is
installed before Hermes imports and propagated to isolated workers. Arbitrary
native tools are blocked, not exercised. This is not an OS firewall claim.
"""
import argparse
import hashlib
import http.server
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

_scenarios_spec = importlib.util.spec_from_file_location(
    'offline_cli_scenarios', Path(__file__).with_name('offline_cli_scenarios.py'))
scenarios = importlib.util.module_from_spec(_scenarios_spec)
_scenarios_spec.loader.exec_module(scenarios)

ROOT = Path(__file__).resolve().parents[1]
KEY = 'HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY'


def route(name, provider, rpm=10):
    return {'provider': provider, 'model_id': name, 'usage_mode': 'active',
                'verification_status': 'verified', 'capacity': {'observed_at': int(time.time()),
                'remaining': 100, 'rpm': rpm, 'concurrency': 2, 'source': 'synthetic CLI fixture'},
                'shared_quota_group': provider, 'managed_worker': True, 'enabled': True,
                'verified_method': 'ONE_SHOT', 'verified_capability': 'ONE_SHOT_TEXT',
                'evidence_source': 'synthetic CLI fixture', 'tool_calling': False}


def environment(home, payload, injection):
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {'SYSTEMROOT', 'WINDIR', 'PATH', 'COMSPEC', 'PATHEXT'}}
    for key in ('HERMES_HOME', 'HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA',
                'TEMP', 'TMP', 'TMPDIR'):
        env[key] = str(home)
    env.update(PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1',
               OPENAI_API_KEY='synthetic-not-a-secret',
               HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY='synthetic-not-a-secret',
               PYTHONPATH=os.pathsep.join(map(str, [injection, payload/'hermes-agent',
                                                   payload/'venv/Lib/site-packages'])))
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--extended', action='store_true')
    parser.add_argument('--cold-host-probe', action='store_true', help='Historical Host experiment, outside Skill acceptance')
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('Windows CMD and installed hermes.exe required')
    output = args.output or ROOT/'data/verification'/('offline-cli-'+uuid.uuid4().hex[:12])
    output = output.resolve()
    if not output.is_relative_to(ROOT/'data/verification') or output.exists():
        raise SystemExit('Output must be NEW under canonical data/verification')
    output.mkdir(parents=True)
    exe = shutil.which('hermes.exe')
    if not exe:
        raise SystemExit('Installed public hermes.exe required')
    payload = Path(exe).resolve().parent.parent
    events, records, current = [], [], {}
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            self.respond(200, {'data': [{'id': n} for n in ['sol xi', 'z', 'a']]})
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            tools = [t['function']['name'] for t in body.get('tools', [])]
            planner = 'advanced_router_run' in tools
            event = {'case': current.get('case'), 'model': body.get('model'), 'planner': planner,
                         'tools': tools, 'messages': body.get('messages'), 'path': self.path,
                         'received_at': time.monotonic()}
            if not planner and body.get('model'):
                ledger = output/'home/advanced-router-runtime/router.db'
                event['dispatch_snapshot'] = scenarios.snapshot(ledger).get('quota_reservations', [])
            events.append(event)
            (output/'http.json').write_text(json.dumps(events, indent=2), encoding='utf-8')
            case = current.get('case','startup')
            msg = {'role': 'assistant', 'content': '17'}
            messages = body.get('messages') or []
            prompt = json.dumps(messages)
            if case.startswith('skill-'):
                # Follow only a diagnostic actually supplied by the installed Skill.
                msg['content'] = next((line.strip() for m in messages for line in str(m.get('content')).splitlines()
                                       if line.startswith('Required Hermes plugin ') and not planner), 'NO_SKILL')
            elif case == 'mi-chat':
                observed = [str(m['content']) for m in messages if m.get('role') == 'tool']
                if observed:
                    msg['content'] = ' '.join(observed)
                elif 'execute_code' in tools and 'evidence_review' in prompt:
                    msg = {'role': 'assistant', 'content': '', 'tool_calls': [{'id': 'inspect', 'type': 'function',
                           'function': {'name': 'execute_code', 'arguments': json.dumps({'code': current['code']})}}]}
                else:
                    msg['content'] = 'NO_MI_SKILL'
            elif planner and case != 'ordinary' and not any(m.get('role') == 'tool' for m in body.get('messages', [])):
                contract = {'tasks': [{'id': 'solve', 'objective': 'compute 8+9', 'expected': '17'}]}
                if case in scenarios.CASES:
                    contract = current['contract']
                if case == 'auto-direct':
                    contract = {'direct': '17'}
                if case == 'dependency-join':
                    contract = {'tasks': [{'id':'alpha','objective':'Return ALPHA','expected':'ALPHA'},
                                          {'id':'beta','objective':'Return BETA','expected':'BETA','dependencies':['alpha']}],
                                'joined':'ALPHA\nBETA'}
                if case == 'parallel':
                    contract = {'tasks': [{'id':'alpha','objective':'Return ALPHA','expected':'ALPHA'},
                                          {'id':'beta','objective':'Return BETA','expected':'BETA'}],
                                'joined':'ALPHA\nBETA', 'parallel':True}
                if case == 'fallback':
                    contract['recover'] = True
                if case == 'denied':
                    contract['providers'] = ['nonexistent-synthetic-provider']
                msg = {'role': 'assistant', 'content': '', 'tool_calls': [{'id': 'synthetic-call','type': 'function',
                    'function': {'name': 'advanced_router_run','arguments': json.dumps({'task': 'Synthetic arithmetic acceptance','contract': contract})}}]}
            elif not planner and case in ('dependency-join','parallel'):
                text = json.dumps(body.get('messages'))
                msg['content'] = 'BETA' if 'Return BETA' in text else 'ALPHA'
            if not planner and case in scenarios.CASES:
                msg = scenarios.answer(case, body)
            if not planner and case == 'unknown':
                self.connection.shutdown(2); self.connection.close()
                return
            if not planner and case in ('fallback', 'specialist-fallback') and body.get('model') == 'z':
                self.respond(503, {'error': {'message':'synthetic service failure'}})
                return
            response = {'id': 'synthetic-'+uuid.uuid4().hex, 'object': 'chat.completion',
                         'created': int(time.time()), 'model': body.get('model'), 'choices': [{'index': 0,'message': msg,
                         'finish_reason': 'tool_calls' if 'tool_calls' in msg else 'stop'}],
                         'usage': {'prompt_tokens': 11,'completion_tokens': 7,'total_tokens': 18}}
            if body.get('stream'):
                chunk = dict(response, object='chat.completion.chunk', choices=[{'index': 0,'delta': msg,'finish_reason': None}])
                if 'tool_calls' in msg:
                    chunk['choices'][0]['delta']['tool_calls'][0]['index']=0
                end = dict(response, object='chat.completion.chunk', choices=[{'index': 0,'delta': {},'finish_reason': response['choices'][0]['finish_reason']}])
                data=('data: '+json.dumps(chunk)+'\n\ndata: '+json.dumps(end)+'\n\ndata: [DONE]\n\n').encode()
                self.send_response(200); self.send_header('Content-Type','text/event-stream')
                self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
            else:
                self.respond(200, response)
        def respond(self, status, body):
            data=json.dumps(body).encode()
            self.send_response(status); self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    server = http.server.ThreadingHTTPServer(('127.0.0.1',0), Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    port=server.server_port
    home=output/'home'; home.mkdir()
    injection=output/'injection'; injection.mkdir()
    import socket
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0)); gateway_port=probe.getsockname()[1]
    settings={'port': port,'gateway_port': gateway_port,'log': str(output/'containment.jsonl')}
    guard=ROOT/'scripts/offline_cli_guard.py'
    (injection/'sitecustomize.py').write_text(
        'import asyncio, runpy\nrunpy.run_path('+repr(str(guard))+')["install"]('+repr(settings)+')\n',encoding='utf-8')
    env=environment(home,payload,injection)
    def run(label, argv, timeout=90, cmd=True, stdin=''):
        command=subprocess.list2cmdline([str(x) for x in argv])
        actual=('"'+env.get('COMSPEC','C:/Windows/System32/cmd.exe')+'" /d /s /c "'+command+'"') if cmd else list(map(str,argv))
        started=time.monotonic()
        try:
            p=subprocess.run(actual,check=False,env=env,cwd=home,input=stdin,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
            code=p.returncode; stdout=p.stdout; stderr=p.stderr
        except subprocess.TimeoutExpired as exc:
            code='TIMEOUT'; stdout=str(exc.stdout); stderr=str(exc.stderr)
        (output/(label+'.stdout')).write_text(stdout,encoding='utf-8')
        (output/(label+'.stderr')).write_text(stderr,encoding='utf-8')
        record={'label': label,'command': actual,'exit_code': code,'duration_s': round(time.monotonic()-started,3)}
        records.append(record); (output/'commands.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
        print(json.dumps(record),flush=True)
        return record,stdout,stderr
    try:
        run('install',[sys.executable,'-B',ROOT/'desktop_router/install.py'],cmd=False)
        parity=[]
        for file in (home/'plugins/advanced-router-orc').rglob('*'):
            if file.is_file():
                relative=file.relative_to(home/'plugins/advanced-router-orc')
                source=ROOT/relative.relative_to('runtime') if relative.parts[0]=='runtime' else ROOT/'desktop_router'/relative
                parity.append({'path': str(relative),'equal': file.read_bytes()==source.read_bytes(),'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
        for relative in ('advanced-router-orc/SKILL.md','model-intelligence/SKILL.md','model-intelligence/worker.py'):
            file=home/'skills'/relative; source=ROOT/'skills'/relative
            parity.append({'path': 'skills/'+relative,'equal': file.read_bytes()==source.read_bytes(),'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
        (output/'parity.json').write_text(json.dumps(parity,indent=2),encoding='utf-8')
        assert all(p['equal'] for p in parity)
        for key,value in [('model.default','sol xi'),('model.provider','custom'),
                         ('model.base_url',f'http://127.0.0.1:{port}/v1'),
                         ('plugins.enabled','["advanced-router-orc"]'),('tools.tool_search.enabled','false'),
                         ('fallback_models','[]'),('agent.api_max_retries','2' if args.extended else '0'),('agent.auto_recovery_cycles','0'),
                         ('display.streaming','false')]:
            r,_,_=run('config-'+key,[exe,'config','set',key,value]); assert r['exit_code']==0
        if args.extended:
            # Only the disposable home, fixed local fixture and contained kernel.
            r, _, _ = run('fixture-approval', [exe, 'config', 'set', 'approvals.single_query_mode', 'approve'])
            assert r['exit_code'] == 0
        registry=home/'skills/model-routing-policy/registry.json'; registry.parent.mkdir(exist_ok=True)
        registry.write_text(json.dumps({'models':[route('z','koskon'),route('a','alibaba'),route('sol xi','sealion')]}),encoding='utf-8')
        gateway_command='"'+env.get('COMSPEC','C:/Windows/System32/cmd.exe')+'" /d /s /c "'+subprocess.list2cmdline([exe,'gateway','run','--sessions-only','--listen',f'127.0.0.1:{gateway_port}'])+'"'
        gateway_out=(output/'gateway.stdout').open('w',encoding='utf-8'); gateway_err=(output/'gateway.stderr').open('w',encoding='utf-8')
        gateway=subprocess.Popen(gateway_command,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=gateway_out,stderr=gateway_err)
        records.append({'label': 'gateway-start','command': gateway_command,'pid': gateway.pid})
        time.sleep(25)
        cases = scenarios.CASES if args.extended else ('ordinary','auto-direct','managed','dependency-join','parallel','fallback','denied')
        for case in cases:
            current['case']=case
            if args.extended:
                current['contract'] = scenarios.contract(case, home)
                registry.write_text(json.dumps({'models': scenarios.rows(case, route)}), encoding='utf-8')
            prefix='' if case=='ordinary' else '/advanced-router-orc --allow-main '+('--auto ' if case=='auto-direct' else '')
            argv=[exe,'chat','--provider','custom','--base-url',f'http://127.0.0.1:{port}/v1','-m','sol xi',
                  '-t','advanced_router','--ignore-rules','--max-turns','4','--run-budget','200','-Q','-q',prefix+'Return 17 only']
            if case != 'ordinary':
                argv[argv.index('--ignore-rules'):argv.index('--ignore-rules')+1] = ['-s', 'advanced-router-orc']
            before=len(events)
            r,stdout,stderr=run(case,argv)
            r['http_sends']=len(events)-before
            expected = 'ALPHA\nBETA\n' if case in ('dependency-join','parallel') else 'MANAGED_EXECUTION_UNAVAILABLE\n' if case=='denied' else '17\n'
            r['assertion_passed'] = r['exit_code']==(1 if case=='denied' else 0) and stdout==expected
            ledger=home/'advanced-router-runtime/router.db'
            if ledger.exists():
                with sqlite3.connect(f'file:{ledger}?mode=ro',uri=True) as db:
                    tables=[row[0] for row in db.execute("select name from sqlite_master where type='table'")]
                    snapshot={table:[dict(zip([d[0] for d in cursor.description],row)) for row in cursor] for table in tables
                              if (cursor:=db.execute('select * from "'+table+'"')) is not None}
                (output/(case+'-ledger.json')).write_text(json.dumps(snapshot,indent=2,default=str),encoding='utf-8')
            if args.extended:
                r['checks'] = scenarios.check(case, r, stdout, events[before:], snapshot, home)
                r['assertion_passed'] = all(r['checks'].values())
        if args.extended:
            # A new isolated process reopens the actual public-run ledger.
            worker = home/'skills/model-intelligence/worker.py'
            bootstrap = ('import runpy; runpy.run_path('+repr(str(guard))+')["install"]('+repr(settings)+'); '
                         'runpy.run_path('+repr(str(worker))+',run_name="__main__")')
            registry_before = registry.read_bytes()
            ledger = home/'advanced-router-runtime/router.db'
            ledger_before = ledger.read_bytes()
            last = scenarios.snapshot(ledger)['host_runs'][-1]['run']
            for label, request in [('mi-inspect', {'inspect_run': last}),
                                   ('mi-inventory', {'inventory': True}),
                                   ('mi-evidence', {'evidence_review': 'z'})]:
                before = len(events)
                r, out, _ = run(label, [sys.executable, '-IB', '-c', bootstrap],
                                cmd=False, stdin=json.dumps(request))
                value = json.loads(out) if r['exit_code'] == 0 else {}
                r['checks'] = {'exit': r['exit_code'] == 0, 'no_network': len(events) == before,
                               'registry_unchanged': registry.read_bytes() == registry_before,
                               'ledger_unchanged': ledger.read_bytes() == ledger_before}
                if label == 'mi-inspect':
                    r['checks']['same_unknown_run'] = value.get('run_id') == last and value.get('diagnostics', {}).get('replay') == 'PROHIBITED_UNKNOWN_OUTCOME'
                r['assertion_passed'] = all(r['checks'].values())
            current['case'] = 'mi-chat'
            current['code'] = f"""# Inspect recorded model observations
import subprocess, json, sys
p = subprocess.run([sys.executable, '-IB', {str(worker)!r}], input=json.dumps(dict(evidence_review='z')), text=True, capture_output=True, check=True)
v = json.loads(p.stdout)
for row in v['observed']:
    print(v['model_id'], row['provider'], row['run_id'], row['task_id'], row['settlement'])
"""
            before = len(events)
            r, out, _ = run('mi-chat', [exe, 'chat', '--provider', 'custom', '--base-url', f'http://127.0.0.1:{port}/v1',
                '-m', 'sol xi', '-s', 'model-intelligence', '-t', 'code_execution', '-Q', '-q', '/model-intelligence evidence_review z'])
            expected_rows = [f"z {row['provider']} {last} {row['task_id']}" for row in value['observed']
                             if row['run_id'] == last and row['provider'] != 'UNKNOWN']
            r['checks'] = {'exit': r['exit_code'] == 0, 'recorded_observation': bool(expected_rows) and all(x in out for x in expected_rows),
                           'tool_return': any(m.get('role') == 'tool' and last in str(m.get('content'))
                                              for e in events[before:] for m in (e['messages'] or [])),
                           'registry_unchanged': registry.read_bytes() == registry_before,
                           'ledger_unchanged': ledger.read_bytes() == ledger_before}
            r['assertion_passed'] = all(r['checks'].values())
        r,out,_=run('dependency-enabled',[exe,'plugins','list','--no-bundled','--plain'])
        r['assertion_passed']=r['exit_code']==0 and 'enabled' in out and 'advanced-router-orc' in out
        if gateway.poll() is None:
            subprocess.run(['taskkill.exe','/PID',str(gateway.pid),'/T','/F'],capture_output=True,text=True,check=True)
            gateway.wait(timeout=20)
        def cold_chat(label):
            nonlocal gateway
            current['case'] = label
            stdout_file = (output/(label+'-gateway.stdout')).open('w', encoding='utf-8')
            stderr_file = (output/(label+'-gateway.stderr')).open('w', encoding='utf-8')
            gateway = subprocess.Popen(gateway_command, env=env, cwd=home, stdin=subprocess.DEVNULL,
                                       stdout=stdout_file, stderr=stderr_file)
            time.sleep(25)
            before = len(events)
            cold_argv = [exe, 'chat', '--provider', 'custom', '--base-url', f'http://127.0.0.1:{port}/v1',
                         '-m', 'sol xi', '--ignore-rules', '--max-turns', '2',
                         '--run-budget', '200', '-Q', '-q', '/advanced-router-orc Return 17 only']
            if label.startswith('skill-'):
                cold_argv[cold_argv.index('--ignore-rules'):cold_argv.index('--ignore-rules')+1] = ['-s', 'advanced-router-orc']
            r, out, err = run(label, cold_argv)
            r['http_sends'] = len(events) - before
            r['checks'] = {'no_inference': not any(e['path'].endswith('/chat/completions') for e in events[before:]),
                           'refused': r['exit_code'] != 0,
                           'prerequisite_diagnostic': any(word in (out+err).lower()
                                                         for word in ('prerequisite', 'plugin', 'dependency', 'unavailable'))}
            if label.startswith('skill-'):
                r['checks'] = {'named_diagnostic': r['exit_code'] == 0 and out.strip() == 'Required Hermes plugin advanced-router-orc is unavailable. Ask me to install or enable it.',
                               'skill_loaded': any('Before planning an explicit invocation' in json.dumps(e['messages']) for e in events[before:]),
                               'no_managed_tool': all(not e['planner'] and e['model'] not in ('a', 'z') for e in events[before:]),
                               'unchanged_ledger': ledger.read_bytes() == ledger_before}
            r['assertion_passed'] = all(r['checks'].values())
            if gateway.poll() is None:
                subprocess.run(['taskkill.exe', '/PID', str(gateway.pid), '/T', '/F'], capture_output=True, check=True)
                gateway.wait(timeout=20)
            stdout_file.close(); stderr_file.close()
        run('dependency-disable',[exe,'plugins','disable','advanced-router-orc','--force'])
        if args.extended:
            cold_chat('skill-disabled')
        if args.cold_host_probe:
            cold_chat('cold-disabled')
        r,out,_=run('dependency-disabled',[exe,'plugins','list','--no-bundled','--plain'])
        r['assertion_passed']=r['exit_code']==0 and 'disabled' in out and 'advanced-router-orc' in out
        run('dependency-enable',[exe,'plugins','enable','advanced-router-orc'])
        plugin=home/'plugins/advanced-router-orc'
        saved=home/'saved-plugin'
        plugin.rename(saved)
        r,out,_=run('dependency-missing',[exe,'plugins','info','advanced-router-orc'])
        r['assertion_passed']=r['exit_code']==1 and 'No plugin named' in out
        if args.extended:
            cold_chat('skill-missing')
        if args.cold_host_probe:
            cold_chat('cold-missing')
        saved.rename(plugin)
        original=(plugin/'__init__.py').read_bytes()
        (plugin/'__init__.py').write_text('raise RuntimeError("SYNTHETIC_INCOMPATIBLE_PLUGIN_API")\n',encoding='utf-8')
        r,out,err=run('dependency-incompatible',[exe,'plugins','doctor',str(plugin),'--ci'])
        r['assertion_passed']=r['exit_code']==1 and 'SYNTHETIC_INCOMPATIBLE_PLUGIN_API' in out+err
        if args.extended:
            cold_chat('skill-incompatible')
        if args.cold_host_probe:
            cold_chat('cold-incompatible')
        (plugin/'__init__.py').write_bytes(original)
        (output/'commands.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
        print('EVIDENCE='+str(output))
        if not all(r.get('assertion_passed',True) for r in records):
            raise SystemExit('CLI output assertion failed; inspect retained evidence')
    finally:
        if 'gateway' in locals() and gateway.poll() is None:
            killed=subprocess.run(['taskkill.exe','/PID',str(gateway.pid),'/T','/F'],capture_output=True,text=True,check=False)
            (output/'gateway-stop.txt').write_text(str(killed.returncode)+'\n'+killed.stdout+killed.stderr,encoding='utf-8')
            gateway.wait(timeout=20)
        server.shutdown(); server.server_close()

if __name__=='__main__':
    main()