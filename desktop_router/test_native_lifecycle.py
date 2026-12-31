"""Offline contracts for the native lifecycle adapter; never calls a provider."""
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest

from desktop_router.native import (
    NativeBinding,
    NativeCoverage,
    NativeIntegration,
    NativeLifecycleAdapter,
    NativeUnavailable,
    NativeUnknown,
)


def test_missing_wire_integration_blocks_before_launch(tmp_path):
    service = SimpleNamespace(launch=lambda request: pytest.fail("unsafe launch"))
    adapter = NativeLifecycleAdapter(service, tmp_path / "native.db")
    with pytest.raises(NativeUnavailable, match="per-wire.*fallback"):
        adapter.launch(NativeBinding("job", "task", "attempt", "route", "provider", "model", "parent"), "goal")

@pytest.fixture
def native(tmp_path):
    events = []
    binding = NativeBinding("job", "task", "attempt", "route", "provider", "model", "parent")

    class Service:
        error = None
        state = "SUCCEEDED"
        ready = True
        mismatch = False

        def launch(self, request):
            events.append("launch")
            self.request = request
            if self.error:
                raise self.error
            self.handle = {"provider": request["provider"], "model": request["model"],
                                       "parent_session_id": request["parent_session_id"],
                                       "correlation_id": request["correlation_id"], "subagent_id": "child"}
            if self.mismatch:
                self.handle["provider"] = "unexpected-provider"
            return self.handle

        def wait(self, handle):
            assert handle == self.handle
            events.append("wait")
            return SimpleNamespace(completed=True)

        def result(self, handle):
            assert handle == self.handle
            return SimpleNamespace(handle=handle, terminal_state=self.state, ready=self.ready,
                                   summary="native output", error_classification="NATIVE_ERROR",
                                   usage_metadata={})

        def cancel(self, handle, *, reason):
            events.append(("cancel", reason))
            return SimpleNamespace(accepted=True, state="CANCEL_REQUESTED")

    class Guard:
        settled = False
        fully_settled = True

        def settlement_complete(self, result):
            return self.fully_settled

        def bind_handle(self, handle):
            events.append("bind")

        def exhausted(self, result):
            return self.settled

    service, guard = Service(), Guard()
    coverage = NativeCoverage("reviewed-build-and-route-evidence", "supported-wire-seam",
                              "SCHEDULER_AFTER_NATIVE_EXHAUSTION", frozenset({"AGENTIC"}))

    @contextmanager
    def install(service, binding):
        events.append("arm")
        try:
            yield guard
        finally:
            events.append("disarm")

    integration = NativeIntegration(lambda service, binding: coverage, install)
    adapter = NativeLifecycleAdapter(service, tmp_path / "native.db", integration)
    return SimpleNamespace(adapter=adapter, service=service, guard=guard, binding=binding,
                           integration=integration, coverage=coverage, events=events)


def test_native_lifecycle_preserves_unrestricted_request(native):
    n = native
    outcome = n.adapter.run(n.binding, "research " * 3000, context="original inputs")
    assert outcome.result.summary == "native output"
    assert not outcome.fallback_eligible
    assert n.events == ["arm", "launch", "bind", "wait", "disarm"]
    assert set(n.service.request) == {"goal", "context", "role", "model", "provider",
                                     "parent_session_id", "correlation_id", "metadata"}
    assert n.service.request["model"] == n.binding.model
    assert n.service.request["provider"] == n.binding.provider
    assert n.service.request["context"] == "original inputs"
    assert len(n.service.request["goal"]) > 16000


@pytest.mark.parametrize("settled", [False, True])
def test_only_trusted_exhaustion_enables_scheduler_review(native, settled):
    n = native
    n.service.state = "FAILED"
    n.guard.settled = settled
    outcome = n.adapter.run(n.binding, "goal")
    assert outcome.fallback_eligible is settled
    assert outcome.result.terminal_state == "FAILED"
    assert outcome.result.error_classification == "NATIVE_ERROR"
    assert n.events.count("launch") == 1


@pytest.mark.parametrize("kind", ["bool", "json", "coverage", "mode"])
def test_untrusted_or_incomplete_integration_rejected(native, kind):
    n = native
    if kind == "bool":
        n.adapter.integration = True
    elif kind == "json":
        n.adapter.integration = {"verified": True}
    else:
        coverage = replace(n.coverage, physical_send_boundary="") if kind == "coverage" else replace(n.coverage, modes=frozenset())
        n.adapter.integration = NativeIntegration(lambda service, binding: coverage, n.integration.install)
    with pytest.raises(NativeUnavailable):
        n.adapter.launch(n.binding, "goal")
    assert n.events == []


