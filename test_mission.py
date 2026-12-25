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


@pytest.mark.parametrize("fault", ["expiry", "claim", "reserve"])
def test_pre_dispatch(fault, isolated_db, mock_server):
    if fault == "expiry":
        sql(isolated_db, "UPDATE grants SET expires_at='2000-01-01T00:00:00+00:00'")
    else:
        event = "INSERT" if fault == "reserve" else "UPDATE OF dispatched_at"
        sql(
            isolated_db,
            f"""CREATE TRIGGER inject BEFORE {event} ON quota_reservations
            BEGIN SELECT RAISE(ABORT, 'test'); END""",
        )
    result = make(isolated_db, mock_server).execute(request(_task(fault)))
    assert not mock_server.request_log
    assert result["status"] == "FAILED"
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(0,)]
    assert reservations(isolated_db) == (
        [(WP2A_MODEL_ID, "RELEASED")] if fault != "reserve" else []
    )


def test_partial_stream(isolated_db, mock_server):
    mock_server.scenario = lambda body: (
        200,
        {"Content-Type": "text/event-stream"},
        b'data: {"choices":[{"delta":{"content":"mock-ok"}}]}\n\n',
    )
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url,
        api_key="fixture",
        model_id=WP2A_MODEL_ID,
        timeout_s=2,
        stream=True,
    )
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID, adapter=adapter
    )
    task = _task("stream")
    task.fallback_policy = "on_rejection"
    result = rt.execute(request(task))
    assert len(mock_server.request_log) == 1
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]
    assert (result["status"], reservations(isolated_db)) == (
        "FAILED",
        [(WP2A_MODEL_ID, "UNKNOWN_OUTCOME")],
    )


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
        sql(
            isolated_db,
            f"""INSERT INTO quota_reservations(id,quota_identity,status)
            VALUES('held{i}', 'local-test-only','UNKNOWN_OUTCOME')""",
        )
    started, release = Event(), Event()

    def hold(body):
        started.set()
        assert release.wait(5)
        return mock_server.scenario_success(body)

    mock_server.scenario = hold
    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(
            make(isolated_db, mock_server).execute, request(_task("first"))
        )
        try:
            assert started.wait(5)
            second = make(isolated_db, mock_server).execute(request(_task("other")))
            assert second["status"] == "FAILED"
        finally:
            release.set()
        assert first.result()["status"] == "SUCCEEDED"
    assert len(mock_server.request_log) == 1
    assert [state for _, state in reservations(isolated_db)] == [
        "UNKNOWN_OUTCOME"
    ] * 9 + ["CONSUMED"]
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
        materialize(
            task, {"content": '{"a":"one","b":"two"}', "reservation_id": "r"}, tmp_path
        )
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
    assert states.count("CONSUMED") == budget and set(states) <= {
        "CONSUMED",
        "RELEASED",
    }


def test_missing_usage_blocks_next(isolated_db, mock_server):
    from orchestrator.tests.mock_provider import _json_response

    mock_server.scenario = lambda body: _json_response(
        {"choices": [{"message": {"content": "mock-ok"}, "finish_reason": "stop"}]}
    )
    parent = request(_task("one"), _task("two"))
    parent.resource_constraints.max_total_tokens = 100
    result = make(isolated_db, mock_server).execute(parent)
    assert result["status"] == "CANCELLED" and result["usage"]["total_tokens"] is None
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]


@given(
    st.sampled_from(
        [
            b"",
            b"data: [DON]",
            b"data: [DONE]\ndata: {}",
            b"data: bad\ndata: [DONE]",
            b'data: {"error":1}\ndata: [DONE]',
        ]
    )
)
def test_invalid_terminal(tail):
    from orchestrator.cliproxy_adapter import MalformedResponseError

    with pytest.raises(MalformedResponseError):
        CliProxyApiAdapter._parse_sse(
            b'data: {"choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}]}\n'
            + tail
        )


