"""Isolated admission and receipt tests; no real route is enabled."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from desktop_router.test_managed import child, job, reply, route  # noqa: F401
from router import registry
from router.scheduler import Scheduler


def test_uno_race_and_settlement(tmp_path, monkeypatch):
    db = str(tmp_path / "ledger.db")
    monkeypatch.setattr(registry, "ROUTER_DB", db)
    registry.init_router_db()
    gate = Barrier(6)

    def reserve(alias):
        gate.wait(timeout=5)
        try:
            return Scheduler(db).create_reservation("uno-free", alias, alias)
        except PermissionError:
            return None

    with ThreadPoolExecutor(6) as workers:
        winners = list(filter(None, workers.map(reserve, map(str, range(6)))))
    assert len(winners) == 1
    scheduler = Scheduler(db)
    first = winners[0]["reservation_id"]
    scheduler.claim_dispatch(first)
    scheduler.consume_reservation(first)
    with pytest.raises(PermissionError):
        Scheduler(db).create_reservation("uno-free", "later", "another")


def test_missing_capacity(job):  # noqa: F811
    run, rows, wire = job
    for row in rows:
        row.pop("capacity", None)
    result = run(child(), recover=True)
    assert not result["parent_accepted"]
    wire.post.assert_not_called()


def test_rejection_survives_parent(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [route("first", "koskon"), route("second", "koskon")]
    wire.post.return_value = reply(code=429)
    assert not run(child())["parent_accepted"]
    rows.reverse()
    assert not run(child())["parent_accepted"]
    assert [json.loads(c.args[2])["model"] for c in wire.post.call_args_list] == [
        "first"
    ]


def test_quality_before_inventory_and_complete_receipt(job):  # noqa: F811
    run, rows, wire = job
    for row, score in zip(rows, [70, 95, 100]):
        row["evaluation"] = {
            "cohort": "csv-v1",
            "score": score,
            "source": "paired fixture",
            "capability": "ONE_SHOT_TEXT",
            "method": "ONE_SHOT",
            "valid_until": row["capacity"]["observed_at"] + 120,
        }
    wire.post.return_value = reply(
        usage={"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5}
    )
    result = run(child(), recover=True)
    assert result["parent_accepted"] and result["task_count"] == 1
    (attempt,) = result["task_outputs"]["build"]["attempts"]
    assert (
        attempt["selected_model"]
        == "a"
        == json.loads(wire.post.call_args.args[2])["model"]
    )
    assert attempt["dispatched_alias"] == "a" and attempt["reported_model"] is None
    assert attempt["duration_s"] >= 0
    assert result["coverage"] == {
        "observed": 1,
        "attempted": 1,
        "input": 3,
        "output": 2,
    }
    assert result["usage"]["total_tokens"] == 5


def test_alias_window_and_exhaustion(job, monkeypatch):  # noqa: F811
    from router import capacity

    run, rows, wire = job
    rows[:] = [route(str(n), "koskon") for n in range(6)]
    for row in rows:
        row["shared_quota_group"] = "uno-free"
        row["capacity"]["remaining"] = 2
    clock = rows[0]["capacity"]["observed_at"] + 0.5
    monkeypatch.setattr(capacity, "time", type("Clock", (), {"time": lambda: clock}))
    assert run(child())["parent_accepted"]
    rows.reverse()
    clock += 59.99
    assert not run(child())["parent_accepted"]
    clock += 0.02
    assert run(child())["parent_accepted"]
    clock += 61
    assert not run(child())["parent_accepted"]
    assert wire.post.call_count == 2


def test_ambiguous_hold_across_requests(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [route("a", "koskon")]
    wire.post.side_effect = TimeoutError()
    assert not run(child())["parent_accepted"]
    run(child())
    wire.post.assert_called_once()


def test_main_without_scores_does_not_demote_verified_specialist(job):  # noqa: F811
    run, rows, _ = job
    for row, score in zip(rows[:2], (42, 98)):
        row["evaluation"] = {
            "cohort": "text",
            "score": score,
            "source": "fixture",
            "method": "ONE_SHOT",
            "capability": "ONE_SHOT_TEXT",
            "valid_until": row["capacity"]["observed_at"] + 120,
        }
    assert run(child(), recover=True)["task_outputs"]["build"]["selected_model"] == "a"


@pytest.mark.parametrize(
    "field,value",
    [
        ("access_policy", None),
        ("remaining_tokens", 1),
        ("cooldown", True),
        ("approval_required", True),
    ],
)
def test_restrictive_policy(job, field, value):  # noqa: F811
    run, rows, wire = job
    for row in rows:
        row[field] = value
    assert not run(child(), recover=True)["parent_accepted"]
    wire.post.assert_not_called()
