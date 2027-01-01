import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import Artifact
from orchestrator.runtime import RequestRuntime
from orchestrator.tests.test_runtime import _task, request, reservations
from wp2a_fixture import WP2A_GRANT_ID, WP2A_MODEL_ID, WP2A_RUN_ID, insert_model

pytest_plugins = ["orchestrator.tests.test_runtime"]


@pytest.fixture
def double_requirement_evidence(isolated_db, offline_routes, tmp_path, monkeypatch):
    """Bind only the named synthetic tool to this isolated route/profile."""
    from router.requirement_evidence import install_requirement_evidence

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
                      "valid_until": int(time.time()) + 3600, "tools": ["double"]},
        )


def make(db, server, **kwargs):
    adapter = CliProxyApiAdapter(base_url=server.base_url, api_key="synthetic",
                                 model_id=WP2A_MODEL_ID, timeout_s=2)
    return RequestRuntime(db_path=db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
                          adapter=adapter, **kwargs)


def sql(db, statement):
    with sqlite3.connect(db) as con:
        return con.execute(statement).fetchall()


@pytest.mark.parametrize("violation", ["calls", "available", "tools", "criteria", "capacity"])
def test_denied(isolated_db, mock_server, violation):
    task = _task(violation)
    if violation == "calls":
        sql(isolated_db, "UPDATE grants SET max_calls=0")
    if violation == "available":
        sql(isolated_db, "UPDATE catalog SET availability='UNAVAILABLE'")
    if violation == "tools":
        task.tools = ["missing"]
    if violation == "criteria":
        task.acceptance_criteria = []
    if violation == "capacity":
        sql(isolated_db, """CREATE TRIGGER no_capacity BEFORE INSERT ON quota_reservations
                         BEGIN SELECT RAISE(ABORT, 'capacity unavailable'); END""")
    result = make(isolated_db, mock_server).execute(request(task))
    assert result["status"] == "FAILED"
    assert not mock_server.request_log
    assert all(state == "RELEASED" for _, state in reservations(isolated_db))


def test_duplicate(isolated_db, mock_server):
    def run(_):
        return make(isolated_db, mock_server).execute(request(_task("duplicate")))["status"]
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(run, range(2))) == ["FAILED", "SUCCEEDED"]
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]

