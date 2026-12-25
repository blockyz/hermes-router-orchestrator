"""Explicit product gate. Run only against a tree containing RequestRuntime."""
import json
from types import SimpleNamespace

import pytest
from hypothesis import given
from hypothesis import strategies as st

from orchestrator.approvals import ApprovalInbox
from orchestrator.artifacts import relative
from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.host import register
from orchestrator.runtime import RequestRuntime
from orchestrator.tests.test_product import make, sql
from orchestrator.tests.test_runtime import _task, request, reservations
from wp2a_fixture import WP2A_GRANT_ID, WP2A_MODEL_ID, WP2A_RUN_ID

pytest_plugins = ["orchestrator.tests.test_runtime"]


def test_host_scope(tmp_path, isolated_db, mock_server):
    path = tmp_path / "inbox.db"
    owner = ApprovalInbox(path, "A", "session", clock=lambda: 3)
    owner.issue("approved", WP2A_RUN_ID, 4)
    parent = request(_task("host"))

    def handler(context):
        entry = {}

        def resolve(key):
            run = context.redeem(key)
            if run is None:
                return None
            assert run == WP2A_RUN_ID
            return make(isolated_db, mock_server), parent

        register(SimpleNamespace(register=entry.update), resolve)
        return lambda: json.loads(entry["handler"]({"request_id": "approved"}))

    for who, now in [("B", 3), ("A", 4)]:
        assert "error" in handler(ApprovalInbox(path, who, "session", clock=lambda now=now: now))()
    assert not reservations(isolated_db) and not mock_server.request_log
    invoke = handler(owner)
    result = invoke()
    assert result["run_id"] == WP2A_RUN_ID and result["status"] == "SUCCEEDED"
    assert result["task_outputs"]["host"]["content"] == "mock-ok"
    assert "error" in invoke()
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]


@pytest.mark.parametrize("fault", ["expiry", "claim", "reserve"])
def test_pre_dispatch(fault, isolated_db, mock_server):
    if fault == "expiry":
        sql(isolated_db, "UPDATE grants SET expires_at='2000-01-01T00:00:00+00:00'")
    else:
        event = "INSERT" if fault == "reserve" else "UPDATE OF dispatched_at"
        sql(isolated_db, f"""CREATE TRIGGER inject BEFORE {event} ON quota_reservations
            BEGIN SELECT RAISE(ABORT, 'test'); END""")
    result = make(isolated_db, mock_server).execute(request(_task(fault)))
    assert not mock_server.request_log
    assert result["status"] == "FAILED"
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(0,)]
    assert reservations(isolated_db) == ([(WP2A_MODEL_ID, "RELEASED")] if fault != "reserve" else [])


def test_partial_stream(isolated_db, mock_server):
    mock_server.scenario = lambda body: (200, {"Content-Type": "text/event-stream"},
        b'data: {"choices":[{"delta":{"content":"mock-ok"}}]}\n\n')
    adapter = CliProxyApiAdapter(base_url=mock_server.base_url, api_key="fixture",
                                 model_id=WP2A_MODEL_ID, timeout_s=2, stream=True)
    rt = RequestRuntime(db_path=isolated_db, run_id=WP2A_RUN_ID,
                        grant_id=WP2A_GRANT_ID, adapter=adapter)
    task = _task("stream")
    task.fallback_policy = "on_rejection"
    result = rt.execute(request(task))
    assert len(mock_server.request_log) == 1
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]
    assert (result["status"], reservations(isolated_db)) == (
        "FAILED", [(WP2A_MODEL_ID, "UNKNOWN_OUTCOME")])


@given(st.from_regex("[a-z]{1,12}", fullmatch=True), st.sampled_from(["/", "\\"]))
def test_artifact_parent_rejected(folder, sep):
    with pytest.raises(ValueError):
        relative(sep.join([folder, "..", "item"]))


def test_deadline_before_start(isolated_db, mock_server):
    parent = request(_task("late"))
    parent.resource_constraints.max_duration_s = 0
    result = make(isolated_db, mock_server).execute(parent)
    assert result["status"] == "CANCELLED"
    assert not mock_server.request_log and not reservations(isolated_db)
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(0,)]


def test_last_slot(isolated_db, mock_server):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    for i in range(9):
        sql(isolated_db, f"""INSERT INTO quota_reservations(id,quota_identity,status)
            VALUES('held{i}', 'local-test-only','UNKNOWN_OUTCOME')""")
    started, release = Event(), Event()

    def hold(body):
        started.set()
        assert release.wait(5)
        return mock_server.scenario_success(body)

    mock_server.scenario = hold
    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(make(isolated_db, mock_server).execute, request(_task("first")))
        try:
            assert started.wait(5)
            second = make(isolated_db, mock_server).execute(request(_task("other")))
            assert second["status"] == "FAILED"
        finally:
            release.set()
        assert first.result()["status"] == "SUCCEEDED"
    assert len(mock_server.request_log) == 1
    assert [state for _, state in reservations(isolated_db)] == ["UNKNOWN_OUTCOME"] * 9 + ["CONSUMED"]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]

def test_artifact_partial_write(tmp_path, monkeypatch):
    from pathlib import Path

    from orchestrator.artifacts import materialize
    from orchestrator.contracts import Artifact

    task = _task("produce")
    task.expected_artifacts = [Artifact("a", "a.txt"), Artifact("b", "b.txt")]
    real = Path.open
    writes = []

    def faulty(path, mode="r", *args, **kwargs):
        if mode == "xb":
            writes.append(path.name)
            if path.name == "b.txt":
                raise OSError("disk full")
        return real(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", faulty)
    with pytest.raises(OSError, match="disk full"):
        materialize(task, {"content": '{"a":"one","b":"two"}', "reservation_id": "r"}, tmp_path)
    assert writes == ["a.txt", "b.txt"] and not list(tmp_path.iterdir())


@pytest.mark.parametrize("budget", [0, 1, 2, 3])
def test_grant_bound(budget, isolated_db, mock_server):
    sql(isolated_db, f"UPDATE grants SET max_calls={budget}")
    tasks = [_task(f"item-{i}") for i in range(4)]
    result = make(isolated_db, mock_server).execute(request(*tasks))
    assert result["status"] != "SUCCEEDED"
    assert len(mock_server.request_log) == budget
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(budget,)]
    states = [state for _, state in reservations(isolated_db)]
    assert states.count("CONSUMED") == budget and set(states) <= {"CONSUMED", "RELEASED"}


def test_missing_usage_blocks_next(isolated_db, mock_server):
    from orchestrator.tests.mock_provider import _json_response

    mock_server.scenario = lambda body: _json_response({"choices": [
        {"message": {"content": "mock-ok"}, "finish_reason": "stop"}]})
    parent = request(_task("one"), _task("two"))
    parent.resource_constraints.max_total_tokens = 100
    result = make(isolated_db, mock_server).execute(parent)
    assert result["status"] == "CANCELLED" and result["usage"]["total_tokens"] is None
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]
