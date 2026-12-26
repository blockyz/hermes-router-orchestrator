"""One isolated payload for the native checked tool; no Hermes dispatch here."""
import http.client
import json
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path


class Local:
    def __init__(self, port):
        if not 1024 <= port <= 65535 or port == 8317:
            raise ValueError('fixture port')
        self.port = port

    def post(self, url, headers, body, timeout_s):
        if url != f'http://127.0.0.1:{self.port}/v1/chat/completions':
            raise ValueError('wrong destination')
        from orchestrator.cliproxy_adapter import HttpResponse
        with closing(http.client.HTTPConnection('127.0.0.1', self.port, timeout=timeout_s)) as c:
            c.request('POST', '/v1/chat/completions', body, headers)
            r = c.getresponse()
            return HttpResponse(r.status, dict(r.getheaders()), r.read())


def execute(root):
    peer = None
    events = []
    def audit(event, args):
        if event in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto'):
            address = args[:2] if event == 'socket.getaddrinfo' else args[-1]
            events.append([event, address])
            if not peer or address != peer:
                raise PermissionError('outside fixture')
    sys.addaudithook(audit)
    from staging.projection import atomic, bind, publish
    os.environ.update(bind(root))
    from orchestrator.approvals import ApprovalInbox
    from orchestrator.cliproxy_adapter import CliProxyApiAdapter
    from orchestrator.contracts import (
        AcceptanceCriterion,
        ParentRequest,
        TaskContract,
        VerificationType,
    )
    from orchestrator.runtime import RequestRuntime
    from orchestrator.tests.mock_provider import MockProviderServer
    from wp2a_fixture import create_isolated_test_db

    db = root / 'router.db'
    auth = root / 'approval.db'
    assert not db.exists() and not auth.exists()
    name = 'm3proof'
    create_isolated_test_db(str(db), model_id='fixture', provider='loopback', quota_identity='local',
                            run_id=name, grant_id=name, grant_max_calls=1, policy='NORMAL')
    inbox = ApprovalInbox(auth, 'owner', name)
    inbox.issue(name, name, int(time.time()) + 60)
    assert inbox.redeem(name) == name and inbox.redeem(name) is None
    def sql(path, query):
        with closing(sqlite3.connect(path)) as conn:
            return conn.execute(query).fetchall()
    server = MockProviderServer()
    url = server.start()
    try:
        option = {'name': 'local', 'model': 'fixture', 'provider': 'loopback'}
        atomic(root/'config.yaml', {'model':{'default':'sealion coding'}, 'delegation':{'backend':'model_map','backends':{'model_map':{'options':[option]}}}})
        atomic(root/'provider.json', {'provider': 'loopback','enabled': True,'models': ['fixture'],'url': url})
        publish(root)
        transport = Local(int(url.split(':')[-1].split('/')[0]))
        peer = ('127.0.0.1', transport.port)
        receipt = {}
        def respond(body):
            receipt.update(reservation=sql(db, 'select status,dispatched_at,idempotency_key from quota_reservations'),
                           grant=sql(db, 'select calls_used from grants'), request=body)
            status, headers, data = server.scenario_success(body)
            receipt.update(http=status, response=json.loads(data))
            return status, headers, data
        server.scenario = respond
        adapter = CliProxyApiAdapter(base_url=url, api_key='fixture', model_id='fixture',
                                    timeout_s=3, stream=False, http_client=transport)
        rt = RequestRuntime(db_path=str(db), run_id=name, grant_id=name, adapter=adapter)
        task = TaskContract(task_id=name, objective='build', parent_request_id=name,
                            required_capability='ROUTINE_CODING', task_class='coding',
                            acceptance_criteria=[AcceptanceCriterion('check','expected',VerificationType.AUTO,'mock-ok')])
        result = rt.execute(ParentRequest(parent_request_id=name, objective='build', tasks=[task]))
        rows = sql(db,'select status,dispatched_at,idempotency_key,actual_usage from quota_reservations')
        spent = sql(auth,'select spent from host_approvals')
        grant = sql(db,'select calls_used from grants')
        out = result['task_outputs'][name]
        assert len(server.request_log) == 1 and result['status']=='SUCCEEDED', (events, result, receipt)
        assert out['selected_model']==receipt['request']['model']=='fixture' and out['acceptance_outcome']=='passed'
        assert spent == grant == receipt['grant'] == [(1,)] and len(rows)==1 and rows[0][0]=='CONSUMED'
        assert receipt['reservation']==[('RESERVED',*rows[0][1:3])] and all(rows[0][1:3])
        assert [e[1] for e in events if e[0]=='socket.connect']==[peer]
        return {'result': result, 'receipt': receipt, 'settlement': rows, 'approval': spent, 'grant': grant, 'network': events, 'pid': os.getpid()}
    finally:
        server.stop()

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    print(json.dumps(execute(Path.cwd())))