def test_cancel_does_not_release_guard(native):
    n = native
    n.adapter.launch(n.binding, "goal")
    assert n.adapter.cancel(n.binding, reason="user stopped").state == "CANCEL_REQUESTED"
    assert "disarm" not in n.events
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "goal")
    n.service.state = "CANCELLED"
    assert not n.adapter.result(n.binding).fallback_eligible


def test_restart_never_relaunches_same_attempt(native):
    n = native
    n.adapter.launch(n.binding, "goal")
    restarted = NativeLifecycleAdapter(n.service, n.adapter.db_path, n.integration)
    with pytest.raises(NativeUnknown):
        restarted.launch(n.binding, "goal")
    with pytest.raises(NativeUnknown, match="restart"):
        restarted.wait(n.binding)
    assert n.events.count("launch") == 1
    n.adapter.result(n.binding)


def test_launch_error_does_not_unarm_possible_child(native):
    n = native
    n.service.error = ValueError("native provider unavailable")
    with pytest.raises(ValueError, match="native provider unavailable"):
        n.adapter.launch(n.binding, "goal")
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "goal")
    assert n.events == ["arm", "launch"]


def test_provider_mismatch_does_not_unarm_possible_child(native):
    n = native
    n.service.mismatch = True
    with pytest.raises(NativeUnknown, match="mismatch"):
        n.adapter.launch(n.binding, "goal")
    assert n.events == ["arm", "launch"]


def test_not_ready_retains_guard(native):
    n = native
    n.adapter.launch(n.binding, "goal")
    n.service.ready = False
    assert not n.adapter.result(n.binding).fallback_eligible
    assert "disarm" not in n.events
    n.service.ready = True
    n.adapter.result(n.binding)


def test_ready_unknown_retains_guard(native):
    n = native
    n.adapter.launch(n.binding, "goal")
    n.service.state = "UNKNOWN"
    assert not n.adapter.result(n.binding).fallback_eligible
    assert "disarm" not in n.events


def test_ledger_failure_prevents_launch(native):
    n = native
    n.adapter.db_path += "/missing-parent/db"
    import sqlite3
    with pytest.raises(sqlite3.OperationalError):
        n.adapter.launch(n.binding, "goal")
    assert n.events == []


def test_completed_attempt_cannot_launch_again(native):
    n = native
    n.adapter.run(n.binding, "goal")
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "different objective")
    assert n.events.count("launch") == 1


@pytest.mark.parametrize("field", ["provider", "model", "route", "parent", "attempt"])
def test_unknown_identities_are_not_bindings(field):
    binding = NativeBinding("job", "task", "attempt", "route", "provider", "model", "parent")
    with pytest.raises(ValueError, match="identities"):
        replace(binding, **{field: " UNKNOWN "})


def test_installed_public_api_import_and_signature():
    """Read-only supplemental API compatibility check, not CLI acceptance."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(os.environ.get("HERMES_NATIVE_SOURCE", "C:/Program Files/WindowsApps/"
                "NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/"
                "app/resources/agent-payload/hermes-agent"))
    if not (root / "agent/subagent_lifecycle.py").is_file():
        pytest.skip("Installed Hermes source absent; set HERMES_NATIVE_SOURCE for API smoke check")
    code = """
import inspect, sys
sys.path.insert(0, sys.argv[1])
from agent.subagent_lifecycle import SubagentLaunchRequest, SubagentLifecycleService
assert inspect.getfile(SubagentLifecycleService).startswith(sys.argv[1])
request = SubagentLaunchRequest(goal='goal', model='model', provider='provider',
    parent_session_id='parent', correlation_id='correlation', metadata={'router': {}})
assert request.timeout_seconds is None and request.working_directory is None
for name, fields in {'launch': ['self', 'request'], 'wait': ['self', 'handle', 'timeout_seconds'],
                     'result': ['self', 'handle'], 'cancel': ['self', 'handle', 'reason']}.items():
    assert list(inspect.signature(getattr(SubagentLifecycleService, name)).parameters) == fields
# Missing parent must fail without child/provider construction.
service = SubagentLifecycleService(lambda: None)
try:
    service.launch(request)
