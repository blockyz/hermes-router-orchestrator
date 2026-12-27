import os,json,sqlite3,sys,time,difflib,threading
from pathlib import Path
from contextlib import closing
from desktop_router.worker import execute,KEY,plan
from desktop_router.test_managed import route,reply,child
from desktop_router.test_workspace import BAD,FIX
from desktop_router.workspace import Workspace,FIXED
from router import registry
from router.capacity import allocations
from router.intelligence import query
home=Path(os.environ['HERMES_HOME']); home.mkdir()
registry.ROUTER_DB=str(home/'advanced-router-runtime/router.db')
os.environ['ROUTER_MAIN_MODEL']='sealion coding'
config=home/'config.yaml'; config.write_text('{}')
catalog=home/'registry.json'; output={}
class Wire:
    def __init__(self): self.calls=[]
    def post(self,url,headers,body,timeout):
        request=json.loads(body);msg=request['messages'];model=request['model']
        self.calls.append([model,threading.get_ident(),time.monotonic()])
        if case=='E' and len(self.calls)<=2: barrier.wait(timeout=12)
        if case=='D' and len(self.calls)==1:return reply(code=429)
        if case=='H':return reply('Step,Status')
        if case=='F' and len(msg)>1:
            inp=json.loads(msg[-1]['content'])['inputs'][0]
            assert inp['producer']=='make' and inp['content']=='ok'
            return reply('verified')
        if case in ('BC','S38'):
            seen=[json.loads(m['content']) for m in msg if m['role']=='tool']
            if seen and seen[-1]['passed']:return reply(json.dumps({'source':FIX}))
            if case=='S38':catalog.write_text('{"models":[]}')
            proposed=FIX if seen else FIX.replace('n + 1','n + 2')
            return reply(None,calls=[{'type':'function','id':str(len(seen)),'function':{'name':'check_fix','arguments':json.dumps({'source':proposed})}}])
        return reply()
for case in ['preflight','BC','S38','D','E','F','H']:
    wire=Wire();tasks=[child()];opts={};rows=[route('z','koskon'),route('a','wowrouter')];evidence={}
    if case=='preflight':
        real=Path(sys.argv[1]);rows=json.loads(real.read_bytes())['models'];assert not allocations(rows)
        assert not any(registry.managed_evidence(x) for x in rows)
        output[case]={'configured':len(rows),'hash':__import__('hashlib').sha256(real.read_bytes()).hexdigest(),'eligible_allocations':0,'verified_managed_bindings':0};continue
    os.environ[KEY]='offline-test-placeholder'
    if case in ('BC','S38'):
        root=home/'cache/scratch'/('router-'+case);root.mkdir(parents=True);path=root/'source.py';path.write_text(BAD)
        spec={**FIXED,'root':str(root),'function':'inclusive','allowed':['source.py'],'cases':[[1,[1]],[2,[1,2]],[4,[1,2,3,4]]]}
        scope=Workspace(spec,'fix');evidence['before']=scope.run_cases(scope.original).returncode;assert evidence['before']!=0
        tasks=[{'id':'fix','objective':'repair inclusive upper endpoint','workspace':spec}];rows=[route('z','koskon','AGENTIC')]
    if case=='D':opts={'recover':True}
    if case=='E':
        tasks=[child(n) for n in ('first','second','third')];opts={'parallel':True,'joined':'ok\nok\nok'};barrier=threading.Barrier(2)
    if case=='F':tasks=[child('make'),child('consume',dependencies=['make'],expected='verified')]
    if case=='H':tasks=[{'id':'header','objective':'CSV header for status checklist','csv_row':['Step','Status']}]
    catalog.write_text(json.dumps({'models':rows}))
    args={'task':'controlled '+case,'contract':{'tasks':tasks,**opts}}
    result=execute(args,home,catalog,config,{r['model_id'] for r in rows},wire,origin='controlled:'+case)
    output[case]={'run':result['run_id'],'counts':result.get('counts'),'accepted':result['parent_accepted'],'sends':wire.calls,'duration':result.get('duration_s'),'dimensions':result.get('dimensions'),'evidence':evidence}
    if case=='BC':
        evidence['diff']=''.join(difflib.unified_diff(BAD.splitlines(True),path.read_text().splitlines(True),'old/source.py','new/source.py'))
        evidence['after']=scope.run_cases(path.read_text()).returncode
        assert evidence['after']==0 and result['counts']['tools']==2
    if case=='S38':assert len(wire.calls)==1 and path.read_text()==BAD
    if case=='E':assert len(wire.calls)==3 and len({x[1] for x in wire.calls})>=2
    if case=='F':assert result['artifacts']['make']['content']=='ok'
    if case=='D':assert result['fallbacks']==1
    if case=='H':
        before='# Status\n\n## Header\nOLD\n\n## Notes\nKeep\n';after=before.replace('OLD',result['artifacts']['header']['content']);assert after.replace('Step,Status','OLD')==before
        (home/'status.md').write_text(after);evidence['external_harness_diff']=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True)))
    assert result['parent_accepted']==(case!='S38'),output[case]
    print(json.dumps(output[case]),flush=True)
    (home/'summary.json').write_text(json.dumps(output,indent=2))
