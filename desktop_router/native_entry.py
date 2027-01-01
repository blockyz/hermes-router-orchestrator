"""General native entrypoint for the existing explicit Skill tool.

Trusted runtime is provided by the Host, not generated from planner arguments.
No native conversation-loop patch is needed for this path.
"""
import json
from copy import deepcopy
from dataclasses import asdict, is_dataclass

# Descriptions are requirements, never native launch options or permissions.
# Identity, mode, dependencies and recovery remain controlled by the single-task
# Host lane, not by profile JSON. Keep the public schema and validator together.
PROFILE_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': ['capability', 'task_class'],
    'description': 'Descriptive task requirements only; never grants tools, permissions or fallback.',
    'properties': {
        **{key: {'type': 'string', 'minLength': 1} for key in (
            'capability', 'task_class', 'side_effect_scope', 'output_kind', 'risk_level')},
        **{key: {'type': 'string'} for key in ('acceptance_criteria', 'verification')},
        **{key: {'type': 'array', 'items': {'type': 'string', 'minLength': 1}}
           for key in ('tools', 'required_tools')},
        'acceptance_criteria_structured': {'type': 'array', 'items': {'type': 'object'}},
        'expected_artifacts': {'type': 'array', 'items': {'type': ['string', 'object']}},
        'constraints': {'type': 'object'},
        'required_repository_access': {'type': 'boolean'},
        **{key: {'type': 'integer', 'minimum': 1} for key in (
            'context_budget', 'required_context_tokens', 'required_output_tokens')},
    },
}


NATIVE_TASK_SCHEMA = {
    'type': 'object', 'additionalProperties': False, 'required': ['id', 'objective'],
    'properties': {
        'id': {'type': 'string', 'minLength': 1},
        'objective': {'type': 'string', 'minLength': 1},
        'profile': PROFILE_SCHEMA,
        'dependencies': {'type': 'array', 'items': {'type': 'string', 'minLength': 1}},
    },
}


def _checked_profile(profile):
    """Preserve both explicit requirement sources without weakening either."""
    checked = {'capability': 'ROUTINE_CODING', 'task_class': 'coding', **deepcopy(profile)}
    constraints = checked.get('constraints', {})
    for name in ('required_context_tokens', 'required_output_tokens', 'required_repository_access'):
        values = [source[name] for source in (checked, constraints) if name in source]
        for value in values:
            valid = (type(value) is bool if name == 'required_repository_access'
                     else type(value) is int and value > 0)
            if not valid:
                raise ValueError('Invalid explicit fit requirement: ' + name)
        if values:
            checked[name] = max(values)
    if 'context_budget' in checked:
        checked['required_context_tokens'] = max(
            checked['context_budget'], checked.get('required_context_tokens', 0))
    return checked