@pytest.mark.parametrize("case", ["ok", "bad-arg", "unknown", "limit", "revoked", "cancel", "error", "repeat", "no-evidence"])
def test_tools(case, isolated_db, mock_server, double_requirement_evidence):
    from orchestrator.agentic import Tool
    from orchestrator.tests.mock_provider import _json_response

    events = []
    if case != "no-evidence":
        sql(isolated_db, "UPDATE capability_evidence SET tool_calling='VERIFIED'")
    task = _task("tool-" + case)
    task.tools = ["double"]
    task.constraints = {"max_iterations": 1 if case == "limit" else 3}

    def double(n):
        events.append(n)
        if case == "cancel":
            rt.cancel()
        if case == "error":
            raise ValueError("internal")
        return n * 2

    def respond(body):
        i = len(mock_server.request_log)
        if i == 3:
            return mock_server.scenario_success(body)
        if case == "revoked":
            sql(isolated_db, "UPDATE grants SET status='revoked'")
        call = {"id": "same" if case == "repeat" else str(i), "type": "function",
                "function": {"name": "other" if case == "unknown" else "double",
                             "arguments": json.dumps({"n": True if case == "bad-arg" else i})}}
        return _json_response({"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}],
                               "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3}})

    mock_server.scenario = respond
    rt = make(isolated_db, mock_server, tools={"double": Tool("Double", {"n": "integer"}, double)})
    result = rt.execute(request(task))
    output = result["task_outputs"][task.task_id]
    assert len(reservations(isolated_db)) == len(mock_server.request_log)
    assert all(s == "CONSUMED" for _, s in reservations(isolated_db))
    if case == "ok":
        assert result["status"] == "SUCCEEDED" and events == [1, 2]
        assert len(output["attempts"]) == 3
        last = mock_server.request_log[-1]["body"]
        assert last["tools"][0]["function"]["parameters"]["properties"]["n"] == {"type": "integer"}
        assert [(m["tool_call_id"], m["content"]) for m in last["messages"] if m["role"] == "tool"] == [("1", "2"), ("2", "4")]
        assert result["usage"]["total_tokens"] == 21
        assert sql(isolated_db, "SELECT calls_used FROM grants") == [(5,)]
    else:
        assert result["status"] == ("CANCELLED" if case == "cancel" else "FAILED")
        assert events == ([1] if case in ("cancel", "error", "repeat") else [])
        assert len(mock_server.request_log) == (0 if case == "no-evidence" else 2 if case == "repeat" else 1)


def test_artifact_flow(isolated_db, mock_server):
    a, b, c = _task("producer"), _task("consumer"), _task("independent")
    b.dependencies = [a.task_id]
    a.expected_artifacts = [Artifact("source", "file.txt")]
    c.acceptance_criteria[0].expected_result = "no"
    result = make(isolated_db, mock_server).execute(request(b, a, c))
    assert result["status"] == "PARTIALLY_SUCCEEDED"
    artifact = result["artifacts"]["source"]
    assert artifact["producer"] == "producer" and artifact["content"] == "mock-ok"
    assert artifact["reservation_id"] == result["task_outputs"]["producer"]["reservation_id"]
    bodies = [r["body"] for r in mock_server.request_log]
    assert json.loads(bodies[-1]["messages"][1]["content"])["inputs"] == [artifact]
    assert len(bodies[0]["messages"]) == 1


def test_host(isolated_db, mock_server):
    from orchestrator.host import register
    tools = {}

    class Registry:
        def register(self, **entry):
            tools[entry["name"]] = entry["handler"]

    rt = make(isolated_db, mock_server)
    register(Registry(), lambda key: (rt, request(_task("host"))) if key == "approved" else None)
    handler = tools["run_approved_request"]
    assert "error" in json.loads(handler({"request_id": "other"}))
    assert not mock_server.request_log
    assert json.loads(handler({"request_id": "approved"}))["status"] == "SUCCEEDED"
    assert "error" in json.loads(handler({"request_id": "approved"}))
    assert len(mock_server.request_log) == 1


@pytest.mark.parametrize("case", ["truncated", "no_budget", "malformed_usage", "file", "grant_change"])
def test_boundaries(case, isolated_db, mock_server, tmp_path):
    from orchestrator.tests.mock_provider import _json_response
    task = _task(case)
    parent = request(task)
    if case == "no_budget":
        parent.resource_constraints.max_concurrent_children = 0
    if case == "file":
        task.expected_artifacts = [Artifact("file", "sub/out.txt")]
    if case == "grant_change":
        sql(isolated_db, "UPDATE grants SET max_output_tokens=0")

    def respond(body):
        return _json_response({"choices": [{"message": {"content": "mock-ok"},
                                             "finish_reason": "length" if case == "truncated" else "stop"}],
                               "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": True}})
    mock_server.scenario = respond
    options = {"artifact_root": tmp_path / "out"} if case == "file" else {}
    result = make(isolated_db, mock_server, **options).execute(parent)
    if case == "file":
        assert (tmp_path / "out/sub/out.txt").read_text() == "mock-ok"
    elif case == "malformed_usage":
        assert result["usage"]["total_tokens"] is None
    else:
        assert result["status"] != "SUCCEEDED"
        if case != "truncated":
            assert not mock_server.request_log


def test_shared_quota_and_incompatible_candidate(isolated_db, mock_server):
    insert_model(isolated_db, "z", "other", "local-test-only")
    insert_model(isolated_db, "b", "other", "b", capability_group="OTHER")
    mock_server.set_quota_exhausted()
    task = _task("shared")
    task.fallback_policy = "on_rejection"
    assert make(isolated_db, mock_server).execute(request(task))["status"] == "FAILED"
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "RELEASED")]


