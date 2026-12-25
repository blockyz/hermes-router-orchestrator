"""E2E tests for the five review findings, using production entry points."""
import json
import sqlite3
from threading import Thread

import pytest

from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import (
    AcceptanceCriterion,
    ParentRequest,
    TaskContract,
    VerificationType,
)
from orchestrator.host import register
from orchestrator.runtime import RequestRuntime
from orchestrator.states import TerminationReason
from orchestrator.tests.mock_provider import MockProviderServer
from wp2a_fixture import (
    WP2A_GRANT_ID,
    WP2A_MODEL_ID,
    WP2A_PROVIDER,
    WP2A_QUOTA_IDENTITY,
    WP2A_RUN_ID,
    create_isolated_test_db,
    insert_grant,
    insert_model,
)


def _task(task_id, objective="build"):
    return TaskContract(
        task_id=task_id, objective=objective, parent_request_id="req-1",
        required_capability="ROUTINE_CODING", task_class="coding",
        acceptance_criteria=[AcceptanceCriterion(
            "check", "expected content", VerificationType.AUTO, "mock-ok")],
    )


def _request(*tasks):
    return ParentRequest(parent_request_id="req-1", objective="Build", tasks=list(tasks))


@pytest.fixture
def isolated_db(tmp_path):
    return create_isolated_test_db(str(tmp_path / "findings.db"))


@pytest.fixture
def mock_server():
    server = MockProviderServer()
    server.start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def runtime(isolated_db, mock_server):
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    return RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter, route_grants={"z-backup": "backup-grant"},
    )


# ---------------------------------------------------------------------------
# Finding A: Deadline versus cancellation
# ---------------------------------------------------------------------------

def test_user_cancellation_produces_cancelled(runtime, mock_server):
    """User cancellation (before or during execution) produces CANCELLED."""
    runtime.cancel()
    result = runtime.execute(_request(_task("cancel-a")))
    assert result["status"] == "CANCELLED"
    assert not mock_server.request_log


def test_user_cancellation_during_execution(runtime, mock_server):
    """User cancellation during in-flight operation produces CANCELLED."""
    def respond(body):
        runtime.cancel()
        return mock_server.scenario_success(body)

    mock_server.scenario = respond
    result = runtime.execute(_request(_task("cancel-b")))
    assert result["status"] == "CANCELLED"


def test_deadline_exhaustion_produces_timeout(runtime, mock_server):
    """Deadline exhaustion produces TIMEOUT termination, not USER_CANCELLED."""
    def respond(body):
        # Simulate deadline exhaustion by cancelling with deadline reason.
        runtime.cancel("deadline exceeded")
        return mock_server.scenario_success(body)

    mock_server.scenario = respond
    result = runtime.execute(_request(_task("timeout-a")))
    # The parent should be CANCELLED (not SUCCEEDED) because the deadline was exhausted.
    assert result["status"] == "CANCELLED"


def test_cancelled_task_has_timeout_reason(runtime, mock_server):
    """Deadline exhaustion sets TerminationReason.TIMEOUT, not USER_CANCELLED."""
    runtime.cancel("deadline exceeded")
    assert runtime._engine._termination_reason == TerminationReason.TIMEOUT
    result = runtime.execute(_request(_task("timeout-b")))
    assert result["status"] == "CANCELLED"


def test_user_cancel_has_user_cancelled_reason(runtime, mock_server):
    """User cancellation sets TerminationReason.USER_CANCELLED."""
    runtime.cancel()
    assert runtime._engine._termination_reason == TerminationReason.USER_CANCELLED


def test_token_limit_cancel_is_not_genuine_cancellation(runtime, mock_server):
    """Token-limit / unknown-usage cancellation is EXECUTION_FAILURE, not genuine.

    When a token limit is set and usage is unknown, the loop's is_cancelled()
    sets EXECUTION_FAILURE. A single successful task with unknown usage must
    not turn the Parent into CANCELLED — UNKNOWN accounting is separate."""
    mock_server.set_success()
    runtime._engine.token_limit = 1
    # Simulate missing usage by having the mock return no usage.
    def respond_no_usage(body):
        return {
            "choices": [{"message": {"content": "mock-ok"}}],
            "usage": None,
        }

    mock_server.scenario = respond_no_usage
    result = runtime.execute(_request(_task("token-limit-a")))
    # The task succeeded; the parent should not be CANCELLED.
    assert result["status"] != "CANCELLED"


