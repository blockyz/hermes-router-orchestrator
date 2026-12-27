import json

import pytest

from desktop_router.test_managed import child, job  # noqa: F401
from router import registry


def test_versions(job):  # noqa: F811
    from router.intelligence import query

    run, _rows, wire = job

    def q(**req):
        return query(registry.ROUTER_DB, req)

    first = run(child())
    q(register_provider={"provider": "offline", "model_id": "unknown"})
    assert q(inventory=True)["pending"][0]["enabled"] is False

    def propose(policy):
        return q(propose_change=policy)["version"]

    v = propose({"tasks": {"consultation": ["model:a"]}})
    assert q(validate_version=v)["valid"]
    with pytest.raises(ValueError):
        q(activate_version=v)
    with pytest.raises(ValueError):
        q(approve_version=v)
    query(registry.ROUTER_DB, {"approve_version": v}, operator=True)
    query(registry.ROUTER_DB, {"activate_version": v}, operator=True)
    second = run(child())
    assert json.loads(wire.post.call_args.args[2])["model"] == "a"
    query(registry.ROUTER_DB, {"rollback_to": "initial"}, operator=True)
    assert q(inspect_run=second["run_id"])["context"]["policy_version"] == v
    assert q(inspect_run=first["run_id"])["report"] == first
    assert q(evidence_review="a")["samples"] == 1
    assert q(preferences=True)["policy"] == {}
    with pytest.raises(ValueError):
        propose({"enable_protected": True})
    assert run(child())["parent_accepted"]
    assert json.loads(wire.post.call_args.args[2])["model"] == "z"


def test_revocation_during_run(job, monkeypatch):  # noqa: F811
    from orchestrator.operational_slice import Scheduler
    from router.intelligence import query

    run, _, wire = job
    old = Scheduler.claim_dispatch

    def revoke(self, rid):
        db = registry.ROUTER_DB
        v = query(db, {"propose_change": {"disabled": ["provider:koskon"]}})["version"]
        for op in ("approve_version", "activate_version"):
            query(db, {op: v}, operator=True)
        return old(self, rid)

    monkeypatch.setattr(Scheduler, "claim_dispatch", revoke)
    assert not run(child())["parent_accepted"]
    wire.post.assert_not_called()
