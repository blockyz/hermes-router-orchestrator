"""Genuine integration E2E test.

Exercises the strongest safe integration path available without a live Hermes
Desktop or live Provider:

    Hermes invocation entry point (hook subprocess)
      → policy enforcement / grant consumption
      → Scheduler (route selection)
      → admission / reservation
      → protected dispatch boundary
      → CliProxyApiAdapter (mock Provider)
      → actual response content
      → Lifecycle
      → genuine acceptance / verification
      → caller-visible result

Uses an isolated temporary SQLite DB, a local deterministic mock Provider
server, and synthetic credentials. No live Provider is touched. No changes
to the user's live Hermes Desktop or main-model configuration.

Classification: E2 (subprocess boundary) — not E3-local (Desktop workflow)
or E3-live (Provider execution).
"""
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path as _ProjectPath

import pytest

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)

from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import (
    AcceptanceCriterion,
    ExecutionMode,
    TaskContract,
    VerificationType,
)
from orchestrator.operational_slice import OperationalMultiProviderSlice
from orchestrator.tests.mock_provider import MockProviderServer
from wp2a_fixture import WP2A_GRANT_ID, WP2A_RUN_ID, create_isolated_test_db

REPO_ROOT = _PROJECT
HOOK_PATH = os.path.join(REPO_ROOT, "router", "hooks", "pre_tool_call_enforce.py")


@pytest.fixture
def isolated_db(tmp_path):
    db = tmp_path / "integration_e2e.db"
    create_isolated_test_db(str(db), overwrite=True)
    return str(db)


@pytest.fixture
def mock_server():
    server = MockProviderServer()
    server.start()
    yield server
    server.stop()


def _run_hook(input_data: dict, db_path: str) -> dict:
    """Run the pre_tool_call_enforce hook as a subprocess.

    This is the real invocation entry point: the hook reads JSON from stdin,
    validates the tool call, and returns JSON to stdout.
    """
    env = os.environ.copy()
    env["HERMES_ROUTER_DB"] = db_path
    proc = subprocess.run(
        [sys.executable, HOOK_PATH],
        input=json.dumps(input_data).encode("utf-8"),
        capture_output=True,
        timeout=30,
        env=env,
        cwd=REPO_ROOT,
        check=False,
    )
    stdout = proc.stdout.decode("utf-8").strip()
    if stdout:
        return json.loads(stdout)
    return {}


