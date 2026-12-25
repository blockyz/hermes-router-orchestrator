"""Runtime through real admission, grants and local HTTP, never live providers."""
import sqlite3
from copy import deepcopy

import pytest

from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import (
    AcceptanceCriterion,
    Artifact,
    ParentRequest,
    TaskContract,
    VerificationType,
)
from orchestrator.runtime import RequestRuntime
from orchestrator.tests.mock_provider import MockProviderServer
from wp2a_fixture import (
    WP2A_GRANT_ID,
    WP2A_MODEL_ID,
    WP2A_RUN_ID,
    create_isolated_test_db,
    insert_grant,
    insert_model,
)


def _task(task_id, objective="build"):
    return TaskContract(task_id=task_id, objective=objective, parent_request_id="req-1",
                        required_capability="ROUTINE_CODING", task_class="coding",
                        acceptance_criteria=[AcceptanceCriterion(
                            "check", "expected content", VerificationType.AUTO, "mock-ok")])


@pytest.fixture
def isolated_db(tmp_path):
    return create_isolated_test_db(str(tmp_path / "runtime.db"))


@pytest.fixture
def mock_server():
    server = MockProviderServer()
    server.start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def runtime(isolated_db, mock_server):
    mock_server.set_success()
    adapter = CliProxyApiAdapter(base_url=mock_server.base_url, api_key="synthetic-test-key",
                                 model_id=WP2A_MODEL_ID, timeout_s=1)
    return RequestRuntime(db_path=isolated_db, run_id=WP2A_RUN_ID,
                          grant_id=WP2A_GRANT_ID, adapter=adapter,
                          route_grants={"z-backup": "backup-grant"})


def request(*tasks):
    return ParentRequest(parent_request_id="req-1", objective="Build", tasks=list(tasks))


def reservations(db):
    with sqlite3.connect(db) as conn:
        return conn.execute("SELECT model_id, status FROM quota_reservations ORDER BY rowid").fetchall()


def test_one(runtime, isolated_db, mock_server):
    result = runtime.execute(request(_task("runtime-one")))
    assert result["status"] == "SUCCEEDED"
    assert result["run_id"] == WP2A_RUN_ID
    output = result["task_outputs"]["runtime-one"]
    assert output["content"] == "mock-ok"
    assert output["acceptance_outcome"] == "passed"
    assert output["selected_model"] == mock_server.request_log[0]["body"]["model"] == WP2A_MODEL_ID
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]


@pytest.mark.parametrize("reject", [False, True])
def test_dependencies(runtime, mock_server, reject):
    a, b = _task(f"build-{reject}", "build"), _task(f"check-{reject}", "check")
    b.dependencies = [a.task_id]
    a.expected_artifacts = [Artifact("code", "src/code.py")]
    if reject:
        a.acceptance_criteria[0].expected_result = "different"
    parent = request(b, a)
    before = deepcopy(parent)
    result = runtime.execute(parent)
    assert parent == before
    calls = [r["body"]["messages"][0]["content"] for r in mock_server.request_log]
    assert calls == (["build"] if reject else ["build", "check"])
    outputs = result["task_outputs"]
    assert outputs[b.task_id]["dependencies"] == [a.task_id]
    assert outputs[a.task_id]["expected_artifacts"][0]["path"] == "src/code.py"
    if reject:
        assert result["status"] == "FAILED"
        assert outputs[a.task_id]["acceptance_outcome"] == "rejected"
        assert outputs[b.task_id]["status"] == "blocked"


@pytest.mark.parametrize("conflict", [True, False])
def test_invalid_graph(runtime, isolated_db, mock_server, conflict):
    a, b = _task("a"), _task("b")
    if conflict:
        a.expected_artifacts = b.expected_artifacts = [Artifact("file", "out/result.txt")]
    else:
        a.dependencies, b.dependencies = ["b"], ["a"]
    with pytest.raises(ValueError):
        runtime.execute(request(a, b))
    assert not reservations(isolated_db) and not mock_server.request_log


def test_cancel(runtime, mock_server):
    runtime.cancel()
    assert runtime.execute(request(_task("cancel")))["status"] == "CANCELLED"
    assert not mock_server.request_log


@pytest.mark.parametrize("scenario", ["recover", "twice", "timeout", "auth", "disabled",
                                      "cancel", "missing", "server", "no-grant", "reject"])
def test_recovery(runtime, mock_server, isolated_db, scenario):
    if scenario != "missing":
        insert_model(isolated_db, "z-backup", "backup", "backup-pool")
        if scenario != "no-grant":
            insert_grant(isolated_db, "backup-grant", "z-backup", "backup", "backup-pool",
                         run_id=WP2A_RUN_ID)
    task = _task("recovery-" + scenario, "keep this objective")
    task.fallback_policy = None if scenario == "disabled" else "on_rejection"
    if scenario == "reject":
        task.acceptance_criteria[0].expected_result = "not mock-ok"
    before = deepcopy(task)

    def respond(body):
        if scenario == "cancel":
            runtime.cancel()
        if scenario == "timeout":
            return mock_server.scenario_timeout(body)
        if scenario == "auth":
            return mock_server.scenario_auth_error(body)
        if scenario == "server":
            return mock_server.scenario_server_error(body)
        if body["model"] == WP2A_MODEL_ID or scenario == "twice":
            return mock_server.scenario_quota_exhausted(body)
        return mock_server.scenario_success(body)

    mock_server.scenario = respond
    result = runtime.execute(request(task))
    assert task == before
    out = result["task_outputs"][task.task_id]
    second = scenario in ("recover", "twice", "reject")
    assert [r["body"]["model"] for r in mock_server.request_log] == (
        [WP2A_MODEL_ID, "z-backup"] if second else [WP2A_MODEL_ID])
    assert all(r["body"]["messages"][0]["content"] == task.objective for r in mock_server.request_log)
    attempts = out["attempts"]
    rows = reservations(isolated_db)
    assert len(attempts) == len(rows) == 1 + int(second or scenario == "no-grant")
    assert len({a["reservation_id"] for a in attempts}) == len(rows)
    assert rows[0] == (WP2A_MODEL_ID, "UNKNOWN_OUTCOME" if scenario in ("timeout", "server")
                       else "RELEASED")
    if second:
        assert rows[1] == ("z-backup", "RELEASED" if scenario == "twice" else "CONSUMED")
        assert attempts[0]["http_status"] == 402
        assert attempts[0]["failure_category"] == "quota_exhausted"
        assert attempts[1]["provider"] == "backup"
    if scenario == "timeout":
        assert out["execution_outcome"] == "unknown"
    if scenario == "reject":
        assert out["acceptance_outcome"] == "rejected"
    assert result["status"] == {"recover": "SUCCEEDED", "cancel": "CANCELLED"}.get(scenario, "FAILED")
