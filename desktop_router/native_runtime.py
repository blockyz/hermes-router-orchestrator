"""Native Scheduler bridge: trusted route metadata, no provider calls or retry engine."""
import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict, dataclass
from pathlib import Path

from router.scheduler import TaskContract

from .native_bridge import BridgeOutcome


@dataclass(frozen=True)
class RuntimeOutcome(BridgeOutcome):
    """Managed readiness, separate from unchanged native execution status."""

    managed_ready: bool = False


def execute_native(service, scheduler, bindings, *, db_path, job, parent, objective,
                   task_id=None, capability=None, task_class=None,
                   context=None, verifier=None, settlement_verifier=None,
                   exhaustion_verifier=None, contract=None, attempt_id='native-1'):
    """One native AGENTIC Task; FAILED alone never authorizes another launch.

    ``bindings`` is trusted inventory keyed by Scheduler model identity, never
    supplied in tool JSON. Rates below the Agentic floor stay ineligible. Native
    permissions/tools are inherited; this bridge neither grants nor replaces them.
    ``contract`` is an optional checked Scheduler TaskContract from trusted code,
    not JSON. Its full immutable descriptive snapshot and caller context reach
    the child without becoming native tool/permission parameters. Explicit
    identity/profile arguments must agree. This adapter supports AGENTIC only.
    Evidence callbacks are trusted keyword-only application dependencies; missing
    production Host evidence leaves settlement UNKNOWN and managed_ready false.
    No callback authorizes dispatch: fallback_eligible is review eligibility only.
    Reusing job/task/attempt never authorizes replay, even after capacity is freed.
    """
    from .native import NativeBinding
    from .native_bridge import NativeExecutionBridge

    if contract is None:
        contract = TaskContract(capability=capability or 'ROUTINE_CODING',
                                task_class=task_class or 'coding', task_id=task_id or 'task',
                                parent_request_id=job, objective=objective,
                                allowed_execution_adapters=['AGENTIC'])
    elif not isinstance(contract, TaskContract):
        raise TypeError('Checked Scheduler TaskContract required, not JSON')
    else:
        for supplied, checked in ((task_id, contract.task_id), (capability, contract.capability),
                                  (task_class, contract.task_class)):
            if supplied is not None and supplied != checked:
                raise ValueError('Task identity/profile inconsistent with checked contract')
        if contract.parent_request_id != job or contract.objective != objective:
            raise ValueError('Job/objective inconsistent with checked contract')
        if contract.allowed_execution_adapters != ['AGENTIC']:
            raise ValueError('Native lifecycle requires an explicit AGENTIC-only contract')
    contract = deepcopy(contract)
    task_id = contract.task_id
    # Validate all stable identities before scheduling or any reservation effect.
    NativeBinding(job, task_id, attempt_id, 'pending', 'pending', 'pending', parent)
    for callback in (verifier, settlement_verifier, exhaustion_verifier):
        if callback is not None and not callable(callback):
            raise TypeError('Verifier must be trusted callable, never JSON')
    # A serialized snapshot is immutable and separate from native permission/tool
    # parameters. Preserve caller context even when it already contains key names.
    native_context = json.dumps({'authority': 'DESCRIPTIVE_ONLY_NOT_PERMISSION',
                                 'caller_context': context, 'task_contract': asdict(contract)},
                                ensure_ascii=False, sort_keys=True)
    decision = scheduler.schedule(deepcopy(contract), job, task_id)
    if decision.selected_model is None:
        return {'job': job, 'task': task_id, 'status': 'BLOCKED', 'managed_ready': False,
                'reason': decision.selection_reason, 'acceptance': 'NOT_EVALUATED'}
    route = bindings.get(decision.selected_model)
    from .native_inventory import valid_binding

    if not valid_binding(route):
        return {'job': job, 'task': task_id, 'status': 'BLOCKED', 'managed_ready': False,
                'reason': 'Selected native route lacks reviewed binding/rate enforcement evidence',
                'acceptance': 'NOT_EVALUATED'}
    # Unique immutable native Attempt identity doubles as the reservation key.
    binding = NativeBinding(job, task_id, attempt_id, route['route'], route['provider'],
                            route['model'], parent)
    reservation = scheduler.create_reservation(decision.quota_identity, job,
                                               decision.selected_model,
                                               idempotency_key=binding.correlation)
    rid = reservation['reservation_id']
    if reservation['status'] != 'RESERVED':
        return {'job': job, 'task': task_id, 'status': 'UNKNOWN', 'managed_ready': False,
                'acceptance': 'NOT_EVALUATED', 'reason': 'Attempt retained; do not replay'}
    claim = scheduler.claim_dispatch(rid)
    if claim is None or claim['already_dispatched']:
        return {'job': job, 'task': task_id, 'status': 'UNKNOWN', 'managed_ready': False,
                'acceptance': 'NOT_EVALUATED', 'reason': 'Previously claimed; do not replay'}
    # Lifecycle fence commits before the public launch. A lost process keeps the
    # pool exposure claimed, independent of native handle lifetime.
    try:
        bridge = NativeExecutionBridge(service, db_path, verifier=verifier,
                                       settlement_verifier=settlement_verifier,
                                       exhaustion_verifier=exhaustion_verifier,
                                       provider_normalization=route.get('provider_normalization'))
        outcome = bridge.run(binding, objective, context=native_context)
    except BaseException:
        scheduler.mark_unknown_outcome(rid)
        raise
    status = outcome.execution_status
    # CONSUMED accounts for this definitive native launch, NOT physical request
    # counts or tokens. Settlement evidence covers sends/effects, not their count.
    # Cancellation/interruption alone cannot establish a counted definitive launch.
    if status in {'SUCCEEDED', 'FAILED'} and outcome.settlement_status == 'SETTLED':
        scheduler.consume_reservation(rid)
    else:
        scheduler.mark_unknown_outcome(rid)
    return RuntimeOutcome(**asdict(outcome), managed_ready=(
        status == 'SUCCEEDED' and outcome.acceptance_status == 'VERIFIED'
        and outcome.settlement_status == 'SETTLED'))


def unfinished_native_calls(db_path):
    """Read-only exposure report; never rewrites a live owner's reservation."""
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return db.execute("SELECT id,model_id,status FROM quota_reservations "
                          "WHERE status IN ('RESERVED','UNKNOWN_OUTCOME') AND dispatched_at IS NOT NULL").fetchall()
