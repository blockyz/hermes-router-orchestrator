"""Component evidence with an injected public service, not live qualification."""
import json
import sqlite3
from enum import Enum
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from desktop_router.native import NativeBinding, NativeUnknown
from desktop_router.native_bridge import NativeExecutionBridge


@pytest.fixture
def binding():
    return NativeBinding("job", "task", "attempt", "route", "provider", "model", "parent")


class State(Enum):
    SUCCEEDED = "SUCCEEDED"


class Service:
    def __init__(self):
        self.calls = []
        self.state = State.SUCCEEDED
        self.change = {}

    def launch(self, request):
        self.calls.append(request)
        self.handle = {k: request[k] for k in
                       ("provider", "model", "parent_session_id", "correlation_id")}
        self.handle.update(subagent_id="child", version=1, contract_version=1)
        self.handle.update(self.change)
        return SimpleNamespace(to_dict=lambda: dict(self.handle))

    def wait(self, handle):
        pass

    def result(self, handle):
        return {"handle": dict(self.handle), "ready": True, "terminal_state": self.state,
                "summary": "private output", "usage_metadata": {"api_calls": 3}}


def test_success_intent_before_launch_and_no_payload(tmp_path, binding):
    db = tmp_path / "history.db"
    service = Service()
    original = service.launch

    def launch(request):
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT state FROM native_bridge_attempts").fetchone() == ("LAUNCH_INTENT",)
        return original(request)

    service.launch = launch
    bridge = NativeExecutionBridge(service, db)
    out = bridge.run(binding, "private request", context="private context")
    assert out.execution_status == "SUCCEEDED"
    assert out.summary == "private output"
    assert out.acceptance_status == "UNVERIFIED"
    assert out.fallback_eligible is False
    assert out.telemetry_coverage == "UNKNOWN"
    assert out.api_calls == 3
    assert service.calls[0]["provider"] == binding.provider
    assert service.calls[0]["model"] == binding.model
    assert not {"tools", "max_tokens", "timeout", "workspace"} & service.calls[0].keys()
    history = bridge.history()
    assert history[0]["state"] == "SUCCEEDED"
    assert history[0]["input_tokens"] is None
    assert history[0]["output_tokens"] is None
    assert history[0]["usage_status"] == "UNKNOWN"
    text = json.dumps(history)
    assert all(s not in text for s in ["private request", "private context", "private output", "child"])
    with pytest.raises(NativeUnknown):
        NativeExecutionBridge(service, db).run(binding, "again")
    assert len(service.calls) == 1


@pytest.mark.parametrize("stage", ["launch", "wait", "result"])
@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
def test_unknown_no_replay(tmp_path, binding, stage, error):
    service = Service()
    setattr(service, stage, Mock(side_effect=error("must not persist exception payload")))
    db = tmp_path / "history.db"
    bridge = NativeExecutionBridge(service, db)
    assert bridge.run(binding, "goal").execution_status == "UNKNOWN"
    assert bridge.history()[0]["state"] == "UNKNOWN"
    assert "exception payload" not in json.dumps(bridge.history())
    with pytest.raises(NativeUnknown):
        NativeExecutionBridge(service, db).run(binding, "goal")
    getattr(service, stage).assert_called_once()


@pytest.mark.parametrize("key,value", [("provider", "other"), ("model", "other"),
    ("parent_session_id", "other"), ("correlation_id", "other"),
    ("subagent_id", ""), ("version", None), ("contract_version", None)])
def test_malformed_launch_identity(tmp_path, binding, key, value):
    service = Service()
    service.change[key] = value
    out = NativeExecutionBridge(service, tmp_path / "db").run(binding, "goal")
    assert out.execution_status == "UNKNOWN"
    assert out.summary is None


@pytest.mark.parametrize("key", ["provider", "model", "parent_session_id", "correlation_id",
                                 "subagent_id", "version", "contract_version"])
def test_full_result_identity(tmp_path, binding, key):
    service = Service()
    original = service.result

    def result(handle):
        out = original(handle)
        out["handle"][key] = "substitution"
        return out

    service.result = result
    assert NativeExecutionBridge(service, tmp_path / "db").run(binding, "goal").execution_status == "UNKNOWN"


