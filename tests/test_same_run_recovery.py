"""Disposable-ledger, fresh-process crash tests; no provider/network access."""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def process(home, phase):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run([sys.executable, __file__, str(home), phase],
                          env=env, text=True, capture_output=True, timeout=30, check=False)


def ledger(home, sql):
    with sqlite3.connect(home / "ledger.db") as db:
        return db.execute(sql).fetchall()


@pytest.mark.parametrize("phase", ["reserved", "accepted", "host-report"])
def test_restart_continues_same_run_without_repeating_accepted_children(tmp_path, phase):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    crashed = process(tmp_path, phase)
    assert crashed.returncode == 73, crashed.stderr
    before = ledger(tmp_path, "SELECT id,dispatched_at FROM quota_reservations ORDER BY rowid")
    resumed = process(tmp_path, "resume")
    assert resumed.returncode == 0, resumed.stderr
    report = json.loads(resumed.stdout)
    assert report["parent_accepted"], report
    assert report["joined_output"] == "ok\nok"
    assert report["run_id"] == hashlib.sha256((tmp_path / "identity").read_bytes()).hexdigest()
    assert (tmp_path / "sends").read_text().splitlines() == ["first", "second"]
    after = ledger(tmp_path, "SELECT id,status FROM quota_reservations ORDER BY rowid")
    assert len(after) == 2 and all(status == "CONSUMED" for _, status in after)
    assert after[0][0] == before[0][0]
    for output in report["task_outputs"].values():
        attempt = output["attempts"][0]
        assert attempt["invocation_id"] == attempt["reservation_id"]
        assert attempt["attempt_id"] == attempt["reservation_id"]
    cached = process(tmp_path, "resume")
    assert cached.returncode == 0 and json.loads(cached.stdout) == report
    assert (tmp_path / "sends").read_text().splitlines() == ["first", "second"]


@pytest.mark.parametrize("phase", ["claimed", "sent", "response", "checkpoint-failure"])
def test_restart_never_replays_ambiguous_or_received_call(tmp_path, phase):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    crashed = process(tmp_path, phase)
    assert crashed.returncode == 73, crashed.stderr
    before = ledger(tmp_path, "SELECT id,dispatched_at FROM quota_reservations")
    calls_before = ledger(tmp_path, "SELECT * FROM pool_calls")
    resumed = process(tmp_path, "resume")
    assert resumed.returncode == 0, resumed.stderr
    report = json.loads(resumed.stdout)
    assert not report["parent_accepted"]
    assert report["task_outputs"]["first"]["execution_outcome"] == "unknown", report
    attempt = report["task_outputs"]["first"]["attempts"][0]
    # No new send does not prove the historically claimed call was NOT_SENT.
    assert attempt["adapter_invoked"] is False
    assert attempt["grant_consumed"] is False
    assert attempt["provider_acceptance"] == "UNKNOWN"
    assert report["task_outputs"]["second"]["status"] == "blocked"
    assert ledger(tmp_path, "SELECT id,dispatched_at FROM quota_reservations") == before
    assert ledger(tmp_path, "SELECT * FROM pool_calls") == calls_before
    assert ledger(tmp_path, "SELECT status FROM quota_reservations") == [(
        "CONSUMED" if phase in ("response", "checkpoint-failure") else "UNKNOWN_OUTCOME",)]
    sends = (tmp_path / "sends").read_text().splitlines() if (tmp_path / "sends").exists() else []
    assert sends == ([] if phase == "claimed" else ["first"])


def test_restart_preserves_accepted_child_when_all_routes_revoked(tmp_path):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    assert process(tmp_path, "accepted").returncode == 73
    catalog = tmp_path / "registry.json"
    rows = json.loads(catalog.read_text())
    rows["models"][0]["enabled"] = False
    catalog.write_text(json.dumps(rows))
    resumed = process(tmp_path, "resume")
    assert resumed.returncode == 0, resumed.stderr
    report = json.loads(resumed.stdout)
    assert report["task_outputs"]["first"]["status"] == "success", report
    assert not report["parent_accepted"]
    assert (tmp_path / "sends").read_text().splitlines() == ["first"]


def test_live_executor_prevents_second_run_owner(tmp_path):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    from orchestrator.checkpoints import run_lock
    run = hashlib.sha256((tmp_path / "identity").read_bytes()).hexdigest()
    with run_lock(str(tmp_path / "ledger.db"), run):
        other = process(tmp_path, "resume")
        assert other.returncode == 0, other.stderr
        report = json.loads(other.stdout)
        assert report["status"] == "UNKNOWN"
        assert not (tmp_path / "sends").exists()


