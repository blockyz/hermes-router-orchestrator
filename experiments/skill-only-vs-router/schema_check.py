import json
import sys
from pathlib import Path

from hermes_constants import get_hermes_home

assert get_hermes_home().resolve() == Path.cwd().resolve()
from hermes_cli.plugins import discover_plugins

discover_plugins()
from agent.skill_commands import (
    build_skill_invocation_message,
)
from tools.delegate_task_tool import _build_dynamic_schema_overrides

s = _build_dynamic_schema_overrides()["parameters"]["properties"]["tasks"]["items"][
    "properties"
]
cmd = "/skill-only-orchestrator"
msg = build_skill_invocation_message(cmd, "Return 42")
print(
    json.dumps(
        {
            "fields": {
                k: v.get("enum") for k, v in s.items() if k in ("option", "profile")
            },
            "loaded": bool(
                msg and "Fast path and handoff" in msg and "Return 42" in msg
            ),
            "unknown": build_skill_invocation_message("/ordinary", "hello") is None,
        }
    )
)

from types import SimpleNamespace

from agent.subagents.config import _load_config
from agent.subagents.routes import resolve_task_routes

parent = SimpleNamespace(
    model="sealion coding",
    provider="cli-proxy",
    base_url="http://127.0.0.1:8317/v1",
    api_key=None,
)
if not s.get("option"):
    sys.exit(0)
r, e = resolve_task_routes(
    [{"goal": "test", "option": o} for o in s["option"]["enum"] + ["invalid"]],
    _load_config(),
    parent,
)
print(
    [(a.creds.get("model"), a.creds.get("provider"), bool(a.error)) for a in r], bool(e)
)