class TestHookEnforcement:
    """Test the hook subprocess (real invocation entry point)."""

    def test_delegate_task_with_valid_option_allowed(self, isolated_db):
        """delegate_task with explicit option and NORMAL policy: allowed."""
        result = _run_hook({
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": "wp2a-local-deterministic",
                                       "goal": "test goal"}]},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        # NORMAL policy, no grant needed: hook should not block.
        assert result.get("action") != "block", \
            f"NORMAL policy should not block: {result}"

    def test_delegate_task_without_option_exempt(self, isolated_db):
        """delegate_task without option: exempt (default/main-model path)."""
        result = _run_hook({
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"goal": "test goal"}]},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        # No option: exempt, should not block.
        assert result.get("action") != "block", \
            f"Default/main-model path should be exempt: {result}"

    def test_delegate_task_disabled_model_blocked(self, isolated_db):
        """delegate_task with DISABLED model: blocked."""
        # Insert a DISABLED model into the isolated DB.
        conn = sqlite3.connect(isolated_db)
        conn.execute(
            "INSERT OR REPLACE INTO access_policy VALUES (?, ?, ?)",
            ("disabled-model", "DISABLED", None))
        conn.execute(
            "INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?,?,?,?)",
            ("disabled-model", "test-provider", "test-provider",
             "disabled-model", "disabled-model", "AVAILABLE", 1, 0, None))
        conn.commit()
        conn.close()

        result = _run_hook({
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": "disabled-model",
                                       "goal": "test"}]},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        assert result.get("action") == "block"
        assert "disabled" in result.get("message", "").lower()

    def test_delegate_task_retired_model_blocked(self, isolated_db):
        """delegate_task with retired model: blocked."""
        conn = sqlite3.connect(isolated_db)
        conn.execute(
            "INSERT OR REPLACE INTO access_policy VALUES (?, ?, ?)",
            ("retired-model", "NORMAL", None))
        conn.execute(
            "INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?,?,?,?)",
            ("retired-model", "test-provider", "test-provider",
             "retired-model", "retired-model", "AVAILABLE", 0, 1, "retired"))
        conn.commit()
        conn.close()

        result = _run_hook({
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"option": "retired-model",
                                       "goal": "test"}]},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        assert result.get("action") == "block"
        assert "retired" in result.get("message", "").lower()

    def test_ask_model_once_with_valid_route_allowed(self, isolated_db):
        """ask_model_once with explicit model_route: allowed."""
        result = _run_hook({
            "tool_name": "ask_model_once",
            "tool_input": {"model_route": "wp2a-local-deterministic",
                           "task": "test task"},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        assert result.get("action") != "block"

    def test_ask_model_once_without_route_exempt(self, isolated_db):
        """ask_model_once without model_route: exempt (default path)."""
        result = _run_hook({
            "tool_name": "ask_model_once",
            "tool_input": {"task": "test task"},
            "session_id": WP2A_RUN_ID,
        }, isolated_db)
        assert result.get("action") != "block"


class TestOperationalSliceE2E:
    """Operational-slice E2E (E1 integrated local execution).

    Classification of integration evidence:

    - E2 (subprocess boundary): ``TestHookEnforcement`` exercises the hook as
      the real invocation entry point. The hook enforces policy and grant
      consumption at the dispatch boundary.
    - E1 (integrated local): This class exercises the operational slice
      through the full Scheduler → reservation → Grant → adapter (mock) →
      lifecycle → acceptance path. This is NOT the hook launching execution.
    - E3-local / E3-live (Hermes-host integration): BLOCKED. The hook does
      not launch the operational execution path; the genuine Hermes-host
      integration cannot be exercised safely in this repository. Do not
      label the operational-slice E2E as a real Hermes Desktop E2E.
    """

    def test_operational_slice_full_path(self, isolated_db, mock_server):
        """Operational slice executes the full path with actual content.

        Full path: Scheduler → reservation → Grant → adapter (mock) →
        lifecycle → acceptance → caller-visible result.

        Note: This test does NOT prove the hook launches execution. The hook
        enforcement is tested separately in ``TestHookEnforcement`` (E2).
        The genuine Hermes-host integration gate remains BLOCKED.
        """
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id="wp2a-local-deterministic",
            timeout_s=10.0,
        )
        mock_server.set_success()
        slice_obj = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        task = TaskContract(
            task_id="task-e2e-1", parent_request_id="req-e2e-1",
            objective="Implement a function",
            required_capability="ROUTINE_CODING", task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
            acceptance_criteria=[AcceptanceCriterion(
                criterion_id="objective-satisfied",
                description="Result satisfies objective",
                verification_type=VerificationType.AUTO,
                expected_result="mock-ok",
                mandatory=True)],
        )
        response = slice_obj.execute_task(task)

        # Verify the full path was exercised.
        assert response["status"] == "success"
        assert response["task_state"] == "SUCCEEDED"
        assert response["actual_execution"] is True
        # Actual model content is preserved.
        assert response["content"] == "mock-ok"
        assert response["finish_reason"] == "stop"
        # Invocation result includes content.
        assert response["invocation_result"]["content"] == "mock-ok"
        assert response["invocation_result"]["outcome"] == "COMPLETED_SUCCESSFULLY"
        # Acceptance was genuine (not manufactured).
        assert response["acceptance"]["success"] is True
        # Reservation was consumed.
        conn = sqlite3.connect(isolated_db)
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE run_id=?",
            (WP2A_RUN_ID,)
        ).fetchone()
        conn.close()
        assert row is not None
        assert row[0] == "CONSUMED"

    def test_failure_path_cannot_bypass_contract(self, isolated_db, mock_server):
        """Failure path: provider 500 → execution fails → no acceptance bypass.

        Verifies that a failed execution cannot bypass the TaskContract or
        repeat an ambiguous side effect.
        """
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id="wp2a-local-deterministic",
            timeout_s=10.0,
        )
        mock_server.set_server_error()
        slice_obj = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        task = TaskContract(
            task_id="task-e2e-fail", parent_request_id="req-e2e-fail",
            objective="Will fail",
            required_capability="ROUTINE_CODING", task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
            acceptance_criteria=[AcceptanceCriterion(
                criterion_id="objective-satisfied",
                description="Result satisfies objective",
                verification_type=VerificationType.AUTO,
                expected_result="mock-ok",
                mandatory=True)],
        )
        response = slice_obj.execute_task(task)

        # Execution failed — must not be accepted.
        assert response["status"] in ("blocked", "failed")
        assert response["actual_execution"] is False
        # No content should be returned.
        assert response.get("content") is None

    def test_acceptance_cannot_pass_without_evidence(self, isolated_db, mock_server):
        """Genuine acceptance: criteria without expected_result → PENDING.

        A task with a mandatory criterion that cannot be verified (no
        expected_result) must NOT be accepted, even if execution succeeds.
        """
        adapter = CliProxyApiAdapter(
            base_url=mock_server.base_url,
            api_key="synthetic-test-key",
            model_id="wp2a-local-deterministic",
            timeout_s=10.0,
        )
        mock_server.set_success()
        slice_obj = OperationalMultiProviderSlice(
            db_path=isolated_db, run_id=WP2A_RUN_ID, grant_id=WP2A_GRANT_ID,
            task_class="coding", execution_adapter=adapter
        )
        # Criterion with NO expected_result: cannot be verified deterministically.
        task = TaskContract(
            task_id="task-e2e-noevidence", parent_request_id="req-e2e-ne",
            objective="Cannot be verified",
            required_capability="ROUTINE_CODING", task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
            acceptance_criteria=[AcceptanceCriterion(
                criterion_id="objective-satisfied",
                description="Result satisfies objective",
                verification_type=VerificationType.AUTO,
                # No expected_result: cannot be verified.
                mandatory=True)],
        )
        response = slice_obj.execute_task(task)

        # Execution succeeded but acceptance must be rejected (PENDING criterion).
        # The actual model output is preserved; execution is not misrepresented
        # as failed merely because acceptance failed.
        assert response["status"] == "failed"
        assert response["failure_category"] == "contract-incompatible"
        assert response["actual_execution"] is True
        assert response["execution_outcome"] == "succeeded"
        assert response["acceptance_outcome"] == "rejected"
        assert response["content"] == "mock-ok"


