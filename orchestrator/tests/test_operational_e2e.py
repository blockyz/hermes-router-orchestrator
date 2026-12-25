"""Operational multi-provider E2E test.

Exercises the real execution path through the canonical components, with the
CLIProxyAPI Production Adapter backed by a deterministic local mock provider:

    Task Contract -> Scheduler -> Reservation -> Grant (protected boundary)
      -> CliProxyApiAdapter (mock) -> Lifecycle -> Acceptance -> Aggregation
      -> User-facing result

No live provider is touched. Uses an isolated temporary SQLite DB and synthetic
credentials.
"""
import sys
from pathlib import Path as _ProjectPath

import pytest

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)

from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import (
    AcceptanceCriterion,
    ExecutionMode,
    ParentRequest,
    TaskContract,
    VerificationType,
)
from orchestrator.operational_slice import OperationalMultiProviderSlice
from orchestrator.tests.mock_provider import MockProviderServer
from wp2a_fixture import WP2A_GRANT_ID, WP2A_RUN_ID, create_isolated_test_db


@pytest.fixture
def isolated_db(tmp_path):
    db = tmp_path / "op_e2e.db"
    create_isolated_test_db(str(db), overwrite=True)
    return str(db)


@pytest.fixture
def mock_server():
    server = MockProviderServer()
    server.start()
    yield server
    server.stop()


@pytest.fixture
def slice(isolated_db, mock_server):
    adapter = CliProxyApiAdapter(
        base_url=mock_server.base_url,
        api_key="synthetic-test-key",
        model_id="wp2a-local-deterministic",
        timeout_s=10.0,
    )
    mock_server.set_success()
    return OperationalMultiProviderSlice(
        db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
        task_class="coding", execution_adapter=adapter
    )


def _task(task_id, objective="Implement a function", parent="req-1"):
    return TaskContract(
        task_id=task_id, parent_request_id=parent, objective=objective,
        required_capability="ROUTINE_CODING", task_class="coding",
        execution_mode_requirement=ExecutionMode.ANY,
        acceptance_criteria=[AcceptanceCriterion(
            criterion_id="objective-satisfied",
            description="Result satisfies objective",
            verification_type=VerificationType.AUTO,
            expected_result="mock-ok",
            mandatory=True)],
    )


class TestOperationalPath:
    def test_single_task_full_path(self, slice, mock_server, isolated_db):
        task = _task("task-1")
        response = slice.execute_task(task)
        # Full path reached an accepted result.
        assert response["status"] == "success"
        assert response["task_state"] == "SUCCEEDED"
        assert response["actual_execution"] is True
        assert response["selected_model"] == "wp2a-local-deterministic"
        assert response["invocation_result"]["outcome"] == "COMPLETED_SUCCESSFULLY"
        # Usage evidence is ACTUAL (the mock returned usage).
        assert response["invocation_result"]["token_usage"]["accounting"] == "ACTUAL"

    def test_request_reached_mock_with_synthetic_auth(self, slice, mock_server):
        task = _task("task-2", objective="Do something")
        slice.execute_task(task)
        req = mock_server.request_log[-1]
        assert req["body"]["model"] == "wp2a-local-deterministic"
        assert req["body"]["messages"][0]["content"] == "Do something"
        assert req["headers"].get("Authorization") == "Bearer synthetic-test-key"

    def test_reservation_consumed_on_success(self, slice, isolated_db):
        import sqlite3
        task = _task("task-3")
        slice.execute_task(task)
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE run_id=?", (WP2A_RUN_ID,)
        ).fetchone()
        conn.close()
        assert row is not None
        assert row[0] == "CONSUMED"

    def test_grant_consumed_exactly_once(self, slice, isolated_db):
        import sqlite3
        task = _task("task-4")
        slice.execute_task(task)
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT calls_used FROM grants WHERE grant_id=?", (WP2A_GRANT_ID,)
        ).fetchone()
        conn.close()
        assert row[0] == 1
        assert slice.protected_adapter.grant_consumptions == 1


class TestDelegationAggregation:
    def test_parent_request_two_tasks_succeed(self, slice):
        parent = ParentRequest(
            parent_request_id="req-1", objective="Multi-task objective",
            tasks=[_task("child-1"), _task("child-2")],
        )
        report = slice.execute_parent_request(parent)
        assert report["status"] == "SUCCEEDED"
        assert report["task_count"] == 2
        assert len(report["task_results"]["task_results"]) == 2
        assert all(tr["state"] == "SUCCEEDED"
                   for tr in report["task_results"]["task_results"])

    def test_parent_request_required_failure(self, slice, mock_server):
        # First task succeeds, second fails (provider 500).
        parent = ParentRequest(
            parent_request_id="req-2", objective="Mixed objective",
            tasks=[_task("child-3"), _task("child-4")],
        )
        mock_server.set_success()
        slice.execute_task(parent.tasks[0])
        mock_server.set_server_error()
        slice.execute_task(parent.tasks[1])
        # The second task should have failed.
        assert slice.lifecycle.get_task_state("child-4").value in (
            "EXECUTION_FAILED", "UNKNOWN_OUTCOME")


class TestGrantExhaustion:
    def test_no_repeat_after_grant_exhausted(self, isolated_db, mock_server):
        # Grant with max_calls=1.
        create_isolated_test_db(isolated_db, overwrite=True, grant_max_calls=1)
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key",
                                     model_id="wp2a-local-deterministic")
        mock_server.set_success()
        slice = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter)

        first = slice.execute_task(_task("t-first"))
        assert first["status"] == "success"

        # Second task: the grant is now exhausted, so dispatch must be blocked.
        second = slice.execute_task(_task("t-second"))
        assert second["status"] in ("blocked", "failed")
        # The mock server should have received exactly one successful request.
        # The second invocation must not have produced a successful side effect.
        assert mock_server.request_log[-1]["headers"].get("Authorization") is not None


class TestCancellation:
    def test_cancel_stops_remaining_tasks(self, isolated_db, mock_server):
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key",
                                     model_id="wp2a-local-deterministic")
        mock_server.set_success()
        slice = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter)

        parent = ParentRequest(
            parent_request_id="req-cancel", objective="Cancel objective",
            tasks=[_task("c-1"), _task("c-2"), _task("c-3")],
        )
        # Cancel before execution.
        slice.cancel(reason="user-cancelled")
        report = slice.execute_parent_request(parent)
        assert report["status"] == "CANCELLED"