def native_contract(value):
    """Validate descriptive task requirements; never grants route capability."""
    if isinstance(value, dict) and 'tasks' in value:
        if set(value) != {'native', 'tasks'} or value.get('native') is not True:
            return False
        tasks = value['tasks']
        if not isinstance(tasks, list) or not tasks:
            return False
        seen = set()
        for task in tasks:
            if (not isinstance(task, dict) or set(task) - NATIVE_TASK_SCHEMA['properties'].keys()
                    or not all(isinstance(task.get(k), str) and task[k].strip() == task[k]
                               and bool(task[k]) for k in ('id', 'objective'))
                    or task['id'].upper() == 'UNKNOWN' or task['id'] in seen):
                return False
            dependencies = task.get('dependencies', [])
            if (not isinstance(dependencies, list)
                    or not all(isinstance(d, str) and d in seen for d in dependencies)
                    or len(set(dependencies)) != len(dependencies)):
                return False
            if not native_contract({'native': True, **({'profile': task['profile']}
                                                       if 'profile' in task else {})}):
                return False
            seen.add(task['id'])
        return True
    if (not isinstance(value, dict) or value.get('native') is not True
            or set(value) - {'native', 'profile'}):
        return False
    if 'profile' not in value:
        return True
    profile = value['profile']
    if (not isinstance(profile, dict)
            or not {'capability', 'task_class'} <= set(profile)
            or set(profile) - PROFILE_SCHEMA['properties'].keys()):
        return False
    for key, item in profile.items():
        if key in {'capability', 'task_class', 'side_effect_scope', 'output_kind', 'risk_level'}:
            if (not isinstance(item, str) or not item.strip() or item != item.strip()
                    or item.upper() in {'UNKNOWN', 'CONFLICTING'}):
                return False
        elif key in {'acceptance_criteria', 'verification'}:
            if not isinstance(item, str):
                return False
        elif key in {'tools', 'required_tools'}:
            if not isinstance(item, list) or not all(
                    isinstance(tool, str) and tool.strip() and tool == tool.strip() for tool in item):
                return False
        elif key == 'acceptance_criteria_structured':
            if not isinstance(item, list) or not all(isinstance(c, dict) for c in item):
                return False
        elif key == 'expected_artifacts':
            if not isinstance(item, list) or not all(isinstance(a, (str, dict)) for a in item):
                return False
        elif key == 'constraints':
            if not isinstance(item, dict):
                return False
        elif key == 'required_repository_access':
            if type(item) is not bool:
                return False
        elif (key in {'context_budget', 'required_context_tokens', 'required_output_tokens'}
              and (type(item) is not int or item < 1)):
            return False
    try:
        _checked_profile(profile)
        json.dumps(profile, allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        return False
    return True


def _main_handback(args, session_id, invocation_id, db_path, reports, remaining):
    """Return responsibility descriptively, never launch or grant permission.

    The read-only whole-Job check also fences a different retained Attempt, not
    just the current idempotency key. Missing evidence is diagnostic, not no-send.
    """
    import sqlite3
    from contextlib import closing
    from pathlib import Path

    codes = [r.get('handback_diagnostic') for r in reports
             if r.get('managed_ready') is not True]
    code = (codes[0] if codes else None) or 'PREREQUISITE_UNKNOWN'
    evidence = None
    safe = False
    try:
        with closing(sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)) as db:
            retained = db.execute('SELECT count(*) FROM quota_reservations WHERE run_id=?',
                                  (invocation_id,)).fetchone()[0]
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='native_bridge_attempts'").fetchone():
                for (raw,) in db.execute('SELECT binding FROM native_bridge_attempts'):
                    binding = json.loads(raw)
                    if not isinstance(binding, dict) or not binding.get('job'):
                        raise ValueError('Unattributable native history')
                    if binding['job'] == invocation_id:
                        retained += 1
        safe = retained == 0
        evidence = {'job_reservations_and_attempts': retained, 'native_launch_called': False,
                    'reservation_created': False} if safe and all(
                        r.get('no_dispatch_evidence') is not None for r in reports) else None
        if not safe:
            code = 'RETAINED_ATTEMPT_REQUIRES_RECONCILIATION'
    except (OSError, sqlite3.Error, ValueError, TypeError):
        code = 'NO_DISPATCH_EVIDENCE_UNAVAILABLE'
    ready = (safe and evidence is not None and bool(codes)
             and all(c == 'NO_QUALIFIED_SPECIALIST' for c in codes))
    return {'kind': 'ORIGINAL_SESSION_MAIN_HANDBACK_PROPOSAL',
            'target_session_id': session_id, 'invocation_id': invocation_id,
            'objective': args['task'], 'submitted_contract': deepcopy(args['contract']),
            'remaining_tasks': deepcopy(remaining),
            'accepted_prior_outputs': {r['task_id']: deepcopy(r) for r in reports
                                       if r.get('managed_ready') is True},
            'reason_code': code, 'ready': ready,
            'execution_state': 'REQUIRES_EXISTING_NATIVE_PERMISSIONS' if ready else 'BLOCKED',
            'dispatch_authorized': False, 'fresh_admission_granted': False,
            'replay_authorized': False, 'no_dispatch_evidence': evidence,
            'instruction': 'Return responsibility to this original Main session only. '
                           'This proposal grants no permission or admission; do not launch a '
                           'same-model child, retry, resubmit or replay unresolved work. '
                           'Continue only if ready and existing native permissions independently '
                           'allow the unchanged work; otherwise report the diagnostic.'}