class TestTaskContractFidelity:
    """Test that TaskContract semantics survive conversion without loss."""

    def test_contract_fields_preserved_through_conversion(self):
        """All Orchestrator TaskContract fields survive conversion to Scheduler."""
        from orchestrator.contracts import AcceptanceCriterion as AC
        from orchestrator.contracts import Artifact
        from orchestrator.contracts import ExecutionMode as EM
        from orchestrator.contracts import TaskContract as TC
        from orchestrator.contracts import VerificationType as VT
        from orchestrator.integration import SchedulerAdapter
        from router.scheduler import TaskContract as SchedulerTC

        # Build a fully-populated Orchestrator TaskContract.
        contract = TC(
            task_id="tc-1",
            parent_request_id="pr-1",
            objective="Do something",
            required_capability="ROUTINE_CODING",
            task_class="coding",
            execution_mode_requirement=EM.AGENTIC,
            acceptance_criteria=[AC(
                criterion_id="c1",
                description="Test criterion",
                verification_type=VT.AUTO,
                expected_result="expected-output",
                mandatory=True,
            )],
            dependencies=["dep-1", "dep-2"],
            tools=["tool-a", "tool-b"],
            constraints={"max_output_tokens": 2048},
            expected_artifacts=[Artifact(
                artifact_id="art-1",
                path="/tmp/output.txt",
                artifact_type="file",
            )],
            verification="unit_test",
            fallback_policy="retry_once",
            priority=7,
            required=True,
        )

        adapter = SchedulerAdapter(scheduler=None)
        converted = adapter._convert_contract(contract)

        # Verify all fields are preserved.
        assert isinstance(converted, SchedulerTC)
        assert converted.capability == "ROUTINE_CODING"
        assert converted.task_class == "coding"
        assert converted.allowed_execution_adapters == ["AGENTIC"]
        assert converted.task_id == "tc-1"
        assert converted.parent_request_id == "pr-1"
        assert converted.objective == "Do something"
        # Acceptance criteria: structured list preserves full definitions.
        assert len(converted.acceptance_criteria_structured) == 1
        crit = converted.acceptance_criteria_structured[0]
        assert crit["criterion_id"] == "c1"
        assert crit["description"] == "Test criterion"
        assert crit["verification_type"] == "AUTO"
        assert crit["expected_result"] == "expected-output"
        assert crit["mandatory"] is True
        # Dependencies preserved.
        assert converted.dependencies == ["dep-1", "dep-2"]
        # Tools preserved.
        assert converted.tools == ["tool-a", "tool-b"]
        # Constraints preserved.
        assert converted.constraints == {"max_output_tokens": 2048}
        # Expected artifacts preserved.
        assert len(converted.expected_artifacts) == 1
        assert converted.expected_artifacts[0]["artifact_id"] == "art-1"
        assert converted.expected_artifacts[0]["path"] == "/tmp/output.txt"
        # Verification preserved.
        assert converted.verification == "unit_test"
        # Fallback policy preserved.
        assert converted.fallback_policy == "retry_once"
        # Priority preserved.
        assert converted.priority == 7
        # Required preserved.
        assert converted.required is True


