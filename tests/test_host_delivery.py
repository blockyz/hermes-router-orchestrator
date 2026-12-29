"""Host final eligibility against real Worker transactions, not synthetic receipts."""

import json
import sqlite3
from contextlib import closing

import pytest

from desktop_router import delivery as gate
from desktop_router.test_managed import child, job  # noqa: F401
from desktop_router.worker import execute


@pytest.mark.parametrize(
    "fault",
    [
        "success",
        "unverified",
        "wrong_session",
        "wrong_turn",
        "wrong_contract",
        "lost_record",
        "grant",
        "send",
        "claim",
        "unknown",
        "empty",
        "gate",
        "missing_db",
        "duplicate",
        "grant_overcount",
        "route_mismatch",
    ],
)
def test_durable_delivery(job, tmp_path, monkeypatch, fault):  # noqa: F811
    _, rows, wire = job
    path = tmp_path / "ledger.db"
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))
    args = {"task": "release", "contract": {"tasks": [child()]}}
    turn = gate.Turn(
        None,
        "s" if fault != "wrong_session" else "other",
        "t" if fault != "wrong_turn" else "other",
        path,
    )
    turn.receipt = execute(
        args,
        tmp_path,
        catalog,
        tmp_path / "config.yaml",
        {row["model_id"] for row in rows},
        wire,
        origin=json.dumps(["s", "t"]),
    )
    turn.invocation = args
    turn.fingerprint = gate.digest(json.dumps(args, sort_keys=True))
    if fault == "wrong_contract":
        turn.fingerprint = "different"
    if fault == "missing_db":
        turn.db = tmp_path / "absent.db"
    if fault == "gate":
        monkeypatch.setattr(gate, "validate", lambda *a: 1 / 0)
    updates = {
        "lost_record": "DELETE FROM host_runs",
        "grant_overcount": "UPDATE grants SET calls_used=2,max_calls=2 WHERE calls_used=1",
        "grant": "UPDATE grants SET calls_used=0",
        "send": "DELETE FROM managed_sends",
        "claim": "UPDATE quota_reservations SET dispatched_at=NULL",
        "unknown": 'UPDATE quota_reservations SET status="RESERVED"',
        "duplicate": "INSERT INTO managed_sends SELECT 'extra',run,task,grant_id FROM managed_sends",
    }
    with closing(sqlite3.connect(path)) as db, db:
        if fault in updates:
            db.execute(updates[fault])
        if fault == "route_mismatch":
            turn.receipt["task_outputs"]["build"]["selected_model"] = "other"
            db.execute("UPDATE host_runs SET report=?", (json.dumps(turn.receipt),))
        if fault in ("unverified", "empty"):
            out = turn.receipt["task_outputs"]["build"]
            if fault == "unverified":
                out["acceptance_outcome"] = "UNVERIFIED"
            else:
                out["content"] = ""
            db.execute("UPDATE host_runs SET report=?", (json.dumps(turn.receipt),))
    assert turn.finish() == (
        "ok" if fault in ("success", "unverified") else gate.UNKNOWN
    )
    assert wire.post.call_count == 1
    assert not (tmp_path / "absent.db").exists()