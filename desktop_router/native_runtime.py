"""Native Scheduler bridge: trusted route metadata, no provider calls or retry engine."""
import sqlite3
from contextlib import closing
from pathlib import Path

from router.scheduler import TaskContract


def execute_native(service, scheduler, bindings, *, db_path, job, parent, objective,
                   task_id='task', capability='ROUTINE_CODING', task_class='coding',
                   context=None, verifier=None):
    """One native AGENTIC Task; FAILED alone never authorizes another launch.

    ``bindings`` is trusted inventory keyed by Scheduler model identity, never
    supplied in tool JSON. Rates below the Agentic floor stay ineligible. Native
    permissions/tools are inherited; this bridge neither grants nor replaces them.
    """
    from .native import NativeBinding
    from .native_bridge import NativeExecutionBridge

    contract = TaskContract(capability=capability, task_class=task_class, task_id=task_id,
                            parent_request_id=job, objective=objective,
                            allowed_execution_adapters=['AGENTIC'])
    decision = scheduler.schedule(contract, job, task_id)
    if decision.selected_model is None:
        return {'job': job, 'task': task_id, 'status': 'BLOCKED',
                'reason': decision.selection_reason, 'acceptance': 'NOT_EVALUATED'}
    route = bindings.get(decision.selected_model)
    from .native_inventory import valid_binding

    if not valid_binding(route):
        return {'job': job, 'task': task_id, 'status': 'BLOCKED',
                'reason': 'Selected native route lacks reviewed binding/rate enforcement evidence',
                'acceptance': 'NOT_EVALUATED'}
    # Unique immutable native Attempt identity doubles as the reservation key.
    binding = NativeBinding(job, task_id, 'native-1', route['route'], route['provider'],
                            route['model'], parent)
    reservation = scheduler.create_reservation(decision.quota_identity, job,
                                               decision.selected_model,
                                               idempotency_key=binding.correlation)
    rid = reservation['reservation_id']
    claim = scheduler.claim_dispatch(rid)
    if claim is None or claim['already_dispatched']:
        return {'job': job, 'task': task_id, 'status': 'UNKNOWN',
                'acceptance': 'NOT_EVALUATED', 'reason': 'Previously claimed; do not replay'}
    # Lifecycle fence commits before the public launch. A lost process keeps the
    # pool exposure claimed, independent of native handle lifetime.
    try:
        bridge = NativeExecutionBridge(service, db_path, verifier=verifier,
                                       provider_normalization=route.get('provider_normalization'))
        outcome = bridge.run(binding, objective, context=context)
    except BaseException:
        scheduler.mark_unknown_outcome(rid)
        raise
    status = outcome.execution_status
    # Native completion is not independent settlement of auxiliary sends/effects.
    if status == 'SUCCEEDED' and outcome.settlement_status == 'SETTLED':
        scheduler.consume_reservation(rid)
    else:
        # Native FAILED is not independently established no-effect exhaustion.
        scheduler.mark_unknown_outcome(rid)
    return outcome


def unfinished_native_calls(db_path):
    """Read-only exposure report; never rewrites a live owner's reservation."""
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return db.execute("SELECT id,model_id,status FROM quota_reservations "
                          "WHERE status IN ('RESERVED','UNKNOWN_OUTCOME') AND dispatched_at IS NOT NULL").fetchall()
