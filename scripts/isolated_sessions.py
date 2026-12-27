"""Run twice via the bundled Python in the marked isolated gate profile."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

home = Path(os.environ["HERMES_HOME"])
assert (home / "isolated-gate.marker").is_file()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hermes_state import SessionDB

from desktop_router import TOOL, register

ctx = Mock()
register(ctx)
hooks = {c.args[0]: c.args[1] for c in ctx.register_hook.call_args_list}
turn = hooks["pre_llm_call"]
check = hooks["pre_tool_call"]


def allowed(name):
    return check(TOOL, {}, session_id=name, turn_id="turn", tool_call_id="call") is None


db = SessionDB(home / "state.db")
if not db.get_session("managed"):

    def begin(name):
        msg = "/advanced-router-orc work" if name == "managed" else "ordinary"
        db.create_session(name, "cli")
        db.append_message(name, "user", msg)
        turn(msg, name, "turn")
        return allowed(name)

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(begin, ["managed", "new"])) == [True, False]
    assert not allowed("managed")
    turn("/advanced-router-orc work", "managed", "turn")
    db.end_session("managed", "shutdown")
    print("concurrent, new, single use OK")
else:
    db.reopen_session("managed")
    assert db.get_messages("managed")
    assert not allowed("managed") and not allowed("new")
    print("reopened after process exit, activation absent")
from agent.context_compressor import ContextCompressor

messages = [{"role": "user", "content": "work"}]
for i in range(65):
    messages.extend(
        [
            {"role": "assistant", "content": "inspect"},
            {
                "role": "tool",
                "tool_call_id": str(i),
                "name": "read_file",
                "content": "long observation " * 3000,
            },
        ]
    )
turn("/advanced-router-orc repair", "managed", "turn")
compressed, count = ContextCompressor(
    "offline", quiet_mode=True
).prune_tool_results_only(messages, 200000, cold_cache=True)
print("pruning", count, "activation", allowed("managed"), allowed("new"))
