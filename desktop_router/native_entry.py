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


def native_contract(value):
    """Validate descriptive task requirements; never grants route capability."""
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
        json.dumps(profile, allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        return False
    return True


def invoke(service, scheduler, bindings, args, *, db_path, session_id, invocation_id):
    from router.scheduler import TaskContract

    from .native_runtime import execute_native

    contract = args.get('contract')
    if (not native_contract(contract)
            or not isinstance(args.get('task'), str) or not args['task'].strip()
            or not session_id or not invocation_id):
        raise ValueError('Native objective and checked invocation identity required')
    profile = {'capability': 'ROUTINE_CODING', 'task_class': 'coding',
               **deepcopy(contract.get('profile', {}))}
    # Only an explicit context request is a fit requirement. The historical
    # TaskContract context_budget default is not proof or a generation ceiling.
    if 'context_budget' in profile:
        profile['required_context_tokens'] = max(
            profile['context_budget'], profile.get('required_context_tokens', 0))
    checked = TaskContract(**profile, task_id='task', parent_request_id=invocation_id,
                           objective=args['task'], allowed_execution_adapters=['AGENTIC'])
    result = execute_native(service, scheduler, bindings, db_path=db_path,
                            job=invocation_id, parent=session_id, objective=args['task'],
                            contract=checked)
    report = asdict(result) if is_dataclass(result) else result
    return report
