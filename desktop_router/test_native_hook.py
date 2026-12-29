"""Native hook authorization uses a leased Host turn, never model arguments."""
import importlib.util
import sys
from pathlib import Path
from time import monotonic
from types import ModuleType
from types import SimpleNamespace as NS


def test_bound_turn_authorizes_native_hook_without_message(monkeypatch):
    path = Path(__file__).parent / '__init__.py'
    spec = importlib.util.spec_from_file_location('hook_native_plugin',path,submodule_search_locations=[str(path.parent)])
    plugin=importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules,spec.name,plugin)
    spec.loader.exec_module(plugin)
    loop=NS(_router_turns={},run_conversation=lambda *a,**k: None,
            run_tool_round=lambda *a,**k: None)
    agent=ModuleType('agent');agent.conversation_loop=loop
    monkeypatch.setitem(sys.modules,'agent',agent)
    hooks={}
    ctx=NS(register_hook=lambda name,fn: hooks.update({name:fn}),register_tool=lambda **kw: None)
    plugin.register(ctx)
    loop._router_turns[('session','turn')]=NS(bare=False,deadline=monotonic()+60,allow_main=False)
    args={'task':'sum','contract':{'direct':'17'}}
    assert hooks['pre_tool_call']('advanced_router_run',args,session_id='session',turn_id='turn',tool_call_id='call') is None
    result=hooks['pre_tool_call']('advanced_router_run',args,session_id='other',turn_id='turn',tool_call_id='call')
    assert result['action']=='block'
