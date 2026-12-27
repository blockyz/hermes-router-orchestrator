import os,json,sys,subprocess
from pathlib import Path
from router.intelligence import query,denied
home=Path(os.environ['HERMES_HOME'])
db=home/'advanced-router-runtime/router.db'
assert not db.exists()
worker=home/'skills/model-intelligence/worker.py'
def call(**request):
    p=subprocess.run([sys.executable,'-IB',str(worker)],input=json.dumps(request),capture_output=True,text=True,check=True)
    return json.loads(p.stdout)
trace={'approval_mode':'simulated operator API; no human approval'}
trace['empty']=call(inventory=True)
assert not db.exists() and trace['empty']['ledger_status']=='NOT_FOUND'
for value in (2,5):
    row=dict(provider='lab',model_id='lab-1',facts={'rpm':dict(value=value,source=f'fixture-{value}',provenance='OBSERVED')})
    trace[str(value)]=call(register_provider=row)
trace['inventory']=call(inventory=True)
entry=trace['inventory']['pending'][0]
assert entry['dispatch_status']=='RESTRICTED' and entry['facts']['rpm']['status']=='CONFLICTING' and entry['facts']['tpm']['status']=='UNKNOWN'
trace['before']=call(preferences=True)
trace['proposal']=call(propose_change={'tasks':{'coding':['model:lab-1']}})
v=trace['proposal']['version']
assert set(trace['proposal']['diff'])=={'preferences'}
trace['review']=call(validate_version=v)
assert trace['review']['fresh'] and not trace['review']['activatable']
assert denied({'critical_only':['model:lab-1']},'lab-1','lab')
for action,target in [('approve_version',v),('activate_version',v),('rollback_to','initial')]:
    trace[action]=query(str(db),{action:target},operator=True)
    now=call(preferences=True)
    trace[action+'-state']=now
    assert now['access_policy']==trace['before']['access_policy'] and call(inventory=True)==trace['inventory']
    if action=='activate_version':assert now['version']==v and now['preferences']['task_priority']['coding']==['model:lab-1']
assert now==trace['before']
print(json.dumps(trace,indent=2))