@pytest.mark.parametrize("code", [401, 402, 429, 500])
def test_failure_classification(code, isolated_db, mock_server):
    from orchestrator.tests.mock_provider import _json_response
    mock_server.scenario = lambda body: _json_response({}, status=code)
    task = _task("classification")
    result = make(isolated_db, mock_server).execute(request(task))
    attempt = result["task_outputs"][task.task_id]["attempts"][0]
    assert attempt["failure_category"] == {401: "auth_credential_failure", 402: "quota_exhausted",
                                           429: "rpm_rate_limit", 500: "provider_server_error"}[code]
    assert len(mock_server.request_log) == 1


def test_failed_settlement(isolated_db, mock_server):
    sql(isolated_db, """CREATE TRIGGER no_settle BEFORE UPDATE ON quota_reservations
                     WHEN NEW.status='CONSUMED' BEGIN SELECT RAISE(ABORT, 'fail'); END""")
    result = make(isolated_db, mock_server).execute(request(_task("settle")))
    assert result["status"] == "FAILED"
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "UNKNOWN_OUTCOME")]
    assert len(mock_server.request_log) == 1


def test_replay_under_changed_route(isolated_db, mock_server):
    parent = request(_task("replay"))
    assert make(isolated_db, mock_server).execute(parent)["status"] == "SUCCEEDED"
    insert_model(isolated_db, "a", "alternate", "alternate")
    assert make(isolated_db, mock_server).execute(parent)["status"] == "FAILED"
    assert len(mock_server.request_log) == 1


def test_tool_arguments_property():
    from hypothesis import given
    from hypothesis import strategies as st

    from orchestrator.agentic import Tool
    tool = Tool("integer", {"x": "integer"}, int)

    @given(st.one_of(st.integers(), st.booleans(), st.none(), st.text(), st.floats()))
    def check(value):
        raw = json.dumps({"x": value})
        if type(value) is int:
            assert tool.parse(raw) == {"x": value}
        else:
            with pytest.raises(ValueError):
                tool.parse(raw)
    check()


@pytest.mark.parametrize("case", ["missing-stop", "invalid-choice", "exact", "invalid-limit", "host-cancel"])
def test_terminal_boundaries(case, isolated_db, mock_server):
    from orchestrator.host import register
    from orchestrator.tests.mock_provider import _json_response

    runtime = make(isolated_db, mock_server)
    parent = request(_task(case))
    if case == "host-cancel":
        class Registry:
            def register(self, **entry):
                self.handle = entry["handler"]

        registry = Registry()
        cancel = register(registry, lambda key: (runtime, parent))

        def respond(body):
            cancel("approved")
            return mock_server.scenario_success(body)

        mock_server.scenario = respond
        result = json.loads(registry.handle({"request_id": "approved"}))
        assert result["status"] == "CANCELLED"
        assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
    elif case == "invalid-limit":
        parent.resource_constraints.max_duration_s = float("nan")
        with pytest.raises(ValueError):
            runtime.execute(parent)
        assert not mock_server.request_log
    elif case == "exact":
        parent.resource_constraints.max_total_tokens = 15
        mock_server.set_success()
        assert runtime.execute(parent)["status"] == "SUCCEEDED"
        assert mock_server.request_log[0]["body"]["max_tokens"] <= 15
    else:
        choice = [] if case == "invalid-choice" else {"message": {"content": "mock-ok"}}
        mock_server.scenario = lambda body: _json_response({"choices": [choice]})
        result = runtime.execute(parent)
        assert result["status"] == "FAILED"
        assert len(mock_server.request_log) == 1


def test_claim_survives_expiry(isolated_db, mock_server):
    from router.scheduler import Scheduler

    scheduler = Scheduler(db_path=isolated_db)
    pool = sql(isolated_db, "SELECT quota_identity FROM grants")[0][0]
    for i in range(10):
        reservation = scheduler.create_reservation(pool, str(i), WP2A_MODEL_ID)
        scheduler.claim_dispatch(reservation["reservation_id"])
    sql(isolated_db, "UPDATE quota_reservations SET expires_at='2000-01-01T00:00:00Z'")
    result = make(isolated_db, mock_server).execute(request(_task("capacity-held")))
    assert not mock_server.request_log and result["status"] == "FAILED"
    with pytest.raises(PermissionError):
        scheduler.create_reservation(pool, "extra", WP2A_MODEL_ID)
