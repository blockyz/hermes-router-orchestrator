"""Disposable CLI-only fixture exercising the installed public ctx.llm facade.

No replacement completion, private auxiliary call, retry, or agent engine.
"""
import dataclasses
import json
import os
import socket
from pathlib import Path

MARKER = 'BOUNDED_ROUTE_PROBE_20270101'
TOOL = 'bounded_llm_probe'


def register(ctx):
    def invoke(args, **kwargs):
        home = Path(os.environ['HERMES_HOME']).resolve()
        if (not getattr(socket, '_offline_cli_guard', False)
                or home.parent.parent.name != 'verification'
                or not home.parent.name.startswith('bounded-experiment-')):
            raise PermissionError('BOUNDED_FIXTURE_REQUIRES_CONTAINED_HOME')
        evidence = home.parent / 'facade.json'
        record = {'requested_provider': 'custom', 'requested_model': 'model-a',
                  'marker': MARKER, 'pid': os.getpid(), 'guard_installed': True}
        evidence.write_text(json.dumps(record, indent=2), encoding='utf-8')
        try:
            result = ctx.llm.complete(
                [{'role': 'user', 'content': MARKER + ': return bounded route identity.'}],
                provider='custom', model='model-a', purpose='controlled same-route isolation probe')
            record['result'] = dataclasses.asdict(result)
        except Exception as exc:
            record['error'] = {'type': type(exc).__name__, 'message': str(exc)}
            evidence.write_text(json.dumps(record, indent=2), encoding='utf-8')
            raise
        evidence.write_text(json.dumps(record, indent=2), encoding='utf-8')
        return json.dumps(record)

    ctx.register_tool(name=TOOL, toolset='bounded_fixture', schema={
        'name': TOOL, 'description': 'Controlled native bounded completion isolation probe.',
        'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}},
        handler=invoke)
