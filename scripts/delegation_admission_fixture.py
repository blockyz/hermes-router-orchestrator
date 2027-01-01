"""Test-only typed middleware; isolated homes, synthetic models only.

Not a Scheduler grant or production admission implementation. Records the
supported pre-send boundary and optionally denies B to prove containment.
"""
import json
import os
from pathlib import Path
from threading import Lock

from hermes_sdk import Plugin
from hermes_sdk.middleware import llm_execution

plugin = Plugin()
_lock = Lock()


@plugin.middleware(llm_execution)
def admission_probe(ctx, event, next_call):
    if event.model not in {'model-a', 'model-b'}:
        return next_call()
    denied = event.model == 'model-b' and os.environ.get('FIXTURE_DENY_B') == '1'
    record = {'model': event.model, 'provider': event.provider,
              'session_id': str(event.session_id), 'task_id': str(event.task_id),
              'request_id': str(event.api_request_id), 'base_url': event.base_url,
              'denied': denied}
    with _lock, (Path(os.environ['HERMES_HOME']).parent / 'middleware.jsonl').open(
            'a', encoding='utf-8') as stream:
        stream.write(json.dumps(record) + '\n')
    if denied:
        raise PermissionError('CONTROLLED_ADMISSION_DENIED_B')
    return next_call()