@pytest.mark.parametrize("state,expected", [("FAILED", "FAILED"), ("CANCELLED", "UNKNOWN"),
                                           ("INTERRUPTED", "UNKNOWN"), ("surprise", "UNKNOWN")])
def test_terminal_states_never_authorize_fallback(tmp_path, binding, state, expected):
    service = Service()
    service.state = state
    out = NativeExecutionBridge(service, tmp_path / "db").run(binding, "goal")
    assert out.execution_status == expected
    assert out.acceptance_status == "UNVERIFIED"
    assert out.fallback_eligible is False
    assert len(service.calls) == 1


def test_persistence_failure_zero_launch(tmp_path, binding):
    service = Service()
    bridge = NativeExecutionBridge(service, tmp_path / "db")
    with sqlite3.connect(bridge.db_path) as db:
        db.execute("DROP TABLE native_bridge_attempts")
    with pytest.raises(sqlite3.Error):
        bridge.run(binding, "goal")
    assert service.calls == []


@pytest.mark.parametrize("verified,expected", [(True, "VERIFIED"), (False, "REJECTED"),
                                              (1, "UNVERIFIED"), (None, "UNVERIFIED")])
def test_acceptance_requires_exact_verifier_result(tmp_path, binding, verified, expected):
    bridge = NativeExecutionBridge(Service(), tmp_path / "db", verifier=lambda *_: verified)
    assert bridge.run(binding, "goal").acceptance_status == expected


def test_verifier_error_is_unverified(tmp_path, binding):
    bridge = NativeExecutionBridge(Service(), tmp_path / "db",
                                   verifier=Mock(side_effect=RuntimeError("secret")))
    out = bridge.run(binding, "goal")
    assert out.execution_status == "SUCCEEDED"
    assert out.acceptance_status == "UNVERIFIED"


def test_result_persistence_failure_retains_fence(tmp_path, binding):
    db = tmp_path / "db"
    service = Service()
    bridge = NativeExecutionBridge(service, db)
    bridge._finish = Mock(side_effect=sqlite3.OperationalError("disk"))
    assert bridge.run(binding, "goal").execution_status == "UNKNOWN"
    restarted = NativeExecutionBridge(service, db)
    assert restarted.history()[0]["state"] == "UNKNOWN"
    with pytest.raises(NativeUnknown):
        restarted.run(binding, "goal")
    assert len(service.calls) == 1


def test_cross_instance_claim_during_launch(tmp_path, binding):
    db = tmp_path / "db"
    first = Service()
    second = Service()
    bridge2 = NativeExecutionBridge(second, db)
    original = first.launch

    def launch(request):
        with pytest.raises(NativeUnknown):
            bridge2.run(binding, "duplicate")
        return original(request)

    first.launch = launch
    assert NativeExecutionBridge(first, db).run(binding, "goal").execution_status == "SUCCEEDED"
    assert len(first.calls) == 1
    assert second.calls == []


def test_trusted_normalization_and_verifier(tmp_path, binding):
    service = Service()
    service.change["provider"] = "normalized"
    verifier = Mock(return_value=True)
    bridge = NativeExecutionBridge(service, tmp_path / "db",
        provider_normalization={"provider": "normalized"}, verifier=verifier)
    assert bridge.run(binding, "goal").acceptance_status == "VERIFIED"
    assert service.calls[0]["provider"] == "provider"
    verifier.assert_called_once()


def test_history_without_service_is_read_only(tmp_path, binding):
    from desktop_router.native_bridge import read_native_history

    db = tmp_path / "db"
    bridge = NativeExecutionBridge(Service(), db)
    bridge._claim(binding)
    before = db.read_bytes()
    row, = read_native_history(db)
    assert row["state"] == "UNKNOWN"
    assert row["recorded_state"] == "LAUNCH_INTENT"
    assert row["binding"]["attempt"] == binding.attempt
    assert row["settlement_status"] == "UNKNOWN"
    assert db.read_bytes() == before


