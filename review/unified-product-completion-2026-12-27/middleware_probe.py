import json
from types import SimpleNamespace as NS
from hermes_cli import plugins, middleware as m
from hermes_sdk.middleware import BlockRequest, _TARGETS
from hermes_sdk import API_VERSION
mgr=plugins.PluginManager()
plugins._delivery_manager=lambda: mgr
k=m.LLM_REQUEST_MIDDLEWARE
counts={}
for case in ('block','throw','absent','legacy_throw'):
    events=[]
    def cb(*args,**kw):
        events.append('evaluated')
        if case=='block':return BlockRequest(message='deny')
        raise RuntimeError('controlled')
    act=NS(ctx=NS(plugin_id='test'),services=None,session=lambda s:None)
    sdk=m.SdkMiddleware(k,m._handler(act,NS(target=_TARGETS[k],callback=cb)))
    mgr._middleware[k]=[] if case=='absent' else [cb if case=='legacy_throw' else sdk]
    try:
        m.apply_llm_request_middleware({'model':'local','messages':[]},session_id='probe')
        events.append('terminal')
    except Exception as e:events.append(type(e).__name__+':'+str(e))
    counts[case]=events
print(json.dumps([API_VERSION,counts]))