except ValueError as exc:
    assert 'No active Hermes parent' in str(exc)
else:
    raise AssertionError('Missing-parent launch accepted')
print('installed public lifecycle import/signatures and no-parent rejection verified')
"""
    proc = subprocess.run([sys.executable, "-B", "-c", code, str(root)],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "verified" in proc.stdout

@pytest.mark.parametrize("state", ["SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"])
def test_terminal_child_does_not_release_unsettled_wire_guard(native, state):
    n = native
    n.service.state = state
    n.guard.fully_settled = False
    n.guard.settled = True
    n.adapter.launch(n.binding, "goal")
    outcome = n.adapter.result(n.binding)
    assert outcome.result.terminal_state == state
    assert not outcome.fallback_eligible
    assert outcome.settlement_status == "UNKNOWN"
    assert not outcome.acceptance_ready
    assert "disarm" not in n.events
    n.guard.fully_settled = True
    n.adapter.result(n.binding)
    assert "disarm" in n.events


def test_missing_settlement_callback_blocks_before_native_launch(native):
    n = native
    n.guard.settlement_complete = None
    with pytest.raises(NativeUnavailable, match="settlement"):
        n.adapter.launch(n.binding, "goal")
    assert "launch" not in n.events

@pytest.mark.parametrize("child", [None, "", "  ", " UNKNOWN ", 3])
def test_launch_requires_meaningful_child_identity(native, child):
    n = native
    launch = n.service.launch

    def malformed(request):
        handle = launch(request)
        handle["subagent_id"] = child
        return handle

    n.service.launch = malformed
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "goal")
    assert "disarm" not in n.events


@pytest.mark.parametrize("change", [{"subagent_id": "different"}, {"version": 2}])
def test_result_must_match_exact_launched_handle(native, change):
    n = native
    n.adapter.launch(n.binding, "goal")
    result = n.service.result

    def wrong(handle):
        value = result(handle)
        value.handle = {**handle, **change}
        return value

    n.service.result = wrong
    with pytest.raises(NativeUnknown):
        n.adapter.result(n.binding)
    assert "disarm" not in n.events


def test_settled_success_explicitly_ready_for_acceptance(native):
    outcome = native.adapter.run(native.binding, "goal")
    assert outcome.acceptance_ready is True
    assert outcome.settlement_status == "COMPLETE"

@pytest.mark.parametrize("state", ["SUCCEEDED", "FAILED"])
def test_teardown_failure_is_quarantined_without_repeat_exit(native, state):
    import sqlite3

    n = native
    exits = []
    n.service.state = state
    n.guard.settled = True

    class Scope:
        def __enter__(self):
            return n.guard

        def __exit__(self, *args):
            with sqlite3.connect(n.adapter.db_path) as db:
                persisted = db.execute("SELECT state FROM native_lifecycle_attempts").fetchone()[0]
            exits.append(persisted)
            raise RuntimeError("uncertain teardown")

    n.adapter.integration = NativeIntegration(n.integration.verify, lambda *_: Scope())
    n.adapter.launch(n.binding, "goal")
    with pytest.raises(NativeUnknown, match="finaliz"):
        n.adapter.result(n.binding)
    assert exits == ["FINALIZING"]
    with pytest.raises(NativeUnknown):
        n.adapter.result(n.binding)
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "goal")
    assert exits == ["FINALIZING"]


def test_update_missing_fence_never_releases_guard(native):
    import sqlite3

    n = native
    n.adapter.launch(n.binding, "goal")
    with sqlite3.connect(n.adapter.db_path) as db:
        db.execute("DELETE FROM native_lifecycle_attempts")
    with pytest.raises(NativeUnknown, match="fence"):
        n.adapter.result(n.binding)
    assert "disarm" not in n.events


def test_durable_minimal_history_survives_restart_without_payload(native):
    from pathlib import Path

    n = native
    n.service.state = "FAILED"
    n.guard.settled = True
    n.adapter.run(n.binding, "secret goal", context="secret context")
    restarted = NativeLifecycleAdapter(n.service, n.adapter.db_path, n.integration)
    before = Path(n.adapter.db_path).read_bytes()
    rows = restarted.history()
    assert len(rows) == 1
    row = rows[0]
    assert row.binding == n.binding
    assert row.state == "FAILED"
    assert row.native_state == "FAILED"
    assert row.settlement_status == "COMPLETE"
    assert row.exhaustion_status == "CONFIRMED"
    assert row.fallback_review_eligible is True
    assert row.acceptance_ready is False
    assert row.failure_classification == "NATIVE_ERROR"
    assert row.created_at <= row.updated_at
    assert row.finished_at is not None
    assert row.duration_seconds >= 0
    assert Path(n.adapter.db_path).read_bytes() == before
    raw = before.decode("utf-8", errors="ignore")
    for secret in ["secret goal", "secret context", "native output", "usage_metadata"]:
        assert secret not in raw
    with pytest.raises(NativeUnknown):
        restarted.launch(n.binding, "not permitted by history")


def test_existing_schema_migrates_conservatively(tmp_path):
    import json
    import sqlite3
    from dataclasses import asdict

    path = tmp_path / "legacy.db"
    binding = NativeBinding("j", "t", "a", "r", "p", "m", "parent")
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE native_lifecycle_attempts (correlation TEXT PRIMARY KEY, "
                   "binding TEXT NOT NULL, state TEXT NOT NULL, handle TEXT)")
        db.execute("INSERT INTO native_lifecycle_attempts VALUES(?,?,?,NULL)",
                   (binding.correlation, json.dumps(asdict(binding)), "SUCCEEDED"))
    adapter = NativeLifecycleAdapter(None, path)
    row, = adapter.history()
    assert row.binding == binding
    assert row.state == "SUCCEEDED"
    assert row.settlement_status == "UNKNOWN"
    assert row.exhaustion_status == "UNKNOWN"
    assert not row.acceptance_ready and not row.fallback_review_eligible
    assert row.created_at is None and row.duration_seconds is None

@pytest.mark.parametrize("callback", ["settlement_complete", "exhausted"])
def test_callback_failure_records_unknown_without_releasing_guard(native, callback):
    n = native
    n.service.state = "FAILED"

    def fail(result):
        raise RuntimeError("private error text")

    setattr(n.guard, callback, fail)
    n.adapter.launch(n.binding, "goal")
    with pytest.raises(NativeUnknown):
        n.adapter.result(n.binding)
    row, = n.adapter.history()
    assert row.state == "UNKNOWN"
    assert not row.acceptance_ready and not row.fallback_review_eligible
    assert "disarm" not in n.events


@pytest.mark.parametrize("value", [1, "true", [], object()])
@pytest.mark.parametrize("callback", ["settlement_complete", "exhausted"])
def test_callbacks_require_exact_true(native, callback, value):
    n = native
    n.service.state = "FAILED"
    setattr(n.guard, callback, lambda result: value)
    outcome = n.adapter.run(n.binding, "goal")
    assert not outcome.fallback_eligible and not outcome.acceptance_ready
    assert ("disarm" in n.events) is (callback == "exhausted")


def test_two_instances_race_same_attempt_launches_once(native):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    n = native
    other = NativeLifecycleAdapter(n.service, n.adapter.db_path, n.integration)
    barrier = Barrier(2)

    def launch(adapter):
        barrier.wait(timeout=5)
        try:
            adapter.launch(n.binding, "goal")
            return "launched"
        except NativeUnknown:
            return "fenced"

    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(launch, adapter) for adapter in (n.adapter, other)]
        assert sorted(f.result(timeout=10) for f in futures) == ["fenced", "launched"]
    assert n.events.count("launch") == 1
    owner = n.adapter if n.adapter._active else other
    owner.result(n.binding)

@pytest.mark.parametrize("change", ["remove_version", "mutate_child", "capability"])
def test_result_identity_uses_immutable_full_launch_snapshot(native, change):
    n = native
    launch = n.service.launch

    def versioned(request):
        handle = launch(request)
        handle.update(contract_version=1, capability="private-capability")
        return handle

    n.service.launch = versioned
    n.adapter.launch(n.binding, "goal")
    if change == "remove_version":
        del n.service.handle["contract_version"]
    elif change == "mutate_child":
        n.service.handle["subagent_id"] = "replacement"
    else:
        n.service.handle["capability"] = "changed"
    with pytest.raises(NativeUnknown, match="identity mismatch"):
        n.adapter.result(n.binding)
    assert "disarm" not in n.events
    from pathlib import Path
    assert b"private-capability" not in Path(n.adapter.db_path).read_bytes()


@pytest.mark.parametrize("operation", ["wait", "result", "decode"])
def test_visibility_failure_durably_fences_attempt(native, operation):
    n = native
    n.adapter.launch(n.binding, "goal")

    def fail(*args):
        raise RuntimeError("private diagnostic payload")

    if operation == "decode":
        n.service.result = lambda handle: SimpleNamespace(handle=42, ready=True)
    else:
        setattr(n.service, operation, fail)
    with pytest.raises(NativeUnknown):
        getattr(n.adapter, "wait" if operation == "wait" else "result")(n.binding)
    row, = n.adapter.history()
    assert row.state == "UNKNOWN"
    assert not row.acceptance_ready and not row.fallback_review_eligible
    assert "disarm" not in n.events
    with pytest.raises(NativeUnknown):
        n.adapter.launch(n.binding, "goal")


@pytest.mark.parametrize("state", ["LAUNCH_INTENT", "RUNNING", "FINALIZING"])
def test_history_without_local_handle_reports_uncertainty_without_mutation(native, state):
    from pathlib import Path

    n = native
    n.adapter.launch(n.binding, "goal")
    n.adapter._update(n.binding.correlation, state)
    other = NativeLifecycleAdapter(n.service, n.adapter.db_path, n.integration)
    before = Path(n.adapter.db_path).read_bytes()
    row, = other.history()
    assert row.state == "UNKNOWN"
    assert row.recorded_state == state
    assert row.lifecycle_visibility == "UNAVAILABLE_TO_THIS_INSTANCE"
    assert not row.acceptance_ready and not row.fallback_review_eligible
    assert Path(n.adapter.db_path).read_bytes() == before
    # Another reader is not proof the original owner died.
    owner_row, = n.adapter.history()
    assert owner_row.state == state
    assert owner_row.lifecycle_visibility == "LOCAL_HANDLE"
    n.adapter.result(n.binding)


@pytest.mark.parametrize("teardown_failure", [False, True])
def test_late_wait_failure_does_not_overwrite_settled_completion(native, teardown_failure):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    n = native
    entered, release = Event(), Event()

    def wait(handle):
        entered.set()
        assert release.wait(timeout=5)
        raise RuntimeError("lost wait observation")

    n.service.wait = wait
    if teardown_failure:
        class Scope:
            def __enter__(self):
                return n.guard

            def __exit__(self, *args):
                n.events.append("disarm")
                raise RuntimeError("uncertain teardown")

        n.adapter.integration = NativeIntegration(n.integration.verify, lambda *_: Scope())
    n.adapter.launch(n.binding, "goal")
    with ThreadPoolExecutor(1) as pool:
        waiting = pool.submit(n.adapter.wait, n.binding)
        try:
            assert entered.wait(timeout=5)
            if teardown_failure:
                with pytest.raises(NativeUnknown):
                    n.adapter.result(n.binding)
            else:
                assert n.adapter.result(n.binding).acceptance_ready
        finally:
            release.set()
        with pytest.raises(NativeUnknown):
            waiting.result(timeout=5)
    row, = n.adapter.history()
    assert row.state == ("UNKNOWN" if teardown_failure else "SUCCEEDED")
    assert row.acceptance_ready is not teardown_failure
    assert n.events.count("disarm") == 1
    with pytest.raises(NativeUnknown):
        n.adapter.result(n.binding)
    assert n.events.count("disarm") == 1


def test_wait_failure_can_be_reconciled_by_settled_native_result(native):
    n = native
    n.adapter.launch(n.binding, "goal")

    def fail(handle):
        raise RuntimeError("observation failed")

    n.service.wait = fail
    with pytest.raises(NativeUnknown):
        n.adapter.wait(n.binding)
    row, = n.adapter.history()
    assert row.state == "UNKNOWN" and not row.acceptance_ready
    assert "disarm" not in n.events
    assert n.adapter.result(n.binding).acceptance_ready
    row, = n.adapter.history()
    assert row.state == "SUCCEEDED" and row.settlement_status == "COMPLETE"
    assert n.events.count("launch") == n.events.count("disarm") == 1


def test_unsettled_success_history_cannot_imply_acceptance(native):
    n = native
    n.guard.fully_settled = False
    outcome = n.adapter.run(n.binding, "goal")
    row, = n.adapter.history()
    assert row.state == "UNKNOWN" and row.native_state == "SUCCEEDED"
    assert row.settlement_status == outcome.settlement_status == "UNKNOWN"
    assert not row.acceptance_ready and not row.fallback_review_eligible