@pytest.mark.parametrize(
    "fault",
    ["begin", "update", "after", "commit", "ambiguous", "rollback", "close", "winner"],
)
def test_claim_boundary(isolated_db, monkeypatch, fault):
    import sqlite3

    from router.scheduler import Scheduler

    s = Scheduler(isolated_db)
    rid = s.create_reservation("pool", "run", "model")["reservation_id"]
    original = sqlite3.connect

    class Fault(sqlite3.Connection):
        def execute(self, stmt, *args):
            update = stmt.startswith("UPDATE quota_reservations SET dispatched_at")
            if (
                (fault == "begin" and stmt.startswith("BEGIN"))
                or (update and fault in ("update", "rollback", "winner"))
                or (fault == "commit" and stmt == "COMMIT")
                or (fault == "rollback" and stmt == "ROLLBACK")
            ):
                raise sqlite3.Error(fault)
            result = super().execute(stmt, *args)
            if (fault == "after" and update) or (
                fault == "ambiguous" and stmt == "COMMIT"
            ):
                raise sqlite3.Error(fault)
            return result

        def close(self):
            super().close()
            if fault == "close":
                raise sqlite3.Error(fault)
            if fault == "winner":
                assert not Scheduler(isolated_db).claim_dispatch(rid)[
                    "already_dispatched"
                ]

    def connect(*args, **kwargs):
        monkeypatch.setattr(sqlite3, "connect", original)
        return original(*args, **kwargs, factory=Fault)

    monkeypatch.setattr(sqlite3, "connect", connect)
    with pytest.raises(sqlite3.Error):
        s.claim_dispatch(rid)
    held = fault in ("ambiguous", "rollback", "close", "winner")
    assert reservations(isolated_db) == [("model", "RESERVED" if held else "RELEASED")]
    if not held:
        with pytest.raises(ValueError):
            s.claim_dispatch(rid)


def test_disabled(runtime, isolated_db, mock_server, monkeypatch):
    monkeypatch.setenv("HERMES_ROUTE_STATE", isolated_db + ".absent")
    assert runtime.execute(request(_task("blocked")))["status"] == "FAILED"
    assert not mock_server.request_log and not reservations(isolated_db)


def test_host_exception_spent():
    entry = {}
    calls = []

    class Broken:
        def execute(self, request):
            calls.append(request)
            raise RuntimeError

    register(SimpleNamespace(register=entry.update), lambda k: (Broken(), k))
    for _ in range(2):
        assert "error" in json.loads(entry["handler"]({"request_id": "same"}))
    assert calls == ["same"]


@pytest.mark.parametrize("value", [True, -1, 0, "4", 1.5])
def test_invalid_output_limit(runtime, isolated_db, mock_server, value):
    task = _task("limit")
    task.constraints = {"max_output_tokens": value}
    assert runtime.execute(request(task))["status"] == "FAILED"
    assert not mock_server.request_log and sql(
        isolated_db, "SELECT calls_used FROM grants"
    ) == [(0,)]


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
        assert (
            "error"
            in handler(ApprovalInbox(path, who, "session", clock=lambda now=now: now))()
        )
    assert not reservations(isolated_db) and not mock_server.request_log
    invoke = handler(owner)
    result = invoke()
    assert result["run_id"] == WP2A_RUN_ID and result["status"] == "SUCCEEDED"
    assert result["task_outputs"]["host"]["content"] == "mock-ok"
    assert "error" in invoke()
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(1,)]


@pytest.mark.parametrize(
    "change", ["disabled", "missing", "stale", "config", "unknown"]
)
def test_route_boundary(
    change, offline_routes, tmp_path, monkeypatch, runtime, mock_server, isolated_db
):
    from orchestrator.tests.test_integration_e2e import _run_hook

    state = json.loads(offline_routes.read_bytes())
    if change == "disabled":
        state["providers"]["local-deterministic"] = False
    if change == "missing":
        state["models"].clear()
    if change == "stale":
        state["observed_at"] -= 301
    if change == "config":
        state["HERMES_CONFIG"] = "old"
    if change == "unknown":
        state["providers"]["local-deterministic"] = "true"
    path = tmp_path / "projection"
    path.write_text(json.dumps(state))
    monkeypatch.setenv("HERMES_ROUTE_STATE", str(path))
    verdict = _run_hook(
        {
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": WP2A_MODEL_ID}]},
        },
        isolated_db,
    )
    assert verdict["action"] == "block"
    assert runtime.execute(request(_task("deny")))["status"] == "FAILED"
    assert not mock_server.request_log and not reservations(isolated_db)
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(0,)]


