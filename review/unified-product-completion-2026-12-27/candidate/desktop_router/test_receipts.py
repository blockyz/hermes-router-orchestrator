import json
import sqlite3
import time
from contextlib import closing

import pytest

from desktop_router.test_managed import child, reply
from desktop_router.test_managed import job as job  # noqa: PLC0414 - pytest fixture re-export
from desktop_router.worker import LocalProxy
from router import capacity, intelligence, registry


def test_s45_no_unreviewed_proxy(job, tmp_path, monkeypatch):
    from unittest.mock import Mock

    from desktop_router import worker

    _, rows, _ = job
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))
    connection = Mock()
    monkeypatch.setattr(worker.http.client, "HTTPConnection", connection)
    with pytest.raises(PermissionError):
        worker.execute(
            {"task": "work", "contract": {"tasks": [child()]}},
            tmp_path,
            catalog,
            tmp_path / "config.yaml",
            {"z"},
            LocalProxy(),
        )
    connection.assert_not_called()


def test_s38_revoked_before_send(job, monkeypatch, tmp_path):
    from orchestrator.cliproxy_adapter import ManagedTransport

    post = ManagedTransport.post

    def revoke(self, *args):
        (tmp_path / "registry.json").write_text('{"models":[]}')
        return post(self, *args)

    monkeypatch.setattr(ManagedTransport, "post", revoke)
    run, _, wire = job
    assert not run(child())["parent_accepted"]
    wire.post.assert_not_called()


def test_s41_history(job, tmp_path):
    result = job[0](child())
    (tmp_path / "registry.json").write_text('{"models":[]}')
    history = intelligence.query(registry.ROUTER_DB, {"inspect_run": result["run_id"]})
    assert history["context"]["providers"]["z"] == "koskon"
    assert history["invocations"][0]["http_status"] == 200
    assert history["invocations"][0]["model"] == "z"


def test_s39_receipt_after_response(job):
    run, _, wire = job

    def respond(*args):
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            db.execute(
                "CREATE TRIGGER lost BEFORE UPDATE ON invocation_receipts BEGIN SELECT RAISE(ABORT,'disk'); END"
            )
        return reply()

    wire.post.side_effect = respond
    result = run(child(), recover=True)
    assert result["parent_accepted"] and result["persistence"] == "INCOMPLETE"
    assert wire.post.call_count == 1


def test_rate_request_not_completion(monkeypatch):
    now = int(time.time())
    row = {
        "provider": "p",
        "shared_quota_group": "p",
        "capacity": {
            "source": "controlled",
            "observed_at": now - 100,
            "remaining": 3,
            "rpm": 1,
            "count_basis": "request",
        },
    }
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            "CREATE TABLE pool_calls(reservation,pool,finished,rejected); CREATE TABLE quota_reservations(id,quota_identity,status,dispatched_at);"
        )
        db.execute("INSERT INTO pool_calls VALUES('a','p',?,0)", (now,))
        db.execute(
            "INSERT INTO quota_reservations VALUES('a','p','CONSUMED',datetime(?,'unixepoch'))",
            (now - 80,),
        )
        assert capacity.available(db, "p", capacity.allocations([row])["p"], 0)
        row["capacity"]["count_basis"] = "unknown"
        assert not capacity.available(db, "p", capacity.allocations([row])["p"], 0)
