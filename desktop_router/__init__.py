"""Desktop opt-in guard. Neither observer routes, edits nor blocks chat turns."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Lock
from time import monotonic

TOOL = 'advanced_router_run'
COMMAND = '/advanced-router-orc'
KEY = 'HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY'
BASE = 'http://127.0.0.1:8317/v1'
FIELDS = {
    'root': {'type': 'string'}, 'allowed': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1, 'maxItems': 2},
    'prohibited': {'enum': ['all other paths']}, 'command': {'enum': ['python-cases']},
    'function': {'type': 'string'}, 'cases': {'type': 'array', 'items': {'type': 'array', 'minItems': 2, 'maxItems': 2}, 'minItems': 1, 'maxItems': 32},
    'constraints': {'enum': ['pure integer function']}, 'evidence': {'enum': ['changes and tests']},
}
SCHEMA = {
    'name': TOOL,
    'description': 'Only for explicit /advanced-router-orc. Text or disposable Python workspace.',
    'parameters': {'type': 'object', 'additionalProperties': False,
                   'required': ['task', 'contract'], 'properties': {
                       'task': {'type': 'string'},
                       'contract': {'oneOf': [
                           {'type': 'object', 'additionalProperties': False, 'required': ['expected'],
                            'properties': {'expected': {'type': 'string'}}},
                           {'type': 'object', 'additionalProperties': False, 'required': list(FIELDS),
                            'properties': FIELDS}]}}}}



def register(ctx):
    pending = {}
    checked = {}
    lock = Lock()

    def observe(user_message, session_id, turn_id, parent_session_id='', **kw):
        if not session_id or not turn_id or parent_session_id or not isinstance(user_message, str):
            return
        text = user_message.strip()
        if text.startswith('[IMPORTANT: The user has invoked the "advanced-router-orc" skill,'):
            from session_rules.turns import describe_skill_invocation
            text = describe_skill_invocation(text, separator=' ') or ''
        with lock:
            checked.pop(session_id, None)
            previous, expiry = pending.pop(session_id, (None, 0))
            if text == COMMAND:
                pending[session_id] = ('waiting', monotonic() + 300)
            elif text.startswith(COMMAND + ' ') or (
                    previous == 'waiting' and expiry > monotonic() and text and not text.startswith('/')):
                pending[session_id] = (turn_id, monotonic() + 300)

    def check(tool_name, args, session_id='', turn_id='', tool_call_id='', **kw):
        if tool_name != TOOL:
            return
        with lock:
            active, expiry = pending.pop(session_id, (None, 0))
            if not tool_call_id or not turn_id or active != turn_id or expiry <= monotonic():
                return {'action': 'block', 'message': 'Explicit /advanced-router-orc required'}
            checked[session_id] = (tool_call_id, json.dumps(args, sort_keys=True), expiry)

    def handle(args, session_id='', **kw):
        from approval.context import current_tool_call_id
        with lock:
            claim = checked.pop(session_id, None)
        if not claim or claim[0] != current_tool_call_id() or claim[1] != json.dumps(
                args, sort_keys=True) or claim[2] <= monotonic() or kw.get('turn_origin'):
            return json.dumps({'error': 'No checked invocation'})
        try:
            return launch(args)
        except Exception as exc:
            return json.dumps({'error': type(exc).__name__, 'outcome': 'UNKNOWN; do not replay'})

    ctx.register_hook('pre_llm_call', observe)
    ctx.register_hook('pre_tool_call', check)
    ctx.register_tool(name=TOOL, toolset='advanced_router', schema=SCHEMA, handler=handle,
                      strict_args=True, default_platforms=['desktop', 'cli', 'gui'])


def launch(args):
    from hermes_cli.config import load_config, get_env_value
    from hermes_constants import get_hermes_home
    home = get_hermes_home().resolve()
    model = load_config()['model']
    if (model.get('base_url') != BASE or model.get('provider') != 'cli-proxy'
            or model.get('key_env') != KEY or not get_env_value(KEY)):
        return json.dumps({'error': 'Configured local proxy unavailable'})
    state = home / 'advanced-router-runtime'
    state.mkdir(exist_ok=True)
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR') if k in os.environ}
    env[KEY] = get_env_value(KEY)
    env['HERMES_HOME'] = str(home)
    env['HERMES_ROUTER_DB'] = str(state / 'router.db')
    worker = Path(__file__).with_name('worker.py')
    with tempfile.TemporaryDirectory(dir=state) as work:
        proc = subprocess.run([sys.executable, '-IB', str(worker)], cwd=work, env=env,
                              input=json.dumps(args), text=True, capture_output=True, timeout=130)
        if proc.returncode:
            return json.dumps({'error': 'Worker failed; dispatch UNKNOWN; do not replay'})
        return json.dumps(json.loads(proc.stdout), allow_nan=False)
