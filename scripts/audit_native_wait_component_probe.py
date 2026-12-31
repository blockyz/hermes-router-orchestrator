"""No-model component probes of verbatim installed AST nodes; NOT CLI integration.
No core/profile edits. Synthetic child/parent, entry cleanup, spawn adapter.
Heartbeat time is accelerated by calling its unmodified tick method directly.
"""
import ast, concurrent.futures, contextlib, contextvars, dataclasses, enum, hashlib, hmac, json, logging, math, secrets, sys, threading, time, types
from pathlib import Path
from typing import Any, Callable, Mapping, Optional
BASE=Path('C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent')
ns=dict(globals()); ns.update(dataclass=dataclasses.dataclass, field=dataclasses.field, Future=concurrent.futures.Future, TimeoutError=concurrent.futures.TimeoutError, FuturesTimeoutError=concurrent.futures.TimeoutError, logger=logging.getLogger('component'))
@contextlib.contextmanager
def quiet(*a,**kw):
    yield
ns['_quiet']=quiet

def load_nodes(rel,names):
    path=BASE/rel; text=path.read_text(encoding='utf-8'); tree=ast.parse(text)
    selected=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
    assert len(selected)==len(names), (rel,names)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+selected,type_ignores=[])),str(path),'exec'),ns)
    print('SOURCE',rel,hashlib.sha256(path.read_bytes()).hexdigest())
load_nodes('agent/subagent_lifecycle.py',{'SubagentLifecycleError','SubagentState','SubagentHandle','SubagentStatus','SubagentTerminalState','SubagentCancelResult','SubagentResult','SubagentReconnectResult','_Record','_Registry','_opt_str','_handle_is_well_formed','_coerce_handle','_session_id_of','_clip','SubagentLifecycleService'})
# Copy the actual assignment nodes for constants and validation checks, not invented values.
tree=ast.parse((BASE/'agent/subagent_lifecycle.py').read_text(encoding='utf-8'))
needed={'PUBLIC_CONTRACT_VERSION','_MAX_RESULT_CHARS','_TERMINAL_RETENTION_SECONDS','_SECRET','_HANDLE_FIELD_CHECKS'}
for node in tree.body:
    targets=node.targets if isinstance(node,ast.Assign) else [node.target] if isinstance(node,ast.AnnAssign) else []
    if any(isinstance(t,ast.Name) and t.id in needed for t in targets):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'installed-assignments','exec'),ns)
ns['_REGISTRY']=ns['_Registry']()
load_nodes('agent/subagents/child_run.py',{'_Heartbeat','_ChildRun','_child_activity_fingerprint','_child_last_event_age','_defer_close_after_timeout'})
# Preserve constants from installed file. No changes to thresholds/grace.
tree=ast.parse((BASE/'agent/subagents/child_run.py').read_text(encoding='utf-8'))
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {'_HEARTBEAT_INTERVAL','_HEARTBEAT_STALE_CYCLES_IDLE','_HEARTBEAT_STALE_CYCLES_IN_TOOL','_STALE_RESULT_GRACE_SECONDS','_LIVENESS_POLL_SECONDS','_BUDGET_WARNING_FRACTION'} for t in node.targets):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'installed-assignments','exec'),ns)
# Import-only dependencies replaced with explicit no-model boundary doubles.
for name in ['agent','agent.subagents','agent.daemon_pool','agent.subagents.progress','agent.delegation_context','agent.subagents.routes','agent.subagents.spawn']:
    sys.modules[name]=types.ModuleType(name)
sys.modules['agent.daemon_pool'].DaemonThreadPoolExecutor=concurrent.futures.ThreadPoolExecutor
sys.modules['agent.subagents.progress'].child_task_message=lambda goal,context: goal
@contextlib.contextmanager
def scope(*a,**k): yield
sys.modules['agent.delegation_context'].delegated_child_context=scope
sys.modules['agent.subagents.routes'].child_profile_scope=scope
ns.update(_get_child_timeout=lambda:None,_get_subagent_approval_callback=lambda:None,set_approval_callback=lambda x:None,_kernel_owner_session_id=lambda c:'synthetic',format_iteration_progress=lambda a,b:f'{a}/{b}')
ns['redact_child_text']=lambda s,**k:s
ns['_safe_progress']=lambda *a,**k:None
ns['_append_missed_steer']=lambda *a:None

class Child:
    session_id='synthetic-child'
    def __init__(self):
        self.entered=threading.Event(); self.release=threading.Event(); self.finished=threading.Event(); self.closed=threading.Event(); self.stops=0
    def get_activity_summary(self): return {'api_call_count':1,'current_tool':None,'last_activity_ts':1.0,'max_iterations':0}
    def run_conversation(self,**kw):
        self.entered.set(); self.release.wait(); self.finished.set(); return {'synthetic':True}
    def close(self): self.closed.set()
