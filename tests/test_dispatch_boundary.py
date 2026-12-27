"""Managed dispatch fault injection. Never use a network transport."""

import json
import sqlite3
from contextlib import closing
from unittest.mock import Mock

import pytest

from desktop_router import worker
from desktop_router.test_managed import child, job, reply  # noqa: F401
from orchestrator import cliproxy_adapter as proxy
from orchestrator import operational_slice as engine
from router import registry


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "expired",
        "consumed",
        "route",
        "denied",
        "sqlite",
        "exception",
        "no_claim",
        "wrong_body",
        "absent_adapter",
        "bypass",
        "lost_guard",
        "missing_guard",
        "final_db",
        "adapter_failure",
        "duplicate",
        "fallback",
        "ok",
    ],
)
def test_transport(job, monkeypatch, fault):  # noqa: F811
    run, rows, wire = job
    default = Mock()
    monkeypatch.setattr(proxy, "UrllibHttpClient", lambda: default)
    default.post.return_value = reply()
    original = worker.issue_grant

    def issue(*a, **kw):
        grant = original(*a, **kw)
        defect = "missing" if fault == "fallback" and a[0] != "z" else fault
        sql = {
            "missing": "DELETE FROM grants",
            "expired": "UPDATE grants SET expires_at='2000-01-01T00:00:00Z'",
            "consumed": "UPDATE grants SET calls_used=max_calls",
            "route": "UPDATE grants SET provider='ordinary'",
        }.get(defect)
        if sql:
            with closing(sqlite3.connect(registry.ROUTER_DB)) as c, c:
                c.execute(sql + " WHERE grant_id=?", (grant["grant_id"],))
        return grant

    monkeypatch.setattr(worker, "issue_grant", issue)
    if fault == "denied":
        for row in rows:
            row["capacity"]["remaining"] = 0
    if fault == "sqlite":
        monkeypatch.setattr(
            engine.Scheduler,
            "claim_dispatch",
            Mock(side_effect=sqlite3.OperationalError("unavailable")),
        )
    if fault == "exception":
        monkeypatch.setattr(
            engine._wp2a_mod,
            "consume_grant",
            Mock(side_effect=RuntimeError("authorization unavailable")),
        )
    if fault == "no_claim":
        monkeypatch.setattr(
            engine.Scheduler,
            "claim_dispatch",
            lambda self, rid: {"already_dispatched": False},
        )
    if fault == "wrong_body":
        build = proxy.CliProxyApiAdapter._build_request
        monkeypatch.setattr(
            proxy.CliProxyApiAdapter,
            "_build_request",
            lambda self, t, m: {**build(self, t, m), "model": "ordinary"},
        )
    if fault == "absent_adapter":
        original_execute = worker._execute
        monkeypatch.setattr(
            worker,
            "_execute",
            lambda args, work, catalog, cfg, inventory, wire, run: original_execute(
                args, work, catalog, cfg, inventory, None, run
            ),
        )
    if fault == "bypass":

        def skip(self, task, rid):
            self._underlying.set_route_identity("z", "koskon")
            return self._underlying.invoke(task, rid)

        monkeypatch.setattr(engine.ProtectedDispatchBoundaryAdapter, "invoke", skip)
    if fault == "missing_guard":
        monkeypatch.setattr(worker, "ManagedTransport", lambda *args: None)
    if fault == "final_db":
        original_post = proxy.ManagedTransport.post

        def unavailable(self, *args):
            self._db = registry.ROUTER_DB + "/unavailable"
            return original_post(self, *args)

        monkeypatch.setattr(proxy.ManagedTransport, "post", unavailable)
    if fault == "adapter_failure":
        monkeypatch.setattr(
            proxy.CliProxyApiAdapter,
            "invoke",
            Mock(side_effect=RuntimeError("adapter unavailable")),
        )
    if fault == "lost_guard":
        setter = proxy.CliProxyApiAdapter.set_route_identity

        def lose(self, *args):
            setter(self, *args)
            self.http_client = default

        monkeypatch.setattr(proxy.CliProxyApiAdapter, "set_route_identity", lose)
    if fault == "duplicate":
        invoke = engine.ProtectedDispatchBoundaryAdapter.invoke

        def twice(self, task, rid):
            result = invoke(self, task, rid)
            invoke(self, task, rid)
            return result

        monkeypatch.setattr(engine.ProtectedDispatchBoundaryAdapter, "invoke", twice)
        # Two task budgets make another grant consumption possible.
    if fault == "fallback":
        wire.post.return_value = reply(code=429)
    try:
        result = (
            run(child(), child("second", dependencies=["build"]), recover=True)
            if fault == "duplicate"
            else run(child(), recover=True)
        )
    except (
        sqlite3.OperationalError,
        RuntimeError,
        ValueError,
        PermissionError,
        TypeError,
    ):
        assert fault in (
            "absent_adapter",
            "sqlite",
            "exception",
            "missing_guard",
            "final_db",
            "adapter_failure",
        )
    else:
        assert result["parent_accepted"] == (fault == "ok"), fault
    assert [json.loads(c.args[2])["model"] for c in wire.post.call_args_list] == (
        ["z"] if fault in ("ok", "fallback", "duplicate") else []
    )
    default.post.assert_not_called()
    if fault == "fallback":
        assert len(result["task_outputs"]["build"]["attempts"]) == 2
    if fault == "ok":
        with closing(sqlite3.connect(registry.ROUTER_DB)) as c:
            assert c.execute(
                "SELECT COUNT(*) FROM managed_sends JOIN pool_calls USING(reservation)"
            ).fetchone() == (1,)
