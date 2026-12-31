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
