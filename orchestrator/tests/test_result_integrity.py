"""Result-integrity tests for the operational slice.

These tests verify that actual model output is preserved across every result
path: successful execution, acceptance rejection, unknown outcome, and
repeated delivery. No live provider is touched.
"""
import sys

import pytest

sys.path.insert(0, "X:/hermes-router-orchestrator")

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
    db = tmp_path / "result_integrity.db"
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


def _task(task_id, expected="mock-ok", objective="Implement a function"):
    return TaskContract(
        task_id=task_id, parent_request_id="req-1", objective=objective,
        required_capability="ROUTINE_CODING", task_class="coding",
        execution_mode_requirement=ExecutionMode.ANY,
        acceptance_criteria=[AcceptanceCriterion(
            criterion_id="objective-satisfied",
            description="Result satisfies objective",
            verification_type=VerificationType.AUTO,
            expected_result=expected,
            mandatory=True)],
    )


class TestSingleTaskOutput:
    def test_successful_single_task_output(self, slice):
        """1. Successful single-task output is preserved."""
        task = _task("task-1")
        response = slice.execute_task(task)
        assert response["status"] == "success"
        assert response["actual_execution"] is True
        assert response["execution_outcome"] == "succeeded"
        assert response["acceptance_outcome"] == "passed"
        # Actual model output is preserved.
        assert response["content"] == "mock-ok"
        assert response["finish_reason"] == "stop"
        assert response["invocation_result"]["content"] == "mock-ok"
        assert response["invocation_result"]["finish_reason"] == "stop"


class TestParentTaskOutputs:
    def test_successful_child_tasks_included_in_parent(self, slice):
        """2. Successful child tasks are included in the parent response."""
        parent = ParentRequest(
            parent_request_id="req-1", objective="Multi-task objective",
            tasks=[_task("child-1"), _task("child-2")],
        )
        report = slice.execute_parent_request(parent)
        assert report["status"] == "SUCCEEDED"
        assert report["actual_execution"] is True
        assert "task_outputs" in report
        assert report["task_outputs"]["child-1"]["content"] == "mock-ok"
        assert report["task_outputs"]["child-2"]["content"] == "mock-ok"
        assert report["task_outputs"]["child-1"]["actual_execution"] is True
        assert report["task_outputs"]["child-1"]["acceptance_outcome"] == "passed"


class TestAcceptanceRejection:
    def test_acceptance_rejection_preserves_output(self, slice):
        """3. Acceptance rejection after successful execution retains output."""
        # The mock returns "mock-ok" but the criterion expects something else.
        task = _task("task-reject", expected="does-not-match")
        response = slice.execute_task(task)
        assert response["status"] == "failed"
        assert response["failure_category"] == "contract-incompatible"
        # Execution succeeded; acceptance failed. Output is preserved.
        assert response["actual_execution"] is True
        assert response["execution_outcome"] == "succeeded"
        assert response["acceptance_outcome"] == "rejected"
        assert response["content"] == "mock-ok"
        assert response["invocation_result"]["content"] == "mock-ok"


class TestUnknownOutcome:
    def test_unknown_outcome_no_success_no_repeat(
            self, isolated_db, mock_server):
        """4. Unknown execution outcome does not claim success or repeat
        dispatch."""
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id="wp2a-local-deterministic",
            timeout_s=0.1,  # Shorter than the mock's 2s sleep.
        )
        mock_server.set_timeout()
        slice = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        task = _task("task-unknown")
        first = slice.execute_task(task)
        assert first["status"] == "failed"
        assert first["actual_execution"] is False
        assert first["execution_outcome"] == "unknown"
        assert first["acceptance_outcome"] == "not-evaluated"
        # The mock received exactly one request.
        assert len(mock_server.request_log) == 1

        # Repeated delivery: the cached outcome is returned without
        # re-dispatching to the Provider.
        second = slice.execute_task(task)
        assert second == first
        assert len(mock_server.request_log) == 1


class TestRepeatedDelivery:
    def test_cached_repeated_result_delivery(self, slice, mock_server):
        """5. Cached/repeated result delivery does not repeat the Provider
        side effect."""
        task = _task("task-repeated")
        first = slice.execute_task(task)
        assert first["status"] == "success"
        assert len(mock_server.request_log) == 1

        # Repeated delivery: the cached result is returned without
        # re-invoking the Provider.
        second = slice.execute_task(task)
        assert second == first
        assert len(mock_server.request_log) == 1
