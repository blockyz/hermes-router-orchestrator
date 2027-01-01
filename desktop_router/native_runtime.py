"""Native Scheduler bridge: trusted route metadata, no provider calls or retry engine."""
import hashlib
import json
import sqlite3
from contextlib import closing
from copy import copy, deepcopy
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
                   exhaustion_verifier=None, contract=None, attempt_id='native-1',
                   predecessor_correlation=None, attempt_reason='INITIAL'):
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
    pending = NativeBinding(job, task_id, attempt_id, 'pending', 'pending', 'pending', parent)
    for callback in (verifier, settlement_verifier, exhaustion_verifier):
        if callback is not None and not callable(callback):
            raise TypeError('Verifier must be trusted callable, never JSON')
    # A serialized snapshot is immutable and separate from native permission/tool
    # parameters. Preserve caller context even when it already contains key names.
    native_context = json.dumps({'authority': 'DESCRIPTIVE_ONLY_NOT_PERMISSION',
                                 'caller_context': context, 'task_contract': asdict(contract)},
                                ensure_ascii=False, sort_keys=True)
    # Attempt identity precedes route selection: inventory drift must not bind
    # a retained logical attempt to today's candidate or resume its fallback.
    retained = {'job': job, 'task': task_id, 'status': 'UNKNOWN', 'managed_ready': False,
                'acceptance': 'NOT_EVALUATED', 'reason': 'Attempt retained; do not replay'}
    if scheduler.get_reservation_by_idempotency_key(pending.correlation) is not None:
        return retained
    decision = scheduler.schedule(deepcopy(contract), job, task_id)
    if decision.selected_model is None:
        # A proposal is not Specialist retry exhaustion, admission or permission.
        # Classify only reasons independently exposed by the existing Scheduler;
        # capacity and unknown diagnostics must never become exhaustion claims.
        qualification_reasons = {'insufficient_evidence', 'unavailable_or_incompatible',
                                 'incompatible_execution_mode', 'unverified_tool_route',
                                 'unsupported_task_category'}
        # Retained rows outside the current checked inventory are history, not
        # unresolved prerequisites of this request. Keep their ledger untouched.
        candidates = [candidate for candidate in decision.candidates
                      if candidate.get('model_id') in bindings]
        reasons = {reason for candidate in candidates
                   for reason in candidate.get('rejection_reasons', [])}
        no_candidate = (not candidates or (
            bool(reasons) and all(candidate.get('rejection_reasons')
                                  for candidate in candidates)
            and reasons <= qualification_reasons))
        code = ('UNSUPPORTED_NATIVE_BINDINGS' if not bindings else
                'CAPACITY_UNAVAILABLE' if 'internal_capacity_exceeded' in reasons else
                'NO_QUALIFIED_SPECIALIST' if no_candidate else 'SCHEDULER_PREREQUISITE_UNKNOWN')
        return {'job': job, 'task': task_id, 'status': 'BLOCKED', 'managed_ready': False,
                'reason': decision.selection_reason, 'acceptance': 'NOT_EVALUATED',
                'handback_diagnostic': code,
                'no_dispatch_evidence': {'native_launch_called': False,
                                         'reservation_created': False,
                                         'scheduler_selected_model': None}}
    route = bindings.get(decision.selected_model)
    from .native_inventory import valid_binding

    selected = next(c for c in decision.candidates
                    if c['model_id'] == decision.selected_model
                    and c['provider'] == decision.provider
                    and c['quota_identity'] == decision.quota_identity
                    and c['execution_mode'] == decision.execution_mode
                    and c['capability_group'] == decision.capability_group)
    proof = selected.get('requirement_evidence')
    if (not valid_binding(route) or route['provider'] != decision.provider
            or route['model'] != selected.get('upstream_model_id')
            or (proof is not None and route['route'] != proof[2])):
        return {'job': job, 'task': task_id, 'status': 'BLOCKED', 'managed_ready': False,
                'reason': 'Selected native route lacks reviewed binding/rate enforcement evidence',
                'handback_diagnostic': ('UNSUPPORTED_NATIVE_BINDINGS' if not bindings
                                        else 'UNSUPPORTED_NATIVE_BINDING'),
                'acceptance': 'NOT_EVALUATED'}
    # Unique immutable native Attempt identity doubles as the reservation key.
    binding = NativeBinding(job, task_id, attempt_id, route['route'], route['provider'],
                            route['model'], parent)
    from router.scheduler import IdempotencyConflictError

    try:
        reservation = scheduler.create_reservation(decision.quota_identity, job,
                                                   decision.selected_model,
                                                   idempotency_key=binding.correlation)
    except IdempotencyConflictError:
        # Another executor may reserve the same Attempt after the preflight
        # lookup. Preserve its identity; never select or launch a substitute.
        if scheduler.get_reservation_by_idempotency_key(pending.correlation) is None:
            raise
        return retained
    rid = reservation['reservation_id']
    if reservation['status'] != 'RESERVED':
        return {'job': job, 'task': task_id, 'status': 'UNKNOWN', 'managed_ready': False,
                'acceptance': 'NOT_EVALUATED', 'reason': 'Attempt retained; do not replay'}
    claim = scheduler.claim_dispatch(rid, contract=deepcopy(contract), selected_candidate=selected)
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
        contract_hash = hashlib.sha256(json.dumps(
            asdict(contract), ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        outcome = bridge.run(binding, objective, context=native_context,
                             task_contract_hash=contract_hash,
                             predecessor_correlation=predecessor_correlation,
                             attempt_reason=attempt_reason)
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


def execute_native_recovery(service, scheduler, bindings, *, contract, main_model=None,
                            allow_main=False, attempt_id='native-1', **kwargs):
    """Scheduler fallback after settled native exhaustion or trusted content rejection.

    Trusted application entry, not a public JSON permission. Production has no
    authoritative receipt producer yet; absent callbacks therefore stop after
    one native lifecycle. This loop never retries a route, infers exhaustion or
    alters native retry settings. Transport-failed pools are conservatively excluded;
    content rejection excludes only its producing route.
    A shallow Scheduler copy retains its live state provider without mutating
    the caller's policy. Historical eligibility never authorizes restart replay.
    """
    if not isinstance(contract, TaskContract):
        raise TypeError('Checked Scheduler TaskContract required, not JSON')
    if type(allow_main) is not bool:
        raise TypeError('Main fallback requires trusted boolean permission')
    checked = deepcopy(contract)
    if main_model is None:
        main_model = scheduler.main_model
    elif scheduler.main_model is not None and main_model != scheduler.main_model:
        raise ValueError('Session Main identity cannot be reassigned')
    if allow_main and (not isinstance(main_model, str) or not main_model.strip()
                       or main_model.strip().upper() in {'UNKNOWN', 'CONFLICTING'}):
        raise ValueError('Main permission requires resolved session Main identity')
    routing = copy(scheduler)
    routing.rejected_pools = set(scheduler.rejected_pools)
    routing._created = set()
    routing.main_model = main_model
    inventory = tuple(scheduler.inventory_order) or tuple(bindings)
    routing.inventory_order = tuple(m for m in inventory
                                    if m != main_model or allow_main)
    # Empty means unrestricted to Scheduler; retain an explicit closed set.
    if scheduler.excluded:
        routing.rejected_pools.add(scheduler.excluded[1])
        routing.inventory_order = tuple(m for m in routing.inventory_order
                                        if m != scheduler.excluded[0])
    if not routing.inventory_order:
        routing.inventory_order = ('__no_authorized_native_candidate__',)
    number = 0
    predecessor = None
    reason = 'INITIAL'
    while True:
        current_attempt = attempt_id if number == 0 else f'{attempt_id}/fallback-{number}'
        outcome = execute_native(service, routing, bindings, contract=deepcopy(checked),
                                 attempt_id=current_attempt, predecessor_correlation=predecessor,
                                 attempt_reason=reason, **kwargs)
        if (checked.fallback_policy != 'exhaust' or not isinstance(outcome, RuntimeOutcome)
                or outcome.settlement_status != 'SETTLED'):
            return outcome
        # A trusted semantic rejection is definitive without exhausting native
        # transport retries. Settlement is still mandatory for safe re-execution.
        rejected = (outcome.execution_status == 'SUCCEEDED'
                    and outcome.acceptance_status == 'REJECTED')
        exhausted = (outcome.execution_status == 'FAILED'
                     and outcome.exhaustion_status == 'CONFIRMED'
                     and outcome.fallback_eligible is True)
        if not (rejected or exhausted):
            return outcome
        # Recover the exact admitted identity from durable intent, never model
        # output or mutable native metadata. The result alone grants nothing.
        from .native import NativeBinding
        from .native_bridge import read_native_history

        correlation = NativeBinding(kwargs['job'], checked.task_id, current_attempt,
                                    'pending', 'pending', 'pending', kwargs['parent']).correlation
        record = next(row for row in read_native_history(kwargs['db_path'])
                      if row['correlation'] == correlation)
        if (record['state'] != outcome.execution_status or record['settlement_status'] != 'SETTLED'
                or record['acceptance_status'] != outcome.acceptance_status
                or record['exhaustion_status'] != outcome.exhaustion_status
                or record['settlement_evidence_hash'] != outcome.settlement_evidence_hash) or (
                record['exhaustion_evidence_hash'] != outcome.exhaustion_evidence_hash):
            return outcome
        with closing(sqlite3.connect(kwargs['db_path'])) as db:
            failed = db.execute('SELECT model_id,quota_identity,status FROM quota_reservations '
                                'WHERE idempotency_key=? AND run_id=?',
                                (correlation, kwargs['job'])).fetchone()
        if failed is None or failed[2] != 'CONSUMED':
            return outcome
        if failed[0] == main_model:
            return outcome  # Main is final; never recurse.
        # Rejected content does not establish a provider/shared-pool failure.
        # Exclude the producing route only; genuine native failures retain the
        # conservative pool exclusion until typed failure classification exists.
        if not rejected:
            routing.rejected_pools.add(failed[1])
        remaining = tuple(m for m in routing.inventory_order if m != failed[0])
        routing.inventory_order = remaining or ('__no_authorized_native_candidate__',)
        routing.excluded = None if rejected else (failed[0], failed[1])
        predecessor = correlation
        reason = 'CONTENT_REJECTED' if rejected else 'NATIVE_EXHAUSTED'
        number += 1


def unfinished_native_calls(db_path):
    """Read-only exposure report; never rewrites a live owner's reservation."""
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return db.execute("SELECT id,model_id,status FROM quota_reservations "
                          "WHERE status IN ('RESERVED','UNKNOWN_OUTCOME') AND dispatched_at IS NOT NULL").fetchall()