def test_remaining_work_stopped_safely(runtime, mock_server):
    """After cancellation, remaining tasks are not dispatched."""
    a = _task("first")
    b = _task("second")
    b.dependencies = [a.task_id]

    def respond(body):
        runtime.cancel()
        return mock_server.scenario_success(body)

    mock_server.scenario = respond
    result = runtime.execute(_request(a, b))
    assert result["status"] == "CANCELLED"
    # Only the first task was dispatched; the second was not.
    assert len(mock_server.request_log) == 1


# ---------------------------------------------------------------------------
# Finding B: Unknown usage after the final completed task
# ---------------------------------------------------------------------------

def test_single_success_with_valid_usage(runtime, mock_server):
    """Single successful task with valid Usage produces SUCCEEDED."""
    result = runtime.execute(_request(_task("usage-a")))
    assert result["status"] == "SUCCEEDED"
    assert result["task_outputs"]["usage-a"]["acceptance_outcome"] == "passed"


def test_single_success_with_missing_usage_and_token_limit(runtime, mock_server):
    """Single successful task with missing Usage and a configured token limit.

    The successful task must not be turned into CANCELLED; UNKNOWN accounting
    is preserved separately."""
    mock_server.set_success()

    def respond_no_usage(body):
        # Return a success response without usage data.
        return {
            "choices": [{"message": {"content": "mock-ok"}}],
            "usage": None,  # missing usage
        }

    mock_server.scenario = respond_no_usage
    runtime._engine.token_limit = 100
    result = runtime.execute(_request(_task("usage-b")))
    # The task succeeded; the parent should not be CANCELLED.
    assert result["status"] != "CANCELLED"


def test_multiple_tasks_missing_usage_blocks_next(runtime, mock_server, isolated_db):
    """Multiple tasks where the first has missing Usage; the next must not dispatch."""
    insert_model(isolated_db, "z-backup", "backup", "backup-pool")
    insert_grant(isolated_db, "backup-grant", "z-backup", "backup", "backup-pool",
                 run_id=WP2A_RUN_ID)

    a = _task("first-usage")
    b = _task("second-usage")
    b.dependencies = [a.task_id]

    mock_server.set_success()
    runtime._engine.token_limit = 100

    # Simulate missing usage on the first task.
    def respond(body):
        return {
            "choices": [{"message": {"content": "mock-ok"}}],
            "usage": None,  # missing usage
        }

    mock_server.scenario = respond
    result = runtime.execute(_request(a, b))
    # The first task succeeded but with missing usage; the second must not dispatch.
    assert result["status"] != "SUCCEEDED"
    # Only the first task was dispatched.
    assert len(mock_server.request_log) == 1


def test_exact_budget_exhaustion_on_final_task(runtime, mock_server):
    """Exact budget exhaustion on the final task: parent is not CANCELLED."""
    mock_server.set_success()
    runtime._engine.token_limit = 0
    runtime._engine.known_tokens = 0
    result = runtime.execute(_request(_task("budget-a")))
    # The task completed; exact budget exhaustion should not turn it CANCELLED.
    assert result["status"] != "CANCELLED"


# ---------------------------------------------------------------------------
# Finding C: Grant consumption and dispatch boundary
# ---------------------------------------------------------------------------

def test_invalid_output_limit_prevents_dispatch(isolated_db, mock_server):
    """Invalid output limit prevents dispatch without consuming the grant."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    # Replace the grant with an invalid output limit.
    insert_grant(isolated_db, WP2A_GRANT_ID, WP2A_MODEL_ID, WP2A_PROVIDER,
                 WP2A_QUOTA_IDENTITY, run_id=WP2A_RUN_ID, max_output_tokens=0)
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    result = rt.execute(_request(_task("grant-invalid")))
    assert result["status"] == "FAILED"
    assert not mock_server.request_log
    # The grant must not be consumed.
    with sqlite3.connect(isolated_db) as conn:
        calls_used = conn.execute(
            "SELECT calls_used FROM grants WHERE grant_id=?", (WP2A_GRANT_ID,)
        ).fetchone()[0]
    assert calls_used == 0


def test_valid_dispatch_consumes_exactly_one_unit(isolated_db, mock_server):
    """A valid dispatch consumes exactly one model-call unit."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    result = rt.execute(_request(_task("grant-valid")))
    assert result["status"] == "SUCCEEDED"
    # Check the grant's calls_used.
    with sqlite3.connect(isolated_db) as conn:
        calls_used = conn.execute(
            "SELECT calls_used FROM grants WHERE grant_id=?", (WP2A_GRANT_ID,)
        ).fetchone()[0]
    assert calls_used == 1


