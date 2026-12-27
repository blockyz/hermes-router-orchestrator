"""Offline Hermes registry probe; requires a marked throwaway profile."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import Mock, patch

home = Path(os.environ["HERMES_HOME"])
if not (home / "isolated-gate.marker").is_file():
    raise SystemExit("isolated profile required")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.skill_commands import build_skill_invocation_message
from approval.context import set_current_observability_context
from tools.registry import ToolRegistry

import desktop_router as plugin

registry = ToolRegistry()
args = {"task": "managed", "contract": {"expected": "ok"}}
ordinary = Mock(return_value="ordinary result")
registry.register(
    "ordinary_control",
    "offline",
    {"parameters": {"type": "object", "properties": {}}},
    ordinary,
)
message = build_skill_invocation_message("/advanced-router-orc", "managed")
assert message and "advanced_router_run" in message


def call():
    return registry.dispatch(plugin.TOOL, args, session_id="managed")


with (
    patch.object(plugin, "launch", return_value='{"status":"controlled"}') as launch,
    patch(
        "http.client.HTTPConnection.request",
        side_effect=AssertionError("network prohibited"),
    ) as network,
):
    assert "Unknown tool" in str(call())
    ctx = Mock()
    ctx.register_tool = registry.register
    plugin.register(ctx)
    hooks = {c.args[0]: c.args[1] for c in ctx.register_hook.call_args_list}
    ids = {"turn_id": "turn", "tool_call_id": "call", "session_id": "managed"}

    def managed():
        set_current_observability_context(**ids)
        hooks["pre_llm_call"](message, **ids)
        # Even when pre-tool enforcement is skipped, handler must refuse.
        assert "No checked invocation" in str(call())
        assert hooks["pre_tool_call"](plugin.TOOL, args, **ids) is None
        barrier.wait(10)
        assert "controlled" in str(call())
        assert "No checked invocation" in str(call())

    def normal():
        hooks["pre_llm_call"]("normal", "ordinary", "turn")
        barrier.wait(10)
        assert "ordinary result" in str(
            registry.dispatch("ordinary_control", {}, session_id="ordinary")
        )
        assert "No checked invocation" in str(
            registry.dispatch(plugin.TOOL, args, session_id="ordinary")
        )

    barrier = Barrier(2)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda fn: fn(), [managed, normal]))
    registry.deregister(plugin.TOOL)
    assert "Unknown tool" in str(call())
    network.assert_not_called()
    launch.assert_called_once()
    ordinary.assert_called_once()
    print("missing/disabled: unknown tool; concurrent managed=1 ordinary=1; network=0")
