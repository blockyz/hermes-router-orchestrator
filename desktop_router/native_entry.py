"""General native entrypoint for the existing explicit Skill tool.

Trusted runtime is provided by the Host, not generated from planner arguments.
No native conversation-loop patch is needed for this path.
"""
from dataclasses import asdict, is_dataclass


def invoke(service, scheduler, bindings, args, *, db_path, session_id, invocation_id):
    from .native_runtime import execute_native

    contract = args.get('contract')
    if (not isinstance(contract, dict) or set(contract) != {'native'}
            or contract['native'] is not True
            or not isinstance(args.get('task'), str) or not args['task'].strip()
            or not session_id or not invocation_id):
        raise ValueError('Native objective and checked invocation identity required')
    result = execute_native(service, scheduler, bindings, db_path=db_path,
                            job=invocation_id, parent=session_id, objective=args['task'])
    report = asdict(result) if is_dataclass(result) else result
    return report