# ---------------------------------------------------------------------------
# Finding D: Host approval replay protection
# ---------------------------------------------------------------------------

def test_concurrent_duplicate_requests(isolated_db, mock_server):
    """Concurrent duplicate requests: only one executes."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    parent = _request(_task("host-concurrent"))

    class Registry:
        def register(self, **entry):
            self.handle = entry["handler"]

    registry = Registry()
    register(registry, lambda key: (rt, parent))
    results = []

    def run():
        results.append(json.loads(registry.handle({"request_id": "dup"})))

    threads = [Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # Exactly one should succeed; the other should get "Already running" or "already redeemed".
    statuses = [r.get("status", r.get("error", "")) for r in results]
    assert statuses.count("SUCCEEDED") == 1


def test_sequential_replay_after_completion(isolated_db, mock_server):
    """Sequential replay after completion: the second call must not re-execute."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    parent = _request(_task("host-replay"))

    class Registry:
        def register(self, **entry):
            self.handle = entry["handler"]

    registry = Registry()
    register(registry, lambda key: (rt, parent))
    first = json.loads(registry.handle({"request_id": "replay"}))
    assert first.get("status") == "SUCCEEDED"
    second = json.loads(registry.handle({"request_id": "replay"}))
    # The second call must not re-execute.
    assert second.get("error") == "Approval already redeemed"
    # Only one dispatch occurred.
    assert len(mock_server.request_log) == 1


def test_resolver_returning_fresh_runtime_same_approval(isolated_db, mock_server):
    """A resolver that incorrectly returns a fresh Runtime for the same approval.

    The repository-side protection prevents re-execution via the redeemed set."""
    mock_server.set_success()
    parent = _request(_task("host-fresh"))

    class Registry:
        def register(self, **entry):
            self.handle = entry["handler"]

    registry = Registry()

    # The resolver returns a fresh runtime each time, but the host
    # redemption prevents re-execution.
    def resolve_fresh(key):
        fresh_adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url, api_key="synthetic-test-key",
            model_id=WP2A_MODEL_ID, timeout_s=1,
        )
        fresh_rt = RequestRuntime(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            adapter=fresh_adapter,
        )
        return (fresh_rt, parent)

    register(registry, resolve_fresh)
    first = json.loads(registry.handle({"request_id": "fresh"}))
    assert first.get("status") == "SUCCEEDED"
    second = json.loads(registry.handle({"request_id": "fresh"}))
    # The second call must not re-execute.
    assert second.get("error") == "Approval already redeemed"
    assert len(mock_server.request_log) == 1


def test_no_authorization_based_on_guessed_request_id(isolated_db, mock_server):
    """No authorization based solely on a guessed request ID."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    rt = RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    parent = _request(_task("host-guess"))

    class Registry:
        def register(self, **entry):
            self.handle = entry["handler"]

    registry = Registry()
    # The resolver only authorizes "correct-id", not "guessed-id".
    register(registry, lambda key: (rt, parent) if key == "correct-id" else None)
    result = json.loads(registry.handle({"request_id": "guessed-id"}))
    assert result.get("error") == "Not authorized"
    assert not mock_server.request_log


# ---------------------------------------------------------------------------
# Finding E: Adapter request isolation
# ---------------------------------------------------------------------------

def test_adapter_ownership_violation_fails(isolated_db, mock_server):
    """Sharing one CliProxyApiAdapter across two runtimes fails clearly."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    # Create a runtime to claim the adapter.
    RequestRuntime(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        adapter=adapter,
    )
    # A second runtime with the same adapter must fail.
    with pytest.raises(PermissionError, match="ownership violation"):
        RequestRuntime(
            db_path=isolated_db, run_id="different-run", grant_id=WP2A_GRANT_ID,
            adapter=adapter,
        )


def test_adapter_same_run_id_is_idempotent(isolated_db, mock_server):
    """Re-claiming the same run identity is idempotent."""
    mock_server.set_success()
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url, api_key="synthetic-test-key",
        model_id=WP2A_MODEL_ID, timeout_s=1,
    )
    adapter.claim(WP2A_RUN_ID)
    # Re-claiming the same run ID should not raise.
    adapter.claim(WP2A_RUN_ID)
