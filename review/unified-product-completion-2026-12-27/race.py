from pathlib import Path
import multiprocessing as mp,sqlite3,os,json,time
from contextlib import closing
from router import registry,scheduler

def worker(path,i,bar,q):
    scheduler.snapshot=lambda:{'allocations':{'shared':{'observed_at':int(time.time()),'width':2,'rpm':2,'remaining':5}}}
    sc=scheduler.Scheduler(path);sc.inventory_order=('m',)
    with closing(sqlite3.connect(path)) as db:actual=db.execute('pragma database_list').fetchone()[2]
    bar.wait(timeout=30)
    try:
        rid=sc.create_reservation('shared',str(i),'m')['reservation_id'];sc.claim_dispatch(rid);state='claimed'
    except PermissionError:state='denied'
    q.put((os.getpid(),actual,state))
if __name__=='__main__':
    path=str(Path(os.environ['HERMES_HOME'])/'race.db');registry.ROUTER_DB=path;registry.init_router_db()
    q=mp.Queue();bar=mp.Barrier(4);children=[mp.Process(target=worker,args=(path,i,bar,q)) for i in range(4)]
    for p in children:p.start()
    for p in children:p.join(45);assert p.exitcode==0
    rows=[q.get(timeout=3) for _ in children];print(json.dumps(rows))
    assert all(Path(r[1]).samefile(path) for r in rows) and sum(r[2]=='claimed' for r in rows)==2
    with closing(sqlite3.connect(path)) as db:assert db.execute('select count(*) from pool_calls').fetchone()==(2,)