def test_revoke_after_selection(runtime, isolated_db, mock_server, monkeypatch):
    scheduler = runtime._engine.scheduler
    real = scheduler.claim_dispatch

    def revoke(rid):
        result = real(rid)
        monkeypatch.delenv("HERMES_ROUTE_STATE")
        return result

    monkeypatch.setattr(scheduler, "claim_dispatch", revoke)
    result = runtime.execute(request(_task("late")))
    assert result["status"] == "FAILED" and not mock_server.request_log
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "RELEASED")]
    assert sql(isolated_db, "SELECT calls_used FROM grants") == [(0,)]


@given(st.text(min_size=1, max_size=20), st.sampled_from([False, None, 0, "active"]))
def test_sync_disabled(model, flag):
    from router.liveness import sync_options

    state = {"models": {model: "p"}, "providers": {"p": flag}}
    assert sync_options({"option": model}, state) == {}


@pytest.mark.parametrize("failure", [ConnectionResetError, TimeoutError])
def test_read_failure(failure, isolated_db, mock_server, monkeypatch):
    import http.client

    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url,
        api_key="fixture",
        model_id=WP2A_MODEL_ID,
        stream=True,
    )
    runtime = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID, adapter=adapter
    )
    mock_server.set_success_stream()
    read = http.client.HTTPResponse.read

    def broken(response, *args):
        assert read(response, 8)
        runtime.cancel()
        raise failure()

    monkeypatch.setattr(http.client.HTTPResponse, "read", broken)
    task = _task("read")
    task.fallback_policy = "on_rejection"
    result = runtime.execute(request(task))
    assert result["status"] == "CANCELLED"
    assert len(mock_server.request_log) == 1 and reservations(isolated_db) == [
        (WP2A_MODEL_ID, "UNKNOWN_OUTCOME")
    ]
    attempt = result["task_outputs"]["read"]["attempts"][0]
    assert (
        attempt["grant_consumed"]
        and attempt["adapter_invoked"]
        and attempt["invocation_outcome"] == "UNKNOWN"
    )


def test_legacy_selection(isolated_db, monkeypatch):
    from router import router

    monkeypatch.setattr(router, "ROUTER_DB", isolated_db)
    sql(isolated_db, "UPDATE capability_evidence SET evidence_state='PROVISIONAL'")
    assert (
        router.route(router.TaskContract("ROUTINE_CODING"), "run").selected_model
        is None
    )


def test_missing_mode(runtime, isolated_db, mock_server):
    sql(isolated_db, "UPDATE capability_evidence SET adapter=NULL")
    assert runtime.execute(request(_task("mode")))["status"] == "FAILED"
    assert not mock_server.request_log


def test_seed_stale(isolated_db, monkeypatch):
    from router import registry

    monkeypatch.setattr(registry, "ROUTER_DB", isolated_db)
    for key in ("build_catalog", "build_capability_evidence", "build_access_policies"):
        monkeypatch.setattr(registry, key, list)
    registry.populate_router_db()
    assert not sql(isolated_db, "SELECT model_id FROM catalog WHERE live=1")


def test_shared_runtime_adapter(isolated_db, mock_server):
    adapter = CliProxyApiAdapter(base_url=mock_server.base_url, model_id=WP2A_MODEL_ID)

    def build():
        return RequestRuntime(
            db_path=isolated_db,
            run_id=WP2A_RUN_ID,
            grant_id=WP2A_GRANT_ID,
            adapter=adapter,
        )

    build()
    with pytest.raises(PermissionError):
        build()


def test_claim_cannot_be_cleared(isolated_db):
    from router.scheduler import Scheduler

    scheduler = Scheduler(isolated_db)
    rid = scheduler.create_reservation("pool", "owner", "model")["reservation_id"]
    scheduler.claim_dispatch(rid)
    scheduler.clear_dispatch(rid)
    assert scheduler.claim_dispatch(rid)["already_dispatched"]


