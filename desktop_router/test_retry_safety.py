"""Deterministic retry boundaries; fixture transport only, no live providers."""
# ruff: noqa: F811 -- imported pytest fixture is intentionally injected by name.

import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from desktop_router.test_managed import child, job, reply, route  # noqa: F401
from desktop_router.worker import execute
from orchestrator import operational_slice
from router import registry


class BackoffInterrupted(BaseException):
    """Simulate process loss after progress was committed, before another send."""


def invoke(tmp_path, rows, wire):
    """Recreate the worker with the same trusted host invocation identity."""
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))
    return execute(
        {"task": "release", "contract": {"tasks": [child()], "recover": True}},
        tmp_path,
        catalog,
        tmp_path / "config.yaml",
        {row["model_id"] for row in rows},
        wire,
        origin="retry-safety-host-invocation",
    )


def interrupt_backoff(monkeypatch, ordinal=1):
    sleeps = []

    def sleep(delay):
        sleeps.append(delay)
        if len(sleeps) == ordinal:
            raise BackoffInterrupted()

    # Replace only this module's clock; do not patch global time.sleep.
    monkeypatch.setattr(
        operational_slice,
        "time",
        SimpleNamespace(monotonic=operational_slice.time.monotonic, sleep=sleep),
    )
    return sleeps


@pytest.mark.parametrize("ordinal", [1, 2])
def test_restart_during_backoff_preserves_budget_and_lineage(
    job, tmp_path, monkeypatch, ordinal
):
    _, rows, wire = job
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"500":[0.25,0.5],"503":[0.25,0.5]}')
    wire.post.side_effect = [reply(code=503), reply(code=500), reply(code=503), reply()]
    sleeps = interrupt_backoff(monkeypatch, ordinal)
    with pytest.raises(BackoffInterrupted):
        invoke(tmp_path, rows, wire)
    assert wire.post.call_count == ordinal
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT report FROM host_runs").fetchone() == (None,)
        payload = json.loads(db.execute("SELECT payload FROM runtime_progress").fetchone()[0])
        assert len(payload["attempts"]) == ordinal
        assert db.execute("SELECT COUNT(*) FROM managed_receipts").fetchone()[0] == ordinal
        assert db.execute("SELECT DISTINCT status FROM quota_reservations").fetchall() == [("CONSUMED",)]

    result = invoke(tmp_path, rows, wire)
    attempts = result["task_outputs"]["build"]["attempts"]
    assert result["parent_accepted"] and result["retries"] == 2 and result["fallbacks"] == 1
    assert [a["selected_model"] for a in attempts] == ["z", "z", "z", "a"]
    assert [a["kind"] for a in attempts] == ["initial", "retry", "retry", "fallback"]
    assert [a["http_status"] for a in attempts] == [503, 500, 503, 200]
    assert len({a["reservation_id"] for a in attempts}) == wire.post.call_count == 4
    assert sleeps == ([0.25, 0.25, 0.5] if ordinal == 1 else [0.25, 0.5, 0.5])
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        reservations = db.execute(
            "SELECT id,run_id,idempotency_key,status FROM quota_reservations ORDER BY rowid"
        ).fetchall()
        assert [r[2] for r in reservations] == [
            f'{result["run_id"]}:build',
            *[f"recovery/{r[0]}" for r in reservations[:-1]],
        ]
        assert all(r[1] == result["run_id"] and r[3] == "CONSUMED" for r in reservations)
        assert db.execute("SELECT COUNT(*) FROM host_runs").fetchone()[0] == 1
        assert db.execute("SELECT status FROM managed_receipts ORDER BY rowid").fetchall() == [
            (503,), (500,), (503,), (200,)
        ]
    assert invoke(tmp_path, rows, wire) == result
    assert wire.post.call_count == 4  # Completed host delivery must not replay.


def test_pinned_retry_capacity_denial_cannot_use_alias_or_fallback(job, monkeypatch):
    run, rows, wire = job
    rows.insert(1, route("same-pool-alias", "koskon"))
    for row in rows[:2]:
        row["capacity"]["rpm"] = 1
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.25]}')
    sleeps = []
    monkeypatch.setattr(
        operational_slice, "time",
        SimpleNamespace(monotonic=operational_slice.time.monotonic, sleep=sleeps.append),
    )
    wire.post.side_effect = [reply(code=503), reply()]
    result = run(child(), recover=True, wait=False)
    assert not result["parent_accepted"]
    assert sleeps == [0.25]
    assert wire.post.call_count == result["model_calls"] == 1
    assert result["retries"] == result["fallbacks"] == 0
    output = result["task_outputs"]["build"]
    assert output["attempts"][0]["selected_model"] == "z"
    assert output["attempts"][0]["settlement"] == "CONSUMED"
    assert output["recovery_error"]
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT model_id,status FROM quota_reservations").fetchall() == [("z", "CONSUMED")]
        assert db.execute("SELECT status FROM managed_receipts").fetchall() == [(503,)]


