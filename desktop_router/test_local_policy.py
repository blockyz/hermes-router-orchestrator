"""Persistent local rolling policies are not upstream balances."""
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pytest

from desktop_router.test_managed import child, job  # noqa: F401
from router import registry
from router.capacity import allocations
from router.liveness import live, snapshot


def test_configured_local_policy_does_not_expire():
    row={'provider':'sealion','shared_quota_group':'sealion','rpm':10,
         'capacity':{'source':'operator:local-ceiling','observed_at':int(time.time())-600,
                     'remaining':10,'rpm':10,'concurrency':1,
                     'allocation_type':'rolling-local'}}
    assert allocations([row])['sealion']['local_policy'] is True
    row['capacity'].pop('allocation_type')
    assert allocations([row])=={}


def test_local_policy_requires_explicit_source():
    row={'provider':'sealion','shared_quota_group':'sealion','rpm':10,
         'capacity':{'source':'','observed_at':0,'remaining':10,'rpm':10,
                     'allocation_type':'rolling-local'}}
    assert allocations([row])=={}


def test_aged_local_policy_reaches_worker_scheduler(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [rows[0]]
    rows[0]["capacity"].update(
        observed_at=int(time.time()) - 600,
        allocation_type="rolling-local",
    )

    result = run(child())

    assert result["parent_accepted"], result
    assert wire.post.call_count == 1
    attempt = result["task_outputs"]["build"]["attempts"][0]
    assert attempt["selected_model"] == rows[0]["model_id"]
    assert attempt["settlement"] == "CONSUMED"
    assert attempt["routing"]["upstream_quota"] == "UNKNOWN"
    state = snapshot()
    assert state["allocations"]["koskon"]["local_policy"] is True
    assert time.time() - state["observed_at"] < 300


@pytest.mark.parametrize("local_policy", [False, None, "true", 1])
def test_aged_nonlocal_projection_is_not_live(job, local_policy):  # noqa: F811
    run, rows, _wire = job
    assert run(child())["parent_accepted"]
    state = snapshot()
    state["allocations"]["koskon"].update(
        observed_at=int(time.time()) - 600, local_policy=local_policy
    )
    assert not live(state, rows[0]["provider"], rows[0]["model_id"])


@pytest.mark.parametrize("change", ["stale", "config", "registry", "future", "binding"])
def test_local_policy_preserves_projection_guards(job, change):  # noqa: F811
    run, rows, _wire = job
    rows[:] = [rows[0]]
    rows[0]["capacity"].update(
        observed_at=int(time.time()) - 600, allocation_type="rolling-local"
    )
    assert run(child())["parent_accepted"]
    state = snapshot()
    if change in ("config", "registry"):
        key = "HERMES_CONFIG" if change == "config" else "ROUTER_PROVIDER_CONFIG"
        Path(os.environ[key]).write_text("changed")
    else:
        if change == "stale":
            state["observed_at"] -= 600
        elif change == "future":
            state["allocations"]["koskon"]["observed_at"] = int(time.time()) + 600
        else:
            state["bindings"][rows[0]["model_id"]] = "unallocated"
        Path(os.environ["HERMES_ROUTE_STATE"]).write_text(json.dumps(state))
    assert not live(snapshot(), rows[0]["provider"], rows[0]["model_id"])


@pytest.mark.parametrize("blocker", ["expired", "rpm", "unknown"])
def test_local_policy_does_not_bypass_capacity(job, blocker):  # noqa: F811
    run, rows, wire = job
    rows[:] = [rows[0]]
    rows[0]["capacity"].update(
        observed_at=int(time.time()) - 600,
        allocation_type="rolling-local",
        rpm=1,
    )
    if blocker == "expired":
        rows[0]["capacity"].pop("allocation_type")
    elif blocker == "unknown":
        wire.post.side_effect = TimeoutError("uncertain send")
        first = run(child())
        assert first["settlement"][0][0] == "UNKNOWN_OUTCOME"
    else:
        assert run(child())["parent_accepted"]
    calls = wire.post.call_count

    result = run(child())

    assert not result["parent_accepted"]
    assert wire.post.call_count == calls
    if blocker == "unknown":
        with closing(sqlite3.connect(registry.ROUTER_DB)) as conn:
            assert conn.execute(
                "SELECT count(*) FROM quota_reservations WHERE status='UNKNOWN_OUTCOME'"
            ).fetchone()[0] == 1
