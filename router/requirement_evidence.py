"""Trusted route-bound requirement evidence, separate from scores and permissions.

The installer accepts reviewed inventory, never planner/tool arguments. These
claims qualify capabilities only; they neither grant tools nor repository rights.
"""
import json
import time


def _name(value):
    return (isinstance(value, str) and bool(value) and value == value.strip()
            and value.upper() not in {'UNKNOWN', 'CONFLICTING'})


def install_requirement_evidence(db, *, model_id, provider, upstream_model_id,
                                 route, adapter, capability_group, task_class, evidence):
    """Replace one identity's projection in the caller's transaction; return validity.

    Invalid/missing evidence removes old eligibility. No commit or history edits.
    valid_until is a reviewed evidence freshness boundary, not execution timeout.
    """
    db.execute('''CREATE TABLE IF NOT EXISTS route_requirement_evidence (
        model_id TEXT PRIMARY KEY, provider TEXT NOT NULL,
        upstream_model_id TEXT NOT NULL, route TEXT NOT NULL, adapter TEXT NOT NULL,
        capability_group TEXT NOT NULL, task_class TEXT NOT NULL, evidence TEXT NOT NULL)''')
    db.execute('DELETE FROM route_requirement_evidence WHERE model_id=?', (model_id,))
    if not all(_name(v) for v in (model_id, provider, upstream_model_id, route,
                                  adapter, capability_group, task_class)):
        return False
    if not _valid(evidence):
        return False
    db.execute('INSERT INTO route_requirement_evidence VALUES(?,?,?,?,?,?,?,?)',
               (model_id, provider, upstream_model_id, route, adapter,
                capability_group, task_class, json.dumps(evidence, sort_keys=True)))
    return True


def _valid(evidence):
    return (isinstance(evidence, dict) and _name(evidence.get('source'))
            and evidence.get('state') == 'VERIFIED'
            and type(evidence.get('valid_until')) is int
            and evidence['valid_until'] > time.time()
            and all(evidence.get(k) is None or
                    (type(evidence[k]) is int and evidence[k] > 0)
                    for k in ('context_tokens', 'output_tokens'))
            and isinstance(evidence.get('tools', []), list)
            and all(_name(v) for v in evidence.get('tools', []))
            and (evidence.get('repository_access') is None
                 or type(evidence['repository_access']) is bool))


def load_requirement_evidence(db):
    """Read an optional schema without migrating legacy caller databases."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                      "AND name='route_requirement_evidence'").fetchone():
        return {}
    return {row[0]: row[1:] for row in db.execute(
        'SELECT model_id,provider,upstream_model_id,route,adapter,capability_group,'
        'task_class,evidence FROM route_requirement_evidence')}


def requirement_rejections(candidate, contract, state):
    """Fail closed for explicit requirements unless exact current proof applies."""
    repository = getattr(contract, 'required_repository_access', False)
    context = getattr(contract, 'required_context_tokens', None)
    output = getattr(contract, 'required_output_tokens', None)
    tools = [*getattr(contract, 'tools', []), *getattr(contract, 'required_tools', [])]
    if not repository and context is None and output is None and not tools:
        return []
    evidence = {}
    proof = candidate.requirement_evidence
    if proof:
        provider, upstream, route, adapter, capability, task_class, payload = proof
        try:
            parsed = json.loads(payload)
        except (TypeError, ValueError):
            parsed = None
        if (provider == candidate.provider and upstream == candidate.upstream_model_id
                and _name(route) and route == state.get('routes', {}).get(candidate.model_id)
                and adapter == candidate.execution_mode and capability == candidate.capability_group
                and task_class == contract.task_class and _valid(parsed)):
            evidence = parsed
    reasons = []
    if repository and evidence.get('repository_access') is not True:
        reasons.append('unverified_repository_access')
    for required, key in ((context, 'context_tokens'), (output, 'output_tokens')):
        if required is not None and (type(required) is not int or required < 1
                or evidence.get(key) is None or evidence[key] < required):
            reasons.append('insufficient_' + key + '_evidence')
    if tools and (not all(_name(tool) for tool in tools)
                  or not set(tools).issubset(evidence.get('tools', []))):
        reasons.append('unverified_named_tools')
    return reasons
