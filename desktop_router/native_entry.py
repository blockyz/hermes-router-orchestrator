"""General native entrypoint for the existing explicit Skill tool.

Trusted runtime is provided by the Host, not generated from planner arguments.
No native conversation-loop patch is needed for this path.
"""
from dataclasses import asdict, is_dataclass


def native_contract(value):
    """Validate descriptive task requirements; never grants route capability."""
    if (not isinstance(value, dict) or value.get('native') is not True
            or set(value) - {'native', 'profile'}):
        return False
    if 'profile' not in value:
        return True
    profile = value['profile']
    return (isinstance(profile, dict) and set(profile) == {'capability', 'task_class'}
            and all(isinstance(v, str) and v.strip() and v == v.strip()
                    and v.upper() not in {'UNKNOWN', 'CONFLICTING'} for v in profile.values()))


def invoke(service, scheduler, bindings, args, *, db_path, session_id, invocation_id):
    from .native_runtime import execute_native

    contract = args.get('contract')
    if (not native_contract(contract)
            or not isinstance(args.get('task'), str) or not args['task'].strip()
            or not session_id or not invocation_id):
        raise ValueError('Native objective and checked invocation identity required')
    result = execute_native(service, scheduler, bindings, db_path=db_path,
                            job=invocation_id, parent=session_id, objective=args['task'],
                            **contract.get('profile', {}))
    report = asdict(result) if is_dataclass(result) else result
    return report
