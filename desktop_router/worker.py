"""Private process: bind the profile ledger and short-lived liveness evidence."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import uuid
from contextlib import closing

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'runtime'))

from orchestrator.cliproxy_adapter import CliProxyApiAdapter, HttpResponse
from orchestrator.contracts import AcceptanceCriterion, ParentRequest, TaskContract, VerificationType
from orchestrator.runtime import RequestRuntime
from router import registry
from router.grants import issue_grant
from router.liveness import _unique

BASE = 'http://127.0.0.1:8317/v1'
KEY = 'HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY'


class LocalProxy:
    """No redirects, ambient HTTP proxies or HTTP retries."""
    reported_model = None
    status = None

    def models(self):
        with closing(http.client.HTTPConnection('127.0.0.1', 8317, timeout=5)) as conn:
            conn.request('GET', '/v1/models', headers={'Authorization': 'Bearer ' + os.environ[KEY]})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError('Proxy inventory unavailable')
            return {row['id'] for row in json.loads(response.read(2000000))['data']}

    def post(self, url, headers, body, timeout_s):
        if url != BASE + '/chat/completions':
            raise ValueError('Unexpected destination')
        with closing(http.client.HTTPConnection('127.0.0.1', 8317, timeout=timeout_s)) as conn:
            conn.request('POST', '/v1/chat/completions', body, headers)
            response = conn.getresponse()
            self.status = response.status
            data = response.read(2000000)
            if self.status == 200:
                try:
                    self.reported_model = json.loads(data).get('model')
                except (ValueError, AttributeError):
                    pass
            return HttpResponse(self.status, dict(response.getheaders()), data)


def execute(args, work, catalog, cfg, inventory, wire):
    objective, contract = args['task'], args['contract']
    if (set(args) != {'task', 'contract'} or not isinstance(contract, dict)
            or not isinstance(objective, str) or not 0 < len(objective.strip()) <= len(objective) <= 8000):
        raise ValueError('Invalid task')
    # Desktop may retain the old strict schema until its gateway restarts.
    # Require explicit framing on BOTH fields. No inferred workspace from text.
    marker = 'workspace-v1:'
    if (objective.startswith(marker) and set(contract) == {'expected'}
            and isinstance(contract['expected'], str) and contract['expected'].startswith(marker)):
        objective = objective[len(marker):].strip()
        contract = json.loads(contract['expected'][len(marker):], object_pairs_hook=_unique)
        if not objective or not isinstance(contract, dict) or 'expected' in contract:
            raise ValueError('Invalid workspace envelope')
    run = uuid.uuid4().hex
    scope = None
    limits = {'max_output_tokens': 1024, 'max_iterations': 1}
    if set(contract) == {'expected'}:
        expected = contract['expected']
        if not isinstance(expected, str) or not expected.strip() or len(expected) > 8000:
            raise ValueError('Exact output required')
        criterion = AcceptanceCriterion('exact', 'Required output', VerificationType.AUTO, expected)
    else:
        if __package__:
            from .workspace import Workspace
        else:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from workspace import Workspace
        scope = Workspace(contract, run)
        objective = scope.prompt(objective)
        limits['workspace'] = contract
        criterion = AcceptanceCriterion('workspace-cases', 'Change and verify', VerificationType.AUTO, contract)
    task = TaskContract(task_id=run, parent_request_id=run, objective=objective,
                        required_capability='ROUTINE_CODING', task_class='coding',
                        constraints=limits, acceptance_criteria=[criterion])
    paths = {'HERMES_CONFIG': cfg, 'ROUTER_PROVIDER_CONFIG': catalog}
    state = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}
    db = registry.ROUTER_DB
    registry.REGISTRY_PATH = str(catalog)
    rows = json.loads(catalog.read_bytes(), object_pairs_hook=_unique)['models']
    models = {}
    for row in rows:
        model = row.get('model_id')
        provider = row.get('provider')
        # This host only has authority for the verified free Sealion pool.
        if (provider == 'sealion' and model in inventory and row.get('usage_mode') == 'agentic'
                and row.get('verification_status') == 'verified' and row.get('agentic') is True
                and row.get('shared_quota_group') == provider and not row.get('removed')
                and row.get('enabled', True) is True and not row.get('reserved')):
            if sum(r.get('model_id', r.get('route_name')) == model for r in rows) != 1:
                raise ValueError('Ambiguous inventory')
            models[model] = provider
    if not models:
        raise ValueError('No enabled route in live proxy inventory')
    projection = work / 'routes.json'
    os.environ.update({k: str(v) for k, v in paths.items()}, HERMES_ROUTE_STATE=str(projection),
                      HERMES_SHADOW_LOG=str(work / 'shadow.json'))
    state.update(observed_at=int(time.time()), providers=dict.fromkeys(models.values(), True),
                 models=models, options={})
    projection.write_text(json.dumps(state))
    registry.populate_router_db()
    grants = {}
    for model, provider in models.items():
        with closing(sqlite3.connect(db)) as conn, conn:
            # 'agentic' describes mode, not availability. Require current /models evidence.
            current = conn.execute("UPDATE catalog SET availability='AVAILABLE' WHERE model_id=? "
                                   "AND live=1 AND retired=0 AND provider=? AND model_id IN "
                                   "(SELECT model_id FROM access_policy WHERE policy='NORMAL')",
                                   (model, provider)).rowcount
        if current:
            grants[model] = issue_grant(model, provider, provider, run, 'advanced-router-orc',
                                         1, 1024, ttl_minutes=3, execution_modes='AGENTIC',
                                         allowed_task_classes='coding', db_path=db)['grant_id']
    if not grants:
        raise ValueError('No authorized pool')
    adapter = CliProxyApiAdapter(BASE, api_key_env=KEY, http_client=wire, timeout_s=100)
    runtime = RequestRuntime(db_path=db, run_id=run, grant_id='no-default',
                             route_grants=grants, adapter=adapter,
                             workspace_verifier=scope.verify if scope else None)
    start = time.monotonic()
    result = runtime.execute(ParentRequest(parent_request_id=run, objective=objective, tasks=[task]))
    elapsed = round(time.monotonic() - start, 3)
    with closing(sqlite3.connect(db)) as conn:
        settlement = conn.execute('SELECT status, dispatched_at FROM quota_reservations WHERE run_id=?',
                                  (run,)).fetchall()
    return dict(run_id=run, status=result['status'], duration_s=elapsed, settlement=settlement,
                output=result['task_outputs'][run], usage=result['usage'],
                workspace=scope.report if scope else None)


if __name__ == '__main__':
    home = Path(os.environ['HERMES_HOME'])
    wire = LocalProxy()
    try:
        report = execute(json.load(sys.stdin), Path.cwd(), home / 'skills/model-routing-policy/registry.json',
                         home / 'config.yaml', wire.models(), wire)
    except Exception as exc:
        report = {'error': type(exc).__name__, 'outcome': 'UNKNOWN; do not replay'}
    print(json.dumps(dict(report, proxy_http=wire.status, proxy_model=wire.reported_model)))
