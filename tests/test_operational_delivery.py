import json
import sqlite3
from contextlib import closing

import pytest

from desktop_router import delivery
from desktop_router.test_managed import job, reply  # noqa: F401
from desktop_router.worker import execute
from router.intelligence import query


def test_review_delivery(job, tmp_path):  # noqa: F811
    _, rows, wire = job
    text = "The loop excludes the endpoint. Add one to stop."
    wire.post.return_value = reply(text)
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))
    db = tmp_path / "ledger.db"
    args = {
        "task": "Review",
        "contract": {
            "tasks": [
                {
                    "id": "review",
                    "objective": "Review range(1,n) for inclusive endpoints",
                    "deliverable": "text",
                }
            ]
        },
    }
    turn = delivery.Turn(None, "s", "t", db)
    turn.invocation = args
    turn.fingerprint = delivery.digest(json.dumps(args, sort_keys=True))
    turn.receipt = execute(
        args,
        tmp_path,
        catalog,
        tmp_path / "config.yaml",
        {"z"},
        wire,
        origin=json.dumps(["s", "t"]),
    )
    assert turn.finish() == text
    assert wire.post.call_count == 1
    assert turn.receipt["parent_accepted"] is False
    assert turn.receipt["task_outputs"]["review"]["acceptance_outcome"] == "UNVERIFIED"
    assert "range(1,n)" not in json.dumps(turn.receipt)
    latest = query(db, {"latest_run": True})
    assert latest["report"] == turn.receipt
    assert latest["delivery"]["output_hash"] == delivery.digest(text)
    assert latest["delivery"]["ui_acknowledged"] == "UNKNOWN"


def test_no_implicit_main_permission(job, monkeypatch):  # noqa: F811
    run, _, wire = job
    monkeypatch.delenv("ROUTER_ALLOW_MAIN", raising=False)
    wire.post.return_value = reply(code=429)
    result = run(
        {"id": "review", "objective": "Review", "deliverable": "text"}, recover=True
    )
    assert result["main_eligibility"] == "recovery not authorized"
    assert wire.post.call_count == 2


def test_planner_cannot_authorize_main():
    assert not delivery.main_allowed("/advanced-router-orc solve --allow-main")
    assert delivery.main_allowed("/advanced-router-orc --allow-main solve")
    assert not delivery.main_allowed("/advanced-router-orc solve")


@pytest.mark.parametrize(
    "value,valid",
    [("{}", False), ('{"a":1,"a":2}', False), ('{"a":NaN}', False), ('{"a":1}', True)],
)
def test_json_shape(job, value, valid):  # noqa: F811
    run, _, wire = job
    wire.post.return_value = reply(value)
    result = run(
        {"id": "report", "objective": "Return findings", "deliverable": "json-object"}
    )
    assert (result["status"] == "SUCCEEDED") is valid
    assert not result["parent_accepted"]


def test_overlay_integrity(tmp_path):
    db = tmp_path / "ledger.db"
    v = query(db, {"propose_change": {"disabled": ["model:a"]}})["version"]
    query(db, {"approve_version": v}, operator=True)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("UPDATE overlays SET body='{}' WHERE version=?", (v,))
    with pytest.raises(ValueError, match="integrity"):
        query(db, {"activate_version": v}, operator=True)