class TestProviderCapacity:
    """Test that Provider capacity distinguishes internal from external."""

    def test_internal_ceiling_is_not_provider_quota(self, isolated_db):
        """Internal capacity ceiling is distinct from Provider quota."""
        from router.scheduler import Scheduler

        sched = Scheduler(db_path=isolated_db)
        from router.scheduler import TaskContract as STC
        decision = sched.schedule(
            STC(capability="ROUTINE_CODING", task_class="coding",
                allowed_execution_adapters=["AGENTIC"]),
            WP2A_RUN_ID, "task-cap-1"
        )
        # Provider quota is UNKNOWN (no Provider-reported capacity).
        assert decision.provider_quota_state == "UNKNOWN"
        assert decision.provider_quota_source == "none"
        # Internal capacity state reflects the internal ceiling check.
        assert decision.quota_state in ("INTERNAL_CAPACITY_OK", "NO_ELIGIBLE_MODEL")
        # Usage state is UNKNOWN (no actual usage data).
        assert decision.usage_state == "UNKNOWN"

    def test_shared_quota_identity_capacity(self, isolated_db):
        """Models sharing a quota identity share the same capacity pool."""
        from router.scheduler import Scheduler

        # Insert a second model with the same quota identity.
        conn = sqlite3.connect(isolated_db)
        conn.execute(
            "INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?,?,?,?)",
            ("model-2", "local-deterministic", "local-test-only",
             "model-2", "model-2", "AVAILABLE", 1, 0, None))
        conn.execute(
            "INSERT OR REPLACE INTO capability_evidence VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("model-2", "ROUTINE_CODING", "coding", "AGENTIC",
             None, "7/7", None, None, None, None,
             None, "fixture", 10, "VERIFIED"))
        conn.execute(
            "INSERT OR REPLACE INTO access_policy VALUES (?,?,?)",
            ("model-2", "NORMAL", None))
        conn.commit()
        conn.close()

        sched = Scheduler(db_path=isolated_db)
        # Create 10 reservations for the shared quota identity (internal ceiling).
        for i in range(10):
            sched.create_reservation(
                "local-test-only", WP2A_RUN_ID, f"model-{i}",
                idempotency_key=f"shared-cap-{i}")

        # Now both models should be rejected (internal capacity exceeded).
        from router.scheduler import TaskContract as STC
        decision = sched.schedule(
            STC(capability="ROUTINE_CODING", task_class="coding",
                allowed_execution_adapters=["AGENTIC"]),
            WP2A_RUN_ID, "task-shared-cap"
        )
        assert decision.selected_model is None
        assert decision.quota_state == "NO_ELIGIBLE_MODEL"
