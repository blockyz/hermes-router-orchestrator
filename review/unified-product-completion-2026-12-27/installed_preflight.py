import sys,os,json,importlib.util,sqlite3
from pathlib import Path
from unittest.mock import Mock
from contextlib import closing
home=Path(os.environ['HERMES_HOME']);home.mkdir()
plugin=Path(sys.argv[1]);catalog=Path(sys.argv[2]);cfg=home/'isolated.yaml';cfg.write_text('{}')
os.environ['HERMES_ROUTER_DB']=str(home/'router.db');os.environ['ROUTER_MAIN_MODEL']='sealion coding'
sys.path.insert(0,str(plugin/'runtime'))
spec=importlib.util.spec_from_file_location('installed_worker',plugin/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
rows=json.loads(catalog.read_bytes())['models'];inventory={x['model_id'] for x in rows if 'model_id' in x}
wire=Mock();wire.post.side_effect=AssertionError('unexpected dispatch')
for task in ['compute 8+9','derive a CSV header','summarize an empty log']:
    args={'task':task,'contract':{'tasks':[{'id':'one','objective':task,'deliverable':'text'}]}}
    result=module.execute(args,home,catalog,cfg,inventory,wire,origin='offline:'+task)
    print(json.dumps({k:result.get(k) for k in ['run_id','status','model_calls','error','duration_s']}))
    assert result['status']=='BLOCKED'
wire.post.assert_not_called()
