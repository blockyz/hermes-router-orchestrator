"""Run only in an empty throwaway HERMES_HOME, with bundled interpreter."""

import os
from pathlib import Path
from types import SimpleNamespace as NS

home = Path(os.environ["HERMES_HOME"])
assert (home / "isolated-gate.marker").is_file()
from agent.subagents.routes import _with_inherited_fallback
from hermes_cli import middleware as m
from hermes_cli import plugins
from hermes_sdk import API_VERSION
from hermes_sdk.middleware import BlockRequest, llm_request
from plugins.delegation.default import DefaultDelegationProvider

cfg = {"model": "controlled", "provider": "offline", "fallback_providers": []}
route = DefaultDelegationProvider().route_task({}, cfg)
assert (
    route == cfg
    and _with_inherited_fallback(route, {"fallback_providers": ["ordinary"]}) == cfg
)
print(API_VERSION, route)
manager = plugins._delivery_manager()
activation = NS(ctx=NS(plugin_id="gate"), session=lambda sid: None, services=None)


def gate(ctx, event):
    if event.session_id == "deny":
        return BlockRequest("denied")
    if event.session_id == "broken":
        raise RuntimeError("authorization unavailable")


def check(sid):
    try:
        m.apply_llm_request_middleware(
            {"messages": []}, session_id=sid, model="controlled", provider="offline"
        )
    except (m.RequestBlocked, m.SdkMiddlewareError) as exc:
        return type(exc).__name__
    return "would forward"


print("absent", check("deny"))
manager._middleware["llm_request"] = [
    m.SdkMiddleware(
        "llm_request", m._handler(activation, NS(target=llm_request, callback=gate))
    ).owned_by("gate", None)
]
print("registered", [(s, check(s)) for s in ["deny", "broken", "ordinary"]])
manager._middleware["llm_request"] = []
print("disabled", check("deny"))
from agent.skill_commands import (
    build_skill_invocation_message,
    resolve_skill_command_key,
)

for name in ["model-intelligence", "advanced-router-orc"]:
    key = resolve_skill_command_key(name, interactive=True)
    message = build_skill_invocation_message(key, "inventory")
    assert name in message and "inventory" in message
    print(key, "expanded", len(message))
    if name == "model-intelligence":
        import json
        import subprocess
        import sys

        assert "worker.py" in message
        result = subprocess.check_output(
            [sys.executable, "-IB", str(home / "skills" / name / "worker.py")],
            input=b'{"inventory":true}',
        )
        assert "pending" in json.loads(result)
        print("bridge inventory OK")