@pytest.mark.parametrize("op", ["consume_reservation", "release_reservation"])
def test_reconcile_only(isolated_db, op):
    from router.scheduler import Scheduler

    scheduler = Scheduler(isolated_db)
    rid = scheduler.create_reservation("pool", "owner", "model")["reservation_id"]
    scheduler.mark_unknown_outcome(rid)
    with pytest.raises(ValueError):
        getattr(scheduler, op)(rid)


def test_settlement_unwritable(runtime, isolated_db, mock_server):
    sql(
        isolated_db,
        """CREATE TRIGGER hold BEFORE UPDATE OF status ON quota_reservations
            BEGIN SELECT RAISE(ABORT,'cannot settle'); END""",
    )
    task = _task("hold")
    task.fallback_policy = "on_rejection"
    result = runtime.execute(request(task))
    assert result["status"] == "FAILED" and len(mock_server.request_log) == 1
    attempt = result["task_outputs"]["hold"]["attempts"][0]
    assert attempt["execution_outcome"] == "unknown" and attempt["adapter_invoked"]
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "RESERVED")]
    assert sql(isolated_db, "SELECT dispatched_at FROM quota_reservations")[0][0]


def test_complete_stream(isolated_db, mock_server):
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url,
        api_key="fixture",
        model_id=WP2A_MODEL_ID,
        stream=True,
    )
    runtime = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID, adapter=adapter
    )
    mock_server.scenario = lambda body: (
        200,
        {"Content-Type": "text/event-stream"},
        b'data: {"choices":[{"delta":{"content":"mock-ok"},"finish_reason":"stop"}]}\r\n\r\ndata: [DONE]\r\n\r\n',
    )
    result = runtime.execute(request(_task("done")))
    assert result["status"] == "SUCCEEDED" and result["usage"]["total_tokens"] is None
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]


@pytest.mark.parametrize("count", [2, 5, 9])
def test_claim_race(isolated_db, count):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from router.scheduler import Scheduler

    owner = Scheduler(isolated_db)
    rid = owner.create_reservation("pool", "owner", "model")["reservation_id"]
    gate = Barrier(count)

    def claim(_):
        gate.wait(10)
        return Scheduler(isolated_db).claim_dispatch(rid)["already_dispatched"]

    with ThreadPoolExecutor(count) as pool:
        assert list(pool.map(claim, range(count))).count(False) == 1
    assert not owner.release_unclaimed(rid)


def test_sync_preview(offline_routes):
    from router.sync_models import eligible_routes

    row = {
        "model_id": WP2A_MODEL_ID,
        "provider": "local-deterministic",
        "route_name": WP2A_MODEL_ID,
        "usage_mode": "agentic",
    }
    stale = {**row, "route_name": "old", "model_id": "gone"}
    assert eligible_routes({"models": [row, stale]}) == [
        {"name": WP2A_MODEL_ID, "provider": row["provider"], "model": WP2A_MODEL_ID}
    ]
    for changed in (
        {"provider": "other"},
        {"removed": True},
        {"usage_mode": "disabled"},
    ):
        assert not eligible_routes({"models": [{**row, **changed}]})


@pytest.mark.parametrize("change", ["evidence", "cancel", "expiry"])
def test_final_admission(change, runtime, isolated_db, mock_server, monkeypatch):
    scheduler = runtime._engine.scheduler
    real = scheduler.claim_dispatch

    def revoke(rid):
        claim = real(rid)
        if change == "cancel":
            runtime.cancel()
        elif change == "expiry":
            sql(isolated_db, "UPDATE grants SET expires_at='unknown'")
        else:
            sql(
                isolated_db,
                "UPDATE capability_evidence SET evidence_state='UNVERIFIED'",
            )
        return claim

    monkeypatch.setattr(scheduler, "claim_dispatch", revoke)
    runtime.execute(request(_task("late")))
    assert not mock_server.request_log and sql(
        isolated_db, "SELECT calls_used FROM grants"
    ) == [(0,)]
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "RELEASED")]


def test_reported_overrun(runtime, isolated_db, mock_server):
    task = _task("limit")
    task.constraints = {"max_output_tokens": 2}
    result = runtime.execute(request(task))
    assert result["status"] == "FAILED"
    assert result["usage"]["total_tokens"] == 15 and len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
