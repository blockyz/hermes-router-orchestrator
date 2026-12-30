"""Fresh-process fallback restart proof, synthetic transport only."""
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
    return subprocess.run([sys.executable, __file__, str(home), phase],
                          env=dict(os.environ, PYTHONPATH=str(ROOT)), capture_output=True,
                          text=True, timeout=40, check=False)


@pytest.mark.parametrize("phase", ["fallback-ready", "fallback-reserved", "fallback-sent", "server-ready"])
def test_interrupted_fallback_keeps_lineage_and_never_replays(tmp_path, phase):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    crashed = process(tmp_path, phase)
    assert crashed.returncode == 73, crashed.stderr
    with sqlite3.connect(tmp_path / "ledger.db") as db:
        before = db.execute("SELECT id,status FROM quota_reservations ORDER BY rowid").fetchall()
    resumed = process(tmp_path, "resume")
    assert resumed.returncode == 0, resumed.stderr
    report = json.loads(resumed.stdout)
    attempts = report["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "a"], report
    assert attempts[0]["reservation_id"] == before[0][0]
    assert attempts[1]["kind"] == "fallback"
    assert report["run_id"] == hashlib.sha256((tmp_path / "identity").read_bytes()).hexdigest()
    assert (tmp_path / "sends").read_text().splitlines() == ["z", "a"]
    assert report["parent_accepted"] is (phase != "fallback-sent")
    if phase != "fallback-sent":
        assert attempts[1]["grant_consumed"] is True
        assert attempts[1]["reservation_id"] != attempts[0]["reservation_id"]
    else:
        assert attempts[1]["provider_acceptance"] == "UNKNOWN"
    with sqlite3.connect(tmp_path / "ledger.db") as db:
        after = db.execute("SELECT id,status FROM quota_reservations ORDER BY rowid").fetchall()
    assert len(after) == 2
    assert after[0] == before[0]
    cached = process(tmp_path, "resume")
    assert cached.returncode == 0 and json.loads(cached.stdout) == report
    assert (tmp_path / "sends").read_text().splitlines() == ["z", "a"]


@pytest.mark.parametrize("fault", ["revoked", "ambiguous", "write-failed"])
def test_fallback_progress_cannot_bypass_evidence_or_admission(tmp_path, fault):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    if fault == "write-failed":
        result = process(tmp_path, fault)
        assert result.returncode != 0 and "progress write failed" in result.stderr
        assert (tmp_path / "sends").read_text().splitlines() == ["z"]
        resumed = process(tmp_path, "resume")
        assert resumed.returncode == 0 and not json.loads(resumed.stdout)["parent_accepted"]
    else:
        assert process(tmp_path, "fallback-ready").returncode == 73
        if fault == "revoked":
            catalog = tmp_path / "registry.json"
            rows = json.loads(catalog.read_text())
            rows["models"][1]["enabled"] = False
            catalog.write_text(json.dumps(rows))
            resumed = process(tmp_path, "resume")
            assert resumed.returncode == 0
            report = json.loads(resumed.stdout)
            assert not report["parent_accepted"]
            assert len(report["task_outputs"]["build"]["attempts"]) == 1
        else:
            with sqlite3.connect(tmp_path / "ledger.db") as db:
                db.execute("UPDATE quota_reservations SET status='UNKNOWN_OUTCOME'")
            resumed = process(tmp_path, "resume")
            assert resumed.returncode != 0 and "lacks definitive settlement" in resumed.stderr
    assert (tmp_path / "sends").read_text().splitlines() == ["z"]


def test_active_tool_session_stays_fenced_after_crash(tmp_path):
    (tmp_path / "identity").write_text(uuid.uuid4().hex)
    crashed = process(tmp_path, "tool-completed")
    assert crashed.returncode == 73, crashed.stderr
    assert (tmp_path / "tools").read_text() == "completed\n"
    resumed = process(tmp_path, "resume-tool")
    assert resumed.returncode == 0, resumed.stderr
    report = json.loads(resumed.stdout)
    assert not report["parent_accepted"]
    assert report["task_outputs"]["fix"]["execution_outcome"] == "unknown"
    assert (tmp_path / "sends").read_text().splitlines() == ["z"]
    assert (tmp_path / "tools").read_text() == "completed\n"


def main(home, phase):
    from desktop_router import worker
    from desktop_router.test_managed import child, reply, route
    from router import registry

    os.environ.update(HERMES_HOME=str(home), ROUTER_MAIN_MODEL="ordinary")
    os.environ[worker.KEY] = "synthetic-only"
    registry.ROUTER_DB = str(home / "ledger.db")
    registry.REGISTRY_PATH = str(home / "registry.json")
    catalog, cfg = home / "registry.json", home / "config.yaml"
    if not catalog.exists():
        catalog.write_text(json.dumps({"models": [route("z", "koskon"), route("a", "wowrouter")]}))
        cfg.write_text("{}")
    if phase == "write-failed":
        from orchestrator.checkpoints import RuntimeCheckpoints
        def fail_progress(self, *args):
            raise sqlite3.OperationalError("progress write failed")
        RuntimeCheckpoints.save_progress = fail_progress
    from router.recovery import Scheduler as RecoveryScheduler
    original = RecoveryScheduler.schedule

    def schedule(self, *args):
        if phase in ("fallback-ready", "server-ready") and getattr(self, "excluded", None):
            os._exit(73)
        return original(self, *args)
    RecoveryScheduler.schedule = schedule
    claim = RecoveryScheduler.claim_dispatch

    def claim_dispatch(self, rid):
        if phase == "fallback-reserved" and getattr(self, "excluded", None):
            os._exit(73)
        return claim(self, rid)
    RecoveryScheduler.claim_dispatch = claim_dispatch

    class Wire:
        def post(self, url, headers, body, timeout):
            model = json.loads(body)["model"]
            with (home / "sends").open("a") as stream:
                stream.write(model + "\n")
            if phase == "fallback-sent" and model == "a":
                os._exit(73)
            return reply(code=(503 if phase == "server-ready" else 429) if model == "z" else 200)

    args = {"task": "release", "contract": {"tasks": [child()], "recover": True}}
    if phase in ("tool-completed", "resume-tool"):
        from desktop_router.test_workspace import BAD, FIX
        from orchestrator.agentic import Conversation
        root = home / "cache/scratch/router-fix"
        if not root.exists():
            root.mkdir(parents=True)
            (root / "source.py").write_text(BAD)
        args = {"task": "release", "contract": {"tasks": [{"id": "fix", "objective": "repair inclusive",
                "workspace": {"root": str(root), "allowed": ["source.py", "tests.json"],
                "prohibited": "all other paths", "command": "python-cases", "function": "inclusive",
                "cases": [[1, [1]], [2, [1, 2]]], "constraints": "pure integer function",
                "evidence": "changes and tests"}}]}}
        catalog.write_text(json.dumps({"models": [route("z", "koskon", "AGENTIC")]}))
        execute_tools = Conversation.execute
        def tool_checkpoint(self, *args):
            execute_tools(self, *args)
            with (home / "tools").open("a") as stream:
                stream.write("completed\n")
            if phase == "tool-completed":
                os._exit(73)
        Conversation.execute = tool_checkpoint
        def tool_post(self, url, headers, body, timeout):
            with (home / "sends").open("a") as stream:
                stream.write("z\n")
            return reply(None, calls=[{"type": "function", "id": "check1", "function": {
                "name": "check_fix", "arguments": json.dumps({"source": FIX})}}])
        Wire.post = tool_post
    result = worker.execute(args,
                            home, catalog, cfg, {"z", "a"}, Wire(),
                            origin=(home / "identity").read_text())
    print(json.dumps(result))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