def invoke(service, scheduler, bindings, args, *, db_path, session_id, invocation_id):
    from router.scheduler import TaskContract

    from .native_runtime import execute_native

    contract = args.get('contract')
    if (not native_contract(contract)
            or not isinstance(args.get('task'), str) or not args['task'].strip()
            or not session_id or not invocation_id):
        raise ValueError('Native objective and checked invocation identity required')
    if 'tasks' in contract:
        reports = []
        completed = {}
        handback_remaining = None
        for index, task in enumerate(contract['tasks']):
            dependencies = task.get('dependencies', [])
            if any(completed[d].get('managed_ready') is not True for d in dependencies):
                report = {'task_id': task['id'], 'execution_status': 'BLOCKED',
                          'acceptance_status': 'NOT_EVALUATED', 'managed_ready': False,
                          'settlement_status': 'UNKNOWN',
                          'reason': 'Dependency lacks verified acceptance and settlement'}
            else:
                profile = _checked_profile(task.get('profile', {}))
                checked = TaskContract(**profile, task_id=task['id'], parent_request_id=invocation_id,
                                       objective=task['objective'], dependencies=dependencies,
                                       allowed_execution_adapters=['AGENTIC'])
                try:
                    outcome = execute_native(
                        service, scheduler, bindings, db_path=db_path, job=invocation_id,
                        parent=session_id, objective=task['objective'], contract=checked,
                        context={'parent_objective': args['task'],
                                 'dependency_outputs': {d: completed[d]['summary'] for d in dependencies}})
                    report = asdict(outcome) if is_dataclass(outcome) else dict(outcome)
                except Exception:  # noqa: BLE001 — Preserve prior work; failure cannot prove no send.
                    reports.append({'task_id': task['id'], 'execution_status': 'UNKNOWN',
                                    'managed_ready': False, 'settlement_status': 'UNKNOWN',
                                    'acceptance_status': 'NOT_EVALUATED',
                                    'reason': 'Native execution unavailable; do not replay'})
                    break
                report['task_id'] = task['id']
            completed[task['id']] = report
            reports.append(report)
            if report.get('handback_diagnostic'):
                handback_remaining = [
                    {'id': pending['id'], 'objective': pending['objective'],
                     'requirements': (asdict(checked) if pending['id'] == task['id']
                                      else deepcopy(pending)),
                     'dependency_outputs': {d: completed[d]['summary']
                                            for d in pending.get('dependencies', [])
                                            if d in completed and completed[d].get('managed_ready') is True}}
                    for pending in contract['tasks'][index:]]
                break  # Return responsibility, never launch a new child for Main.
        result = {'tasks': reports, 'execution_status': 'SUCCEEDED' if all(
                    r.get('execution_status') == 'SUCCEEDED' for r in reports) else 'INCOMPLETE',
                'acceptance_status': 'VERIFIED' if all(r.get('managed_ready') is True for r in reports)
                                     else 'UNVERIFIED',
                'settlement_status': 'SETTLED' if all(r.get('settlement_status') == 'SETTLED'
                                                     for r in reports) else 'UNKNOWN',
                'managed_ready': all(r.get('managed_ready') is True for r in reports)}
        if handback_remaining is not None:
            result['main_handback'] = _main_handback(
                args, session_id, invocation_id, db_path, reports, handback_remaining)
        return result
    # Only explicit context values qualify fit; dataclass defaults remain estimates.
    profile = _checked_profile(contract.get('profile', {}))
    checked = TaskContract(**profile, task_id='task', parent_request_id=invocation_id,
                           objective=args['task'], allowed_execution_adapters=['AGENTIC'])
    result = execute_native(service, scheduler, bindings, db_path=db_path,
                            job=invocation_id, parent=session_id, objective=args['task'],
                            contract=checked)
    report = asdict(result) if is_dataclass(result) else result
    if isinstance(report, dict) and report.get('managed_ready') is not True:
        report['main_handback'] = _main_handback(
            args, session_id, invocation_id, db_path, [report],
            [{'id': 'task', 'objective': args['task'], 'requirements': asdict(checked)}])
    return report