def test_restart_rejects_changed_contract_before_send(tmp_path):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    assert process(tmp_path, "reserved").returncode == 73
    before = ledger(tmp_path, "SELECT * FROM quota_reservations")
    result = process(tmp_path, "changed")
    assert result.returncode != 0 and "Host invocation conflict" in result.stderr
    assert ledger(tmp_path, "SELECT * FROM quota_reservations") == before
    assert not (tmp_path / "sends").exists()


@pytest.mark.parametrize("fault", ["claim-write", "pool-write", "checkpoint-bind"])
def test_presend_persistence_failure_is_closed(tmp_path, fault):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    result = process(tmp_path, fault)
    assert result.returncode in (0, 74), result.stderr
    assert not (tmp_path / "sends").exists()
    assert not ledger(tmp_path, "SELECT * FROM quota_reservations WHERE dispatched_at IS NOT NULL")
    assert not ledger(tmp_path, "SELECT * FROM pool_calls")


def main(home, phase):
    from contextlib import closing

    from desktop_router import worker
    from desktop_router.test_managed import child, reply, route
    from orchestrator import operational_slice as engine
    from router import registry

    os.environ.update(HERMES_HOME=str(home), ROUTER_MAIN_MODEL="ordinary")
    os.environ[worker.KEY] = "synthetic-only"
    registry.ROUTER_DB = str(home / "ledger.db")
    registry.REGISTRY_PATH = str(home / "registry.json")
    catalog, cfg = home / "registry.json", home / "config.yaml"
    if not catalog.exists():
        row = route("z", "koskon")
        row["capacity"]["concurrency"] = 1
        catalog.write_text(json.dumps({"models": [row]}))
        cfg.write_text("{}")
    if phase == "host-report":
        registry.init_router_db()
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS host_runs(run TEXT PRIMARY KEY,fingerprint TEXT,report TEXT,context TEXT)")
            db.execute("CREATE TRIGGER reject_report BEFORE UPDATE OF report ON host_runs WHEN NEW.report IS NOT NULL BEGIN SELECT RAISE(ABORT,'report failure'); END")
    if phase == "resume":
        registry.init_router_db()
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            db.execute("DROP TRIGGER IF EXISTS reject_report")
    if phase in ("claim-write", "pool-write", "checkpoint-bind"):
        registry.init_router_db()
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            if phase == "checkpoint-bind":
                from orchestrator.checkpoints import RuntimeCheckpoints
                def fail_bind(self, request):
                    raise sqlite3.OperationalError("checkpoint bind failed")
                RuntimeCheckpoints.bind = fail_bind
            elif phase == "claim-write":
                db.execute("CREATE TRIGGER reject_claim BEFORE UPDATE OF dispatched_at ON quota_reservations WHEN NEW.dispatched_at IS NOT NULL BEGIN SELECT RAISE(ABORT,'claim write failed'); END")
            else:
                db.execute("CREATE TRIGGER reject_pool BEFORE INSERT ON pool_calls BEGIN SELECT RAISE(ABORT,'pool write failed'); END")
    if phase == "reserved":
        def crash(self, rid):
            os._exit(73)
        engine.Scheduler.claim_dispatch = crash
    if phase in ("response", "checkpoint-failure"):
        from orchestrator.checkpoints import RuntimeCheckpoints
        def lost(self, *args):
            os._exit(73)
        RuntimeCheckpoints.save = lost
    if phase == "checkpoint-failure":
        from orchestrator.checkpoints import RuntimeCheckpoints
        def failed_checkpoint(self, *args):
            raise sqlite3.OperationalError("injected postresponse persistence failure")
        RuntimeCheckpoints.save = failed_checkpoint
    if phase == "claimed":
        original_claim = engine.Scheduler.claim_dispatch
        def claimed(self, rid):
            original_claim(self, rid)
            os._exit(73)
        engine.Scheduler.claim_dispatch = claimed
    if phase == "accepted":
        original = worker.RequestRuntime
        def runtime(**kw):
            observer = kw["task_observer"]
            def crash(task, response):
                observer(task, response)
                os._exit(73)
            kw["task_observer"] = crash
            return original(**kw)
        worker.RequestRuntime = runtime

    class Wire:
        def post(self, url, headers, body, timeout):
            payload = json.loads(body)
            task = "first" if "transform first" in json.dumps(payload) else "second"
            with (home / "sends").open("a") as stream:
                stream.write(task + "\n")
            if phase == "sent":
                os._exit(73)
            return reply()

    args = {"task": "join children", "contract": {"tasks": [child("first"),
            child("second", dependencies=["first"])], "joined": "ok\nok"}}
    if phase == "changed":
        args["contract"]["joined"] = "changed"
    try:
        result = worker.execute(args, home, catalog, cfg, {"z"}, Wire(),
                                origin=(home / "identity").read_text())
    except sqlite3.Error:
        if phase == "checkpoint-bind":
            os._exit(74)
        if phase not in ("checkpoint-failure", "host-report"):
            raise
        os._exit(73)
    print(json.dumps(result))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