def test_retry_exhaustion_excludes_failed_shared_pool_alias(job, monkeypatch):
    run, rows, wire = job
    rows.insert(1, route("same-pool-alias", "koskon"))
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.01]}')
    wire.post.side_effect = [reply(code=503), reply(code=503), reply()]
    result = run(child(), recover=True)
    assert result["parent_accepted"] and result["retries"] == result["fallbacks"] == 1
    attempts = result["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "z", "a"]
    assert [a["quota_identity"] for a in attempts] == ["koskon", "koskon", "wowrouter"]
    assert [json.loads(c.args[2])["model"] for c in wire.post.call_args_list] == ["z", "z", "a"]


def test_pinned_retry_waits_for_shared_capacity_reset(job, monkeypatch):
    from router import capacity

    run, rows, wire = job
    rows.insert(1, route("same-pool-alias", "koskon"))
    for row in rows[:2]:
        row["capacity"]["rpm"] = 1
    wall = [rows[0]["capacity"]["observed_at"] + 0.5]
    monotonic = [100.0]
    sleeps = []

    def sleep(delay):
        sleeps.append(delay)
        wall[0] += delay
        monotonic[0] += delay

    monkeypatch.setattr(capacity, "time", SimpleNamespace(time=lambda: wall[0]))
    monkeypatch.setattr(
        operational_slice, "time",
        SimpleNamespace(monotonic=lambda: monotonic[0], sleep=sleep),
    )
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.25]}')

    def respond(*args):
        if wire.post.call_count == 2:
            assert wall[0] - rows[0]["capacity"]["observed_at"] > 60
        return reply(code=503 if wire.post.call_count == 1 else 200)

    wire.post.side_effect = respond
    result = run(child(), recover=True, wait=True)
    assert result["parent_accepted"] and wire.post.call_count == 2
    assert result["retries"] == 1 and result["fallbacks"] == 0
    assert sleeps[0] == 0.25 and len(sleeps) > 2
    attempts = result["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "z"]
    assert len({a["reservation_id"] for a in attempts}) == 2
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT model_id,status FROM quota_reservations ORDER BY rowid").fetchall() == [
            ("z", "CONSUMED"), ("z", "CONSUMED")
        ]


def test_quota_rejection_on_retry_blocks_shared_alias(job, monkeypatch):
    run, rows, wire = job
    rows.insert(1, route("same-pool-alias", "koskon"))
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.01]}')
    wire.post.side_effect = [reply(code=503), reply(code=429), reply()]
    result = run(child(), recover=True)
    assert result["parent_accepted"] and wire.post.call_count == 3
    assert result["retries"] == result["fallbacks"] == 1
    attempts = result["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "z", "a"]
    assert [a["settlement"] for a in attempts] == ["CONSUMED", "RELEASED", "CONSUMED"]
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT status FROM managed_receipts ORDER BY rowid").fetchall() == [
            (503,), (429,), (200,)
        ]


@pytest.mark.parametrize("tamper", [
    "DELETE FROM managed_receipts",
    "UPDATE managed_receipts SET status=200",
    "DELETE FROM managed_sends",
    "UPDATE managed_sends SET run='other-run'",
    "UPDATE managed_sends SET task='other-task'",
    "UPDATE quota_reservations SET status='UNKNOWN_OUTCOME'",
    "UPDATE quota_reservations SET run_id='other-run'",
    "UPDATE quota_reservations SET model_id='other-model'",
    "UPDATE quota_reservations SET quota_identity='other-pool'",
    "UPDATE quota_reservations SET dispatched_at=NULL",
])
def test_restart_retry_requires_matching_settled_receipt(job, tmp_path, monkeypatch, tamper):
    _, rows, wire = job
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.25]}')
    wire.post.side_effect = [reply(code=503), reply()]
    interrupt_backoff(monkeypatch)
    with pytest.raises(BackoffInterrupted):
        invoke(tmp_path, rows, wire)
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
        db.execute(tamper)
    with pytest.raises(ValueError, match="Unsafe continuation checkpoint|definitive settlement or lineage"):
        invoke(tmp_path, rows, wire)
    assert wire.post.call_count == 1
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT COUNT(*) FROM quota_reservations").fetchone()[0] == 1
        assert db.execute("SELECT report FROM host_runs").fetchone() == (None,)
