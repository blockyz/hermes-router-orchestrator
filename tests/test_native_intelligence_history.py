"""Public on-demand native history must remain service-free and read-only."""

import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from desktop_router.native import NativeBinding
from desktop_router.native_bridge import NativeEvidence, NativeExecutionBridge

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "skills/model-intelligence/worker.py"


def invoke(worker, home, request):
    return subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps(request), text=True, capture_output=True, check=False,
        cwd=home, env=dict(os.environ, HERMES_HOME=str(home), PYTHONPATH=""),
    )


def retain_intent(home, model="model-a", attempt="attempt-a"):
    db = home / "advanced-router-runtime/router.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    bridge = NativeExecutionBridge(None, db)
    binding = NativeBinding("job", "task", attempt, "route", "provider", model, "parent")
    bridge._claim(binding)
    return db


def test_public_native_history_fresh_process_preserves_unknown_and_bytes(tmp_path):
    db = retain_intent(tmp_path)
    before = db.read_bytes()
    result = invoke(WORKER, tmp_path, {"native_history": True})
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "AVAILABLE"
    assert report["attempt_count"] == 1
    row, = report["attempts"]
    assert row["binding"]["model"] == "model-a"
    assert row["recorded_state"] == "LAUNCH_INTENT"
    assert row["state"] == "UNKNOWN"
    assert row["input_tokens"] is None and row["output_tokens"] is None
    assert row["api_calls"] is None
    assert row["usage_status"] == "UNKNOWN"
    for direction in ("input", "output"):
        assert row[f"{direction}_tokens_status"] == "UNKNOWN"
        assert row[f"{direction}_tokens_source"] == "NATIVE_PUBLIC_USAGE_UNAVAILABLE"
    assert row["settlement_status"] == "UNKNOWN"
    assert report["quality_score"] == "NOT_PRODUCED"
    assert db.read_bytes() == before
    assert sorted(p.name for p in db.parent.iterdir()) == ["router.db"]


def test_native_history_exact_model_filter(tmp_path):
    db = retain_intent(tmp_path)
    retain_intent(tmp_path, "model-b", "attempt-b")
    before = db.read_bytes()
    for model, expected in (("model-a", 1), ("MODEL-A", 0), ("model-a' OR 1=1 --", 0)):
        result = invoke(WORKER, tmp_path, {"native_history": {"model": model}})
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert report["attempt_count"] == expected
        assert all(row["binding"]["model"] == model for row in report["attempts"])
    assert db.read_bytes() == before


@pytest.mark.parametrize("options", [False, None, "model-a", {"model": ""},
                                     {"model": None}, {"model": 7}, {"extra": True}])
def test_native_history_rejects_invalid_request_without_mutation(tmp_path, options):
    result = invoke(WORKER, tmp_path, {"native_history": options})
    assert result.returncode != 0
    assert "native_history" in result.stderr
    assert not (tmp_path / "advanced-router-runtime").exists()


def test_native_history_missing_db_is_not_created(tmp_path):
    result = invoke(WORKER, tmp_path, {"native_history": True})
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "UNAVAILABLE"
    assert report["attempts"] == []
    assert not (tmp_path / "advanced-router-runtime").exists()


def test_native_history_absent_table_does_not_initialize_schema(tmp_path):
    db = tmp_path / "advanced-router-runtime/router.db"
    db.parent.mkdir()
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE unrelated (value TEXT)")
    before = db.read_bytes()
    result = invoke(WORKER, tmp_path, {"native_history": True})
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "UNAVAILABLE"
    assert db.read_bytes() == before


@pytest.mark.parametrize("missing", ["plugin", "native_bridge.py", "native.py"])
def test_missing_installed_native_modules_are_unavailable(tmp_path, missing):
    # Build only a disposable installed layout, not a live installation/profile.
    home = tmp_path / "home"
    worker = home / "skills/model-intelligence/worker.py"
    worker.parent.mkdir(parents=True)
    shutil.copyfile(WORKER, worker)
    plugin = home / "plugins/advanced-router-orc"
    runtime_router = plugin / "runtime/router"
    runtime_router.mkdir(parents=True)
    for name in ("__init__.py", "intelligence.py", "liveness.py"):
        shutil.copyfile(ROOT / "router" / name, runtime_router / name)
    if missing != "plugin":
        for name in ("native_bridge.py", "native.py"):
            if name != missing:
                shutil.copyfile(ROOT / "desktop_router" / name, plugin / name)
        (plugin / "__init__.py").write_text("raise AssertionError('no hooks')", encoding="utf-8")
    db = retain_intent(home)
    before = db.read_bytes()
    result = invoke(worker, home, {"native_history": True})
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "UNAVAILABLE"
    assert report["reason"] == "Native history modules missing"
    assert report["attempt_count"] == 0 and report["attempts"] == []
    assert report["quality_score"] == "NOT_PRODUCED"
    assert result.stderr == ""
    assert db.read_bytes() == before


@pytest.mark.parametrize("binding,reason", [
    ('{"secret-corrupt-row":', "Native history binding JSON malformed"),
    ('["secret-corrupt-row"]', "Native history binding must be an object"),
    ('"secret-corrupt-row"', "Native history binding must be an object"),
    ('null', "Native history binding must be an object"),
    ('7', "Native history binding must be an object"),
])
@pytest.mark.parametrize("options", [True, {"model": "model-a"}])
def test_corrupt_native_binding_is_bounded_unavailable(tmp_path, binding, reason, options):
    db = retain_intent(tmp_path)
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE native_bridge_attempts SET binding=?", (binding,))
    before = db.read_bytes()
    result = invoke(WORKER, tmp_path, {"native_history": options})
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "UNAVAILABLE"
    assert report["reason"] == reason
    assert report["attempt_count"] == 0 and report["attempts"] == []
    assert report["quality_score"] == "NOT_PRODUCED"
    assert "secret-corrupt-row" not in result.stdout + result.stderr
    assert result.stderr == ""
    assert len(result.stdout) < 700
    assert db.read_bytes() == before
    assert sorted(p.name for p in db.parent.iterdir()) == ["router.db"]


