"""Tests for the CLIProxyAPI Production Adapter.

Uses the deterministic local mock provider (mock_provider.py). No live provider
is touched. Each test asserts the outcome, failure category, and (where
relevant) retry-after and usage accounting.
"""
import sys
from pathlib import Path as _ProjectPath

import pytest

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)

from orchestrator.cliproxy_adapter import (
    CliProxyApiAdapter,
    UsageAccounting,
)
from orchestrator.lifecycle import (
    ConfirmationResult,
    InvocationOutcome,
)
from orchestrator.results import FailureCategory
from orchestrator.tests.mock_provider import MockProviderServer


@pytest.fixture
def mock_server():
    server = MockProviderServer()
    server.start()
    yield server
    server.stop()


@pytest.fixture
def adapter(mock_server):
    return CliProxyApiAdapter(
        base_url=mock_server.base_url,
        api_key="synthetic-test-key",
        model_id="mock-model",
        timeout_s=10.0,
    )


def _task(objective="Do the thing", tools=None, constraints=None):
    from orchestrator.contracts import TaskContract
    t = TaskContract(task_id="task-1", parent_request_id="req-1",
                     objective=objective, required_capability="ROUTINE_CODING",
                     task_class="coding")
    if tools:
        t.tools = tools
    if constraints:
        t.constraints = constraints
    return t


class TestAdapterSuccess:
    def test_non_streaming_success(self, adapter, mock_server):
        mock_server.set_success()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.COMPLETED_SUCCESSFULLY
        assert result.token_usage is not None
        assert result.token_usage["accounting"] == UsageAccounting.ACTUAL.value
        assert result.token_usage["total_tokens"] == 15

    def test_streaming_success(self, mock_server):
        mock_server.set_success_stream()
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key",
                                     model_id="mock-model", stream=True)
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.COMPLETED_SUCCESSFULLY
        assert result.token_usage["accounting"] == UsageAccounting.ACTUAL.value
        assert result.token_usage["total_tokens"] == 5

    def test_request_construction(self, adapter, mock_server):
        mock_server.set_success()
        task = _task(objective="Hello world", tools=["read_file", "write_file"])
        adapter.invoke(task, reservation_id="res-1")
        req = mock_server.request_log[-1]
        assert req["body"]["model"] == "mock-model"
        assert req["body"]["messages"][0]["content"] == "Hello world"
        assert len(req["body"]["tools"]) == 2
        # Auth header present but the key must never leak into the request body.
        assert req["headers"].get("Authorization") == "Bearer synthetic-test-key"
        assert "synthetic-test-key" not in json_dumps(req["body"])

    def test_model_override_from_task(self, mock_server):
        mock_server.set_success()
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key", model_id="default-model")
        task = _task()
        task.selected_model = "task-model"
        adapter.invoke(task, reservation_id="res-1")
        assert mock_server.request_log[-1]["body"]["model"] == "task-model"


class TestAdapterErrorClassification:
    def test_rate_limited_429(self, adapter, mock_server):
        mock_server.set_rate_limited(retry_after="7")
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.FAILED
        assert result.failure_category == FailureCategory.QUOTA
        assert result.evidence["retry_after"] == 7.0
        assert result.evidence["error_class"] == "rate_limited"

    def test_server_error_500(self, adapter, mock_server):
        mock_server.set_server_error()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.FAILED
        assert result.failure_category == FailureCategory.PROVIDER
        assert result.evidence["http_status"] == 500

    def test_context_overflow(self, adapter, mock_server):
        mock_server.set_context_overflow()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.FAILED
        assert result.failure_category == FailureCategory.MODEL
        assert result.evidence["error_class"] == "context_overflow"

    def test_malformed_response(self, adapter, mock_server):
        mock_server.set_malformed()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.FAILED
        assert result.failure_category == FailureCategory.PROVIDER
        assert "Malformed" in (result.error_message or "")

    def test_auth_error_401_rejected_before_start(self, adapter, mock_server):
        mock_server.set_auth_error()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.REJECTED_BEFORE_START
        assert result.failure_category == FailureCategory.PROVIDER

    def test_quota_exhausted_402_rejected_before_start(self, adapter, mock_server):
        mock_server.set_quota_exhausted()
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.REJECTED_BEFORE_START
        assert result.failure_category == FailureCategory.QUOTA

    def test_timeout_unknown(self, mock_server):
        mock_server.set_timeout()
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key",
                                     model_id="mock-model", timeout_s=0.2)
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.UNKNOWN
        assert result.failure_category == FailureCategory.PROVIDER


class TestAdapterNetworkError:
    def test_connection_refused_rejected_before_start(self, mock_server):
        # Stop the server so the port is refused.
        url = mock_server.base_url
        mock_server.stop()
        adapter = CliProxyApiAdapter(base_url=url, api_key="synthetic-test-key",
                                     model_id="mock-model", timeout_s=10.0)  # Windows refusal can take >2s
        result = adapter.invoke(_task(), reservation_id="res-1")
        assert result.outcome == InvocationOutcome.REJECTED_BEFORE_START
        assert result.failure_category == FailureCategory.PROVIDER


class TestAdapterConfirmStart:
    def test_confirmed_after_success(self, adapter, mock_server):
        mock_server.set_success()
        adapter.invoke(_task(), reservation_id="res-1")
        assert adapter.confirm_start("task-1") == ConfirmationResult.CONFIRMED

    def test_rejected_after_rejected_before_start(self, adapter, mock_server):
        mock_server.set_auth_error()
        adapter.invoke(_task(), reservation_id="res-1")
        assert adapter.confirm_start("task-1") == ConfirmationResult.REJECTED

    def test_ambiguous_when_no_record(self, adapter):
        assert adapter.confirm_start("never-invoked") == ConfirmationResult.AMBIGUOUS


class TestAdapterCredentialSafety:
    def test_api_key_never_in_error_message_or_evidence(self, adapter, mock_server):
        mock_server.set_rate_limited()
        result = adapter.invoke(_task(), reservation_id="res-1")
        text = f"{result.error_message} {result.evidence} {result.token_usage}"
        assert "synthetic-test-key" not in text

    def test_no_default_model_rejected_before_start(self, mock_server):
        adapter = CliProxyApiAdapter(base_url=mock_server.base_url,
                                     api_key="synthetic-test-key")  # no model
        from orchestrator.lifecycle import DefinitivePreDispatchError
        with pytest.raises(DefinitivePreDispatchError):
            adapter.invoke(_task(), reservation_id="res-1")


def json_dumps(obj):
    import json
    return json.dumps(obj)