def test_fresh_process_history_cli_is_read_only(tmp_path, binding):
    import subprocess
    import sys

    db = tmp_path / "db"
    NativeExecutionBridge(Service(), db).run(binding, "private request")
    before = db.read_bytes()
    process = subprocess.run(
        [sys.executable, "-m", "desktop_router.native_bridge", "--history", str(db)],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    report = json.loads(process.stdout)
    assert report["attempt_count"] == 1
    assert report["attempts"][0]["state"] == "SUCCEEDED"
    assert report["attempts"][0]["acceptance_status"] == "UNVERIFIED"
    assert "private request" not in process.stdout
    assert "private output" not in process.stdout
    assert db.read_bytes() == before


def test_history_missing_database_does_not_create_it(tmp_path):
    from desktop_router.native_bridge import read_native_history

    db = tmp_path / "absent.db"
    with pytest.raises(sqlite3.OperationalError):
        read_native_history(db)
    assert not db.exists()


def test_restart_unfinished_fence(tmp_path, binding):
    service = Service()
    db = tmp_path / "db"
    bridge = NativeExecutionBridge(service, db)
    bridge._claim(binding)
    restarted = NativeExecutionBridge(service, db)
    assert restarted.history()[0]["state"] == "UNKNOWN"
    assert restarted.history()[0]["recorded_state"] == "LAUNCH_INTENT"
    with pytest.raises(NativeUnknown):
        restarted.run(binding, "goal")
    assert service.calls == []


def evidence(binding, confirmed=True):
    from desktop_router.native_bridge import NativeEvidence

    return NativeEvidence(binding, confirmed, "private authority", "private receipt")


@pytest.mark.parametrize("state", ["SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"])
def test_independent_settlement_evidence(tmp_path, binding, state):
    from desktop_router.native_bridge import read_native_history

    service = Service()
    service.state = state
    settlement = Mock(side_effect=lambda b, r: evidence(b))
    exhaustion = Mock(side_effect=lambda b, r: evidence(b))
    db = tmp_path / "db"
    bridge = NativeExecutionBridge(service, db, settlement_verifier=settlement,
                                   exhaustion_verifier=exhaustion)
    out = bridge.run(binding, "private request")
    assert out.settlement_status == "SETTLED"
    assert out.exhaustion_status == ("CONFIRMED" if state == "FAILED" else "UNKNOWN")
    assert out.fallback_eligible is (state == "FAILED")
    assert out.telemetry_coverage == "UNKNOWN"
    settlement.assert_called_once()
    assert exhaustion.call_count == int(state == "FAILED")
    before = db.read_bytes()
    row, = read_native_history(db)
    assert row["settlement_status"] == out.settlement_status
    assert row["exhaustion_status"] == out.exhaustion_status
    assert len(row["settlement_evidence_hash"]) == 64
    assert "private" not in json.dumps(row)
    assert "child" not in json.dumps(row)
    assert db.read_bytes() == before
    with pytest.raises(NativeUnknown):
        bridge.run(binding, "no replay even when settled")
    assert len(service.calls) == 1


@pytest.mark.parametrize("bad", [None, True, 1, {}, "SETTLED", "raises", "wrong_binding",
                                  "false", "truthy", "blank_source", "blank_reference"])
@pytest.mark.parametrize("which", ["settlement", "exhaustion"])
def test_evidence_failure_closed(tmp_path, binding, bad, which):
    from dataclasses import replace

    service = Service()
    service.state = "FAILED"

    def check(b, result):
        if bad == "raises":
            raise RuntimeError("private failure")
        if bad == "wrong_binding":
            return evidence(replace(b, route="other"))
        if bad == "false":
            return evidence(b, False)
        if bad == "truthy":
            return evidence(b, 1)
        if bad == "blank_source":
            return replace(evidence(b), source=" ")
        if bad == "blank_reference":
            return replace(evidence(b), reference="UNKNOWN")
        return bad

    callbacks = {"settlement_verifier": lambda b, r: evidence(b),
                 "exhaustion_verifier": lambda b, r: evidence(b)}
    callbacks[which + "_verifier"] = check
    bridge = NativeExecutionBridge(service, tmp_path / "db", **callbacks)
    out = bridge.run(binding, "goal")
    assert out.execution_status == "FAILED"
    assert out.fallback_eligible is False
    assert getattr(out, which + "_status") == "UNKNOWN"
    assert "private" not in json.dumps(bridge.history())


@pytest.mark.parametrize("which", ["settlement_verifier", "exhaustion_verifier"])
def test_callback_configuration_checked_before_launch(tmp_path, binding, which):
    service = Service()
    with pytest.raises(TypeError):
        NativeExecutionBridge(service, tmp_path / "db", **{which: True})
    assert service.calls == []


def test_unready_result_cannot_use_evidence(tmp_path, binding):
    service = Service()
    original = service.result
    service.result = lambda h: dict(original(h), ready=False)
    callback = Mock(side_effect=lambda b, r: evidence(b))
    out = NativeExecutionBridge(service, tmp_path / "db", settlement_verifier=callback,
                                exhaustion_verifier=callback).run(binding, "goal")
    assert out.settlement_status == "UNKNOWN"
    assert out.exhaustion_status == "UNKNOWN"
    assert out.fallback_eligible is False
    callback.assert_not_called()


@pytest.mark.parametrize("missing", ["settlement_verifier", "exhaustion_verifier", "both"])
def test_missing_evidence_cannot_infer_exhaustion(tmp_path, binding, missing):
    service = Service()
    service.state = "FAILED"
    original = service.result
    service.result = lambda h: dict(original(h), settlement_status="SETTLED",
                                    exhaustion_status="CONFIRMED", fallback_eligible=True)
    callbacks = {"settlement_verifier": lambda b, r: evidence(b),
                 "exhaustion_verifier": lambda b, r: evidence(b)}
    if missing == "both":
        callbacks.clear()
    else:
        callbacks.pop(missing)
    bridge = NativeExecutionBridge(service, tmp_path / "db", **callbacks)
    out = bridge.run(binding, "goal")
    assert out.fallback_eligible is False
    assert out.exhaustion_status == "UNKNOWN"
    assert out.settlement_status == ("SETTLED" if missing == "exhaustion_verifier" else "UNKNOWN")
    assert len(service.calls) == 1


def test_evidence_persistence_failure_never_returns_fallback_permission(tmp_path, binding):
    service = Service()
    service.state = "FAILED"
    bridge = NativeExecutionBridge(service, tmp_path / "db",
                                   settlement_verifier=lambda b, r: evidence(b),
                                   exhaustion_verifier=lambda b, r: evidence(b))
    bridge._finish = Mock(side_effect=sqlite3.OperationalError("private disk error"))
    out = bridge.run(binding, "goal")
    assert out.execution_status == out.settlement_status == out.exhaustion_status == "UNKNOWN"
    assert out.fallback_eligible is False
    assert bridge.history()[0]["recorded_state"] == "LAUNCH_INTENT"
    with pytest.raises(NativeUnknown):
        bridge.run(binding, "no replay")
    assert len(service.calls) == 1


def test_legacy_history_additive_migration(tmp_path, binding):
    from desktop_router.native_bridge import read_native_history

    db = tmp_path / "db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE native_bridge_attempts (correlation TEXT PRIMARY KEY, "
                     "binding TEXT NOT NULL, state TEXT NOT NULL, created_at REAL NOT NULL, "
                     "updated_at REAL NOT NULL, finished_at REAL, native_state TEXT, "
                     "result_hash TEXT, api_calls INTEGER, input_tokens INTEGER, output_tokens INTEGER, "
                     "usage_status TEXT NOT NULL DEFAULT 'UNKNOWN', "
                     "acceptance_status TEXT NOT NULL DEFAULT 'UNVERIFIED')")
        conn.execute("INSERT INTO native_bridge_attempts "
                     "(correlation,binding,state,created_at,updated_at) VALUES('legacy','{}','FAILED',1,1)")
    before = db.read_bytes()
    row, = read_native_history(db)
    assert row["settlement_status"] == row["exhaustion_status"] == "UNKNOWN"
    assert db.read_bytes() == before
    bridge = NativeExecutionBridge(Service(), db)
    row, = bridge.history()
    assert row["correlation"] == "legacy"
    assert row["settlement_evidence_hash"] is None
    assert row["exhaustion_status"] == "UNKNOWN"
    bridge.run(binding, "goal")
    assert len(bridge.history()) == 2
