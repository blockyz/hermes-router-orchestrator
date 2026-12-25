"""Result-integrity tests for the operational slice.

These tests verify that actual model output is preserved across every result
path: successful execution, acceptance rejection, unknown outcome, and
repeated delivery. No live provider is touched.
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
from wp2a_fixture import (
    WP2A_GRANT_ID,
    WP2A_MODEL_ID,
    WP2A_PROVIDER,
    WP2A_QUOTA_IDENTITY,
    WP2A_RUN_ID,
    create_isolated_test_db,
)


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


# ---------------------------------------------------------------------------
# Parent metadata propagation: every parent task_outputs field is traced to
# its authoritative source. Route metadata (selected_model, provider,
# quota_identity, execution_mode, reservation_id) comes from the Scheduler
# decision and is present on every post-route response. Invocation metadata
# (invocation_outcome, resolved_model, token_usage) comes from the adapter
# InvocationResult and is present only when an invocation result exists.
# ---------------------------------------------------------------------------
class TestMetadataPropagation:
    def test_success_metadata_fields(self, slice):
        """Successful execution: all metadata fields are present and sourced
        correctly."""
        response = slice.execute_task(_task("task-meta-success"))
        assert response["status"] == "success"
        ir = response["invocation_result"]
        # Invocation provenance (source: adapter InvocationResult).
        assert ir["outcome"] == "COMPLETED_SUCCESSFULLY"
        assert ir["resolved_model"] == WP2A_MODEL_ID
        assert ir["provider"] == WP2A_PROVIDER
        # Usage evidence: the mock returned a complete usage block, so
        # accounting is ACTUAL with the real numbers.
        assert ir["token_usage"]["accounting"] == "ACTUAL"
        assert ir["token_usage"]["prompt_tokens"] == 10
        assert ir["token_usage"]["completion_tokens"] == 5
        assert ir["token_usage"]["total_tokens"] == 15
        # Route metadata (source: Scheduler context).
        assert response["selected_model"] == WP2A_MODEL_ID
        assert response["provider"] == WP2A_PROVIDER
        assert response["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert response["execution_mode"]
        assert response["reservation_id"]

    def test_rejection_metadata_fields(self, slice):
        """Acceptance rejection after actual execution: route metadata is
        preserved (it was known from the Scheduler decision) and the
        invocation evidence is retained."""
        response = slice.execute_task(
            _task("task-meta-reject", expected="does-not-match"))
        assert response["status"] == "failed"
        assert response["acceptance_outcome"] == "rejected"
        assert response["actual_execution"] is True
        # Route metadata is known from the Scheduler decision.
        assert response["selected_model"] == WP2A_MODEL_ID
        assert response["provider"] == WP2A_PROVIDER
        assert response["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert response["reservation_id"]
        # Invocation evidence is preserved.
        assert response["invocation_result"]["outcome"] == \
            "COMPLETED_SUCCESSFULLY"
        assert response["invocation_result"]["token_usage"]["accounting"] \
            == "ACTUAL"

    def test_failure_metadata_fields(self, isolated_db, mock_server):
        """Failed invocation: route metadata is present; invocation evidence
        is absent (None), never fabricated."""
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id=WP2A_MODEL_ID,
            timeout_s=10.0,
        )
        mock_server.set_server_error()
        sl = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        response = sl.execute_task(_task("task-meta-fail"))
        assert response["status"] == "blocked"
        assert response["actual_execution"] is False
        assert response["execution_outcome"] == "failed"
        # Route metadata is known from the Scheduler decision.
        assert response["selected_model"] == WP2A_MODEL_ID
        assert response["provider"] == WP2A_PROVIDER
        assert response["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert response["reservation_id"]
        # No invocation result was produced: no token usage, no
        # invocation outcome.
        assert "invocation_result" not in response

    def test_unknown_metadata_fields(self, isolated_db, mock_server):
        """Uncertain/unknown outcome: route metadata is present; invocation
        evidence is absent; the Provider side effect is not claimed."""
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id=WP2A_MODEL_ID,
            timeout_s=0.1,
        )
        mock_server.set_timeout()
        sl = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        response = sl.execute_task(_task("task-meta-unknown"))
        assert response["status"] == "failed"
        assert response["execution_outcome"] == "unknown"
        assert response["actual_execution"] is False
        # Route metadata is known from the Scheduler decision.
        assert response["selected_model"] == WP2A_MODEL_ID
        assert response["provider"] == WP2A_PROVIDER
        assert response["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert response["reservation_id"]
        # Unknown is not zero and not evidence of execution.
        assert "invocation_result" not in response

    def test_rejected_cached_delivery_same_metadata(self, slice, mock_server):
        """Cached/idempotent path: a rejected result is cached and repeated
        delivery returns the identical metadata without re-dispatching."""
        task = _task("task-meta-reject-cache", expected="does-not-match")
        first = slice.execute_task(task)
        assert first["status"] == "failed"
        second = slice.execute_task(task)
        assert second == first
        assert len(mock_server.request_log) == 1
        assert second["selected_model"] == WP2A_MODEL_ID
        assert second["invocation_result"]["token_usage"]["accounting"] \
            == "ACTUAL"


class TestParentMetadataPropagation:
    def test_parent_success_metadata_per_task(self, slice):
        """Multiple child tasks: each task's task_outputs carries its own
        metadata, not a shared or stale value."""
        parent = ParentRequest(
            parent_request_id="req-meta", objective="Metadata objective",
            tasks=[_task("meta-child-1"), _task("meta-child-2")],
        )
        report = slice.execute_parent_request(parent)
        assert report["status"] == "SUCCEEDED"
        for child_id in ("meta-child-1", "meta-child-2"):
            out = report["task_outputs"][child_id]
            assert out["status"] == "success"
            assert out["actual_execution"] is True
            assert out["execution_outcome"] == "succeeded"
            assert out["acceptance_outcome"] == "passed"
            assert out["content"] == "mock-ok"
            assert out["token_usage"]["accounting"] == "ACTUAL"
            assert out["token_usage"]["total_tokens"] == 15
            assert out["invocation_outcome"] == "COMPLETED_SUCCESSFULLY"
            assert out["resolved_model"] == WP2A_MODEL_ID
            assert out["provider"] == WP2A_PROVIDER
            assert out["selected_model"] == WP2A_MODEL_ID
            assert out["quota_identity"] == WP2A_QUOTA_IDENTITY
            assert out["execution_mode"]
            assert out["reservation_id"]

    def test_parent_mixed_success_rejection_metadata(self, slice):
        """Parent with one accepted and one rejected child: per-task
        metadata is correct and the rejection is not hidden."""
        parent = ParentRequest(
            parent_request_id="req-meta-mix", objective="Mixed objective",
            tasks=[
                _task("mix-child-ok"),
                _task("mix-child-reject", expected="does-not-match"),
            ],
        )
        report = slice.execute_parent_request(parent)
        # The rejected child prevents parent success (ALL_REQUIRED policy).
        assert report["status"] != "SUCCEEDED"
        ok = report["task_outputs"]["mix-child-ok"]
        assert ok["acceptance_outcome"] == "passed"
        assert ok["token_usage"]["accounting"] == "ACTUAL"
        rejected = report["task_outputs"]["mix-child-reject"]
        assert rejected["status"] == "failed"
        assert rejected["acceptance_outcome"] == "rejected"
        # The rejected child's actual output and metadata are preserved.
        assert rejected["content"] == "mock-ok"
        assert rejected["actual_execution"] is True
        assert rejected["token_usage"]["accounting"] == "ACTUAL"
        assert rejected["provider"] == WP2A_PROVIDER
        assert rejected["selected_model"] == WP2A_MODEL_ID
        assert rejected["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert rejected["reservation_id"]

    def test_parent_failure_metadata_absent_not_fabricated(self,
                                                           isolated_db,
                                                           mock_server):
        """Parent child whose invocation fails: task_outputs preserves the
        route metadata and leaves invocation evidence absent (None)."""
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id=WP2A_MODEL_ID,
            timeout_s=10.0,
        )
        mock_server.set_server_error()
        sl = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        parent = ParentRequest(
            parent_request_id="req-meta-fail", objective="Fail objective",
            tasks=[_task("fail-child-1")],
        )
        report = sl.execute_parent_request(parent)
        out = report["task_outputs"]["fail-child-1"]
        assert out["status"] == "blocked"
        assert out["actual_execution"] is False
        assert out["execution_outcome"] == "failed"
        assert out["acceptance_outcome"] == "not-evaluated"
        assert out["content"] is None
        assert out["tool_calls"] is None
        # Invocation evidence is absent, never fabricated.
        assert out["token_usage"] is None
        assert out["invocation_outcome"] is None
        assert out["resolved_model"] is None
        # Route metadata is known from the Scheduler decision.
        assert out["selected_model"] == WP2A_MODEL_ID
        assert out["provider"] == WP2A_PROVIDER
        assert out["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert out["execution_mode"]
        assert out["reservation_id"]


class TestParentUnknownOutcome:
    def test_parent_unknown_outcome_metadata_and_idempotency(
            self, isolated_db, mock_server):
        """Parent-level UNKNOWN outcome: the child's task_outputs preserves
        the Scheduler-known route metadata, keeps invocation evidence absent
        (UNKNOWN is not success), and repeated idempotent delivery does not
        re-dispatch the ambiguous call."""
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id=WP2A_MODEL_ID,
            timeout_s=0.1,  # Shorter than the mock's sleep: timeout.
        )
        mock_server.set_timeout()
        sl = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        parent = ParentRequest(
            parent_request_id="req-unknown", objective="Unknown objective",
            tasks=[_task("unk-child-1")],
        )
        report = sl.execute_parent_request(parent)
        out = report["task_outputs"]["unk-child-1"]
        # Status and outcomes: unknown is not success.
        assert out["status"] == "failed"
        assert out["execution_outcome"] == "unknown"
        assert out["acceptance_outcome"] == "not-evaluated"
        assert out["actual_execution"] is False
        assert report["actual_execution"] is False
        # Scheduler-known route metadata is preserved.
        assert out["selected_model"] == WP2A_MODEL_ID
        assert out["provider"] == WP2A_PROVIDER
        assert out["quota_identity"] == WP2A_QUOTA_IDENTITY
        assert out["execution_mode"]
        assert out["reservation_id"]
        # Invocation evidence remains absent/None.
        assert out["token_usage"] is None
        assert out["invocation_outcome"] is None
        assert out["resolved_model"] is None
        assert out["content"] is None
        assert out["tool_calls"] is None
        # The ambiguous dispatch is not repeated.
        assert len(mock_server.request_log) == 1
        # Repeated idempotent delivery returns the cached outcome without
        # re-dispatching to the Provider.
        repeat = sl.execute_parent_request(ParentRequest(
            parent_request_id="req-unknown-retry",
            objective="Unknown objective",
            tasks=[_task("unk-child-1")],
        ))
        assert repeat["task_outputs"]["unk-child-1"] == out
        assert len(mock_server.request_log) == 1
