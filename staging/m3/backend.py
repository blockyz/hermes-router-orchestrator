"""Disposable m3proof profile only. Load via a sessionless Desktop command."""
import json
import os
import subprocess
import sys
import tempfile
import traceback
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = Path('X:/hermes-native-m3/staging/m3')
TOOL = 'm3proof_checked'

def register(ctx):
    from hermes_cli.plugins import get_plugin_command_handler, iter_hook_callbacks
    from hermes_constants import get_hermes_home
    from tools.calls import handle_function_call
    from tools.registry import registry
    if ROOT.name != 'm3proof' or get_hermes_home().resolve() != ROOT:
        raise RuntimeError('wrong scope')
    trace = ROOT/'trace.jsonl'
    def log(event, **fields):
        with trace.open('a',encoding='utf8') as f:
            print(json.dumps(dict(event=event,pid=os.getpid(),parent=os.getppid(),**fields)),file=f)
    def stack():
        return [[Path(x.filename).name,x.name,x.lineno] for x in traceback.extract_stack() if Path(x.filename).name in ('methods_tools.py','methods_tools_plugin_commands.py','calls.py','registry.py','plugins.py','plugin_command_dispatch.py')]
    log('register',home=str(ROOT),prior=bool(registry.get_entry(TOOL)))
    handles=[]
    state={}
    def pre(tool_name, args, **kw):
        if tool_name != TOOL:
            return
        if not state.get('id') or args != {'request_id':state['id']} or kw.get('tool_call_id')!=state['id']:
            return {'action':'block','message':'Unbound proof'}
        log('pre_tool_call',call=state['id'],stack=stack())
        state['allowed']=True
    def handle(args, **kw):
        if not state.pop('allowed',False) or args != {'request_id':state['id']}:
            return json.dumps({'error':'missing hook'})
        log('handler',call=state['id'],stack=stack())
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','COMSPEC','PATHEXT') if k in os.environ}
            env.update(dict.fromkeys(['HOME', 'USERPROFILE', 'HERMES_HOME', 'APPDATA', 'LOCALAPPDATA', 'TMP', 'TEMP', 'TMPDIR'],tmp))
            proc=subprocess.run([sys.executable,'-IB',str(WORK/'run.py')],env=env,cwd=tmp,text=True,capture_output=True,check=False,timeout=20)
            log('worker',code=proc.returncode, data=json.loads(proc.stdout) if not proc.returncode else proc.stderr[-450:])
            return json.dumps({'ok':proc.returncode==0})
    def command(arg):
        result='M3 Error dispatch'
        try:
            call=str(uuid.UUID(arg))
            (ROOT/'once').touch(exist_ok=False)
            state['id']=call
            log('command',call=call,stack=stack())
            raw=handle_function_call(TOOL,{'request_id':call},task_id=call,session_id=call,tool_call_id=call,enabled_tools=[TOOL],enabled_toolsets=['m3proof'])
            log('checked_return',value=str(raw)[:250])
            if json.loads(raw).get('ok') is True:
                result='M3 OK fixture mock-ok consumed '+call[:8]
        except (ValueError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            log('exception',kind=type(exc).__name__,stack=stack())
            result='M3 Error '+type(exc).__name__
        finally:
            state.clear()
            for h in reversed(handles):
                h.dispose()
            log('cleanup',tool=bool(registry.get_entry(TOOL)),command=bool(get_plugin_command_handler('m3proof')),hook=pre in iter_hook_callbacks('pre_tool_call'),active=[h.active for h in handles])
        return result
    handles.append(ctx.register_hook('pre_tool_call',pre))
    handles.append(ctx.register_tool(name=TOOL,toolset='m3proof',schema={'name':TOOL,'description':'One local test','parameters':{'type':'object','properties':{'request_id':{'type':'string'}},'required':['request_id'],'additionalProperties':False}},handler=handle))
    handles.append(ctx.register_command('m3proof',command,description='M3 proof'))