parent=types.SimpleNamespace(session_id='synthetic-parent',_touch_activity=lambda desc:None)
S=ns['SubagentState']; service=ns['SubagentLifecycleService'](lambda:parent)
def record(sid):
    created=time.time(); handle=ns['SubagentHandle'](1,sid,parent.session_id,None,created,None,None,'leaf',1,service._capability(sid,parent.session_id,created))
    rec=ns['_Record'](handle,S.RUNNING,created)
    ns['_REGISTRY'].records[sid]=rec
    return rec

# Test 1: bounded observation does not stop, fail, or finish work.
rec=record('observation'); gate=threading.Event()
with concurrent.futures.ThreadPoolExecutor(1) as pool:
    rec.future=pool.submit(gate.wait)
    snap=service.wait(rec.handle,timeout_seconds=0.03)
    result=service.result(rec.handle)
    print('OBSERVATION',json.dumps({'state':snap.state.value,'completed':snap.completed,'timed_out':snap.timed_out,'ready':result.ready,'future_done':rec.future.done(),'reconnected':service.reconnect(rec.handle.to_dict()).connected}))
    assert snap.state==S.RUNNING and not snap.completed and snap.timed_out and not result.ready and not rec.future.done()
    gate.set(); rec.future.result()
# Default wait is unbounded observation: it returns only after an external completion.
rec_default=record('default-wait'); default_gate=threading.Event()
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    rec_default.future=pool.submit(default_gate.wait)
    observer=pool.submit(service.wait,rec_default.handle)
    time.sleep(0.03)
    assert not observer.done() and not rec_default.future.done()
    print('DEFAULT_WAIT',json.dumps({'observer_done':observer.done(),'worker_done':rec_default.future.done()}))
    default_gate.set(); observer.result()
print('TEST observation_timeout_nonterminal PASS')

# Test 2: default no-cap path + native heartbeat verdict, while child refuses cooperative stop.
child=Child(); hb=ns['_Heartbeat'](child,parent,0)
run=ns['_ChildRun'](child,parent,0,'synthetic',None,None,heartbeat=hb)
# Side-effecting entry decoration is outside this component test.
run.close_steering=lambda:None
run.finish_failed=lambda entry,*a,**k:entry
ns['_signal_child_stop']=lambda c,*a,**k:setattr(c,'stops',c.stops+1)
ns['_close_child']=lambda c,msg:c.close()
raw_holder={}
def spawn_adapter(*args):
    raw,error,deferred=run.await_child()
    raw_holder.update(raw=raw,error=error,deferred=deferred)
    if deferred: ns['_defer_close_after_timeout'](child,run.deferred_future)
    return error or {'status':'completed'}
sys.modules['agent.subagents.spawn']._run_child_lifecycle=spawn_adapter
rec=record('native-stale'); rec.agent=child
start=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(1) as pool:
    rec.future=pool.submit(service._run,rec,'synthetic',parent)
    assert child.entered.wait(2)
    hb.tick() # actual initial activity change, then 15 frozen native ticks
    for _ in range(ns['_HEARTBEAT_STALE_CYCLES_IDLE']): hb.tick()
    terminal=service.wait(rec.handle) # unbounded public wait, no Router deadline
    result=service.result(rec.handle)
    data={'state':terminal.state.value,'completed':terminal.completed,'wait_timed_out':terminal.timed_out,'ready':result.ready,'error':result.error_classification,'native_timeout_seconds':raw_holder['error']['timeout_seconds'],'close_deferred':raw_holder['deferred'],'inner_worker_done':run.deferred_future.done(),'child_finished':child.finished.is_set(),'child_closed':child.closed.is_set(),'stop_requests':child.stops,'elapsed_seconds':round(time.monotonic()-start,3)}
    print('NATIVE_STALE',json.dumps(data))
    assert result.ready and result.terminal_state==S.FAILED and result.error_classification=='TIMEOUT'
    assert raw_holder['deferred'] and not run.deferred_future.done() and not child.closed.is_set()
    child.release.set(); run.deferred_future.result(); assert child.closed.wait(2)
    print('AFTER_REAL_COMPLETION',json.dumps({'inner_worker_done':run.deferred_future.done(),'child_finished':child.finished.is_set(),'child_closed':child.closed.is_set(),'public_state':service.status(rec.handle).state.value,'same_result_hash':service.result(rec.handle).result_hash==result.result_hash,'reconnect':service.reconnect(rec.handle.to_dict()).connected}))
print('TEST default_native_stale_early_terminal PASS')
# Fresh registry simulates a new process's absence of handles; not crash recovery integration.
ns['_REGISTRY']=ns['_Registry']()
u=service.wait(rec.handle); r=service.result(rec.handle); c=service.reconnect(rec.handle)
print('MISSING_HANDLE',json.dumps({'wait_state':u.state.value,'wait_completed':u.completed,'result_ready':r.ready,'result_error':r.error_classification,'connected':c.connected,'reconnect_diagnostic':c.diagnostic}))
assert u.state==S.UNKNOWN and u.completed and not r.ready and not c.connected
print('SUMMARY 2 component tests PASS; no model, network, Router, runtime edit or public CLI acceptance')