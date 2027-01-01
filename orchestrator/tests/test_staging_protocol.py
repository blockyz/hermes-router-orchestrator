import json
import sqlite3
import time

import pytest

from orchestrator.agentic import Tool
from orchestrator.tests.mock_provider import _json_response
from orchestrator.tests.test_runtime import (
    _task,
    request,
)

pytest_plugins = ["orchestrator.tests.test_runtime"]


@pytest.fixture
def lookup_requirement_evidence(isolated_db, offline_routes, tmp_path, monkeypatch):
    """Bind only the named synthetic tool to this isolated route/profile."""
    from router.requirement_evidence import install_requirement_evidence
    from wp2a_fixture import WP2A_MODEL_ID

    route = "synthetic-tool-route"
    state = json.loads(offline_routes.read_bytes())
    state["routes"] = {WP2A_MODEL_ID: route}
    state_path = tmp_path / "tool-route-state.json"
    state_path.write_text(json.dumps(state))
    monkeypatch.setenv("HERMES_ROUTE_STATE", str(state_path))
    with sqlite3.connect(isolated_db) as db:
        provider, upstream, mode, capability, task_class = db.execute(
            "SELECT c.provider,c.upstream_model_id,e.adapter,e.capability_group,e.task_class "
            "FROM catalog c JOIN capability_evidence e USING(model_id) WHERE c.model_id=?",
            (WP2A_MODEL_ID,),
        ).fetchone()
        assert install_requirement_evidence(
            db, model_id=WP2A_MODEL_ID, provider=provider, upstream_model_id=upstream,
            route=route, adapter=mode, capability_group=capability, task_class=task_class,
            evidence={"source": "synthetic-named-tool-fixture", "state": "VERIFIED",
                      "valid_until": int(time.time()) + 3600, "tools": ["lookup"]},
        )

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
def test_completed(isolated_db, runtime, mock_server, finish, calls, valid, lookup_requirement_evidence):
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
def test_conflicting_delta(runtime, mock_server, isolated_db, tail, lookup_requirement_evidence):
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
