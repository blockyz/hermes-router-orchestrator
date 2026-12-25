import json
import sqlite3

import pytest

from orchestrator.agentic import Tool
from orchestrator.tests.mock_provider import _json_response
from orchestrator.tests.test_runtime import (
    _task,
    request,
)

pytest_plugins = ["orchestrator.tests.test_runtime"]

CALL = {
    "id": "c1",
    "type": "function",
    "function": {"name": "lookup", "arguments": "{}"},
}


@pytest.mark.parametrize(
    "finish,calls,valid",
    [
        ("tool_calls", [CALL], True),
        ("tool_calls", None, False),
        ("tool_calls", [], False),
        ("stop", [CALL], False),
        ("length", [CALL], False),
        ("tool_calls", [CALL, CALL], False),
        ("tool_calls", [{**CALL, "function": {"arguments": "{}"}}], False),
        ("tool_calls", [{**CALL, "function": {"name": "x", "arguments": "{"}}], False),
        ("tool_calls", [{**CALL, "type": "wrong"}], False),
        ("tool_calls", [None], False),
    ],
)
def test_completed(isolated_db, runtime, mock_server, finish, calls, valid):
    message = {"content": "mock-ok"}
    if calls is not None:
        message["tool_calls"] = calls
    mock_server.scenario = lambda _: _json_response(
        {"choices": [{"finish_reason": finish, "message": message}]}
    )
    with sqlite3.connect(isolated_db) as db:
        db.execute("UPDATE capability_evidence SET tool_calling='VERIFIED'")
    runtime._engine.tools = {"lookup": Tool("lookup", {}, lambda: 0)}
    task = _task("proto")
    task.tools = ["lookup"]
    task.constraints = {"max_iterations": 1}
    row = runtime.execute(request(task))["task_outputs"]["proto"]
    assert ("tools" in row["attempts"][0]) is valid, row
    if not valid:
        assert (
            row["execution_outcome"] != "unknown"
            and row["acceptance_outcome"] != "passed"
        )


@pytest.mark.parametrize(
    "tail",
    [
        {},
        {"id": "changed"},
        {"function": {"arguments": "{"}},
        {"index": 2},
        {"function": {"name": "other"}},
    ],
)
def test_conflicting_delta(runtime, mock_server, isolated_db, tail):
    runtime._engine.underlying_adapter.stream = True
    frames = [
        {"choices": [{"delta": {"tool_calls": [{"index": 0, **delta}]}}]}
        for delta in (CALL, tail)
    ]
    frames.append({"choices": [{"delta": {}, "finish_reason": "tool_calls"}]})
    payload = (
        "".join("data: " + json.dumps(f) + "\n\n" for f in frames) + "data: [DONE]\n\n"
    )
    mock_server.scenario = lambda _: (200, {}, payload.encode())
    with sqlite3.connect(isolated_db) as db:
        db.execute("UPDATE capability_evidence SET tool_calling='VERIFIED'")
    runtime._engine.tools = {"lookup": Tool("lookup", {}, lambda: 0)}
    task = _task("delta")
    task.tools = ["lookup"]
    task.constraints = {"max_iterations": 1}
    row = runtime.execute(request(task))["task_outputs"]["delta"]
    assert ("tools" in row["attempts"][0]) == (not tail)
    assert row["execution_outcome"] != "unknown"