@pytest.mark.parametrize("state", ["SUCCEEDED", "FAILED"])
def test_settled_exhausted_history_roundtrip(tmp_path, state):
    binding = NativeBinding("job", "task", "attempt", "route", "provider", "model-a", "parent")
    handle = {"subagent_id": "child", "provider": binding.provider, "model": binding.model,
              "parent_session_id": binding.parent, "correlation_id": binding.correlation,
              "contract_version": 1}
    service = SimpleNamespace(
        launch=lambda request: handle,
        wait=lambda handle: None,
        result=lambda handle: {"handle": handle, "ready": True, "terminal_state": state,
                               "summary": "private-output", "usage_metadata": {"api_calls": 3}},
    )
    db = tmp_path / "advanced-router-runtime/router.db"
    db.parent.mkdir()
    bridge = NativeExecutionBridge(
        service, db, verifier=lambda *_: True,
        settlement_verifier=lambda b, _: NativeEvidence(b, True, "private-source", "settled-receipt"),
        exhaustion_verifier=lambda b, _: NativeEvidence(b, True, "private-source", "exhausted-receipt"),
    )
    outcome = bridge.run(binding, "private-goal")
    assert outcome.execution_status == state
    assert outcome.settlement_status == "SETTLED"
    assert outcome.exhaustion_status == ("CONFIRMED" if state == "FAILED" else "UNKNOWN")
    assert outcome.result_hash == hashlib.sha256(b"private-output").hexdigest()
    assert len(outcome.settlement_evidence_hash) == 64
    if state == "FAILED":
        assert len(outcome.exhaustion_evidence_hash) == 64
        assert outcome.exhaustion_evidence_hash != outcome.settlement_evidence_hash
    else:
        assert outcome.exhaustion_evidence_hash is None
    expected = bridge.history()[0]
    before = db.read_bytes()
    for options in (True, {"model": "model-a"}):
        result = invoke(WORKER, tmp_path, {"native_history": options})
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert report["status"] == "AVAILABLE" and report["attempt_count"] == 1
        row, = report["attempts"]
        assert row == expected
        assert row["state"] == row["recorded_state"] == state
        assert row["settlement_status"] == outcome.settlement_status
        assert row["exhaustion_status"] == outcome.exhaustion_status
        for field in ("result_hash", "settlement_evidence_hash", "exhaustion_evidence_hash"):
            assert row[field] == getattr(outcome, field)
        assert row["api_calls"] == 3
        assert row["acceptance_status"] == ("VERIFIED" if state == "SUCCEEDED" else "UNVERIFIED")
        assert row["telemetry_coverage"] == row["usage_status"] == "UNKNOWN"
        assert row["input_tokens"] is None and row["output_tokens"] is None
        assert report["quality_score"] == "NOT_PRODUCED"
        assert all(value not in result.stdout for value in (
            "private-output", "private-goal", "private-source", "settled-receipt", "exhausted-receipt"))
        assert db.read_bytes() == before
    assert sorted(p.name for p in db.parent.iterdir()) == ["router.db"]


@pytest.mark.parametrize("installer", ["file", "cli"])
def test_installed_native_history_imports_without_plugin_initialization(
    tmp_path, monkeypatch, installer,
):
    home = tmp_path / "home"
    if installer == "file":
        result = subprocess.run(
            [sys.executable, "-IB", str(ROOT / "desktop_router/install.py")],
            env=dict(os.environ, HERMES_HOME=str(home)),
            capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stderr
    else:
        spec = importlib.util.spec_from_file_location("history_cli_install", ROOT / "scripts/cli_acceptance.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with monkeypatch.context() as patch:
            patch.setattr(cli, "HOME", home)
            patch.setattr(cli.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0))
            cli.provision("hermes", {})
    # Fail loudly if reporting imports the effectful plugin registration module.
    plugin_init = home / "plugins/advanced-router-orc/__init__.py"
    plugin_init.write_text("raise AssertionError('Plugin hooks must not load')", encoding="utf-8")
    db = retain_intent(home)
    before = db.read_bytes()
    worker = home / "skills/model-intelligence/worker.py"
    assert worker.read_bytes() == WORKER.read_bytes()
    first = invoke(worker, home, {"native_history": True})
    second = invoke(worker, home, {"native_history": {"model": "model-a"}})
    assert first.returncode == second.returncode == 0, first.stderr + second.stderr
    assert json.loads(first.stdout) == json.loads(second.stdout)
    filtered = invoke(worker, home, {'native_history': {
        'model': 'model-a', 'job': 'job', 'task': 'task', 'route': 'route', 'provider': 'provider'}})
    assert filtered.returncode == 0, filtered.stderr
    assert json.loads(filtered.stdout) == json.loads(first.stdout)
    assert json.loads(first.stdout)["attempt_count"] == 1
    row, = json.loads(first.stdout)["attempts"]
    assert row["duration_seconds"] is None
    assert row["duration_status"] == "UNKNOWN"
    assert row["duration_source"] == "DURATION_UNAVAILABLE"
    for direction in ("input", "output"):
        assert row[f"{direction}_tokens"] is None
        assert row[f"{direction}_tokens_status"] == "UNKNOWN"
        assert row[f"{direction}_tokens_source"] == "NATIVE_PUBLIC_USAGE_UNAVAILABLE"
    assert db.read_bytes() == before
