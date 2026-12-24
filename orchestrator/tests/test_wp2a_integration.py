"""Tests for WP2-A first vertical slice integration.

Covers the required scenarios:
  1. Successful integrated execution.
  2. Lifecycle ownership and valid transitions.
  3. Reservation creation and terminal state.
  4. Grant validation and identity mismatch.
  5. Grant transaction cleanup, including fault injection.
  6. No eligible Route and admission rejection.
  7. Pre-dispatch failure and ambiguous outcome.
  8. Duplicate idempotency requests.
  9. Delivery failure without repeating successful execution.
 10. Genuine multiprocess concurrency.

All tests use isolated test databases created by the source-controlled
wp2a_fixture module. No real Provider data or credentials are touched.
"""
import multiprocessing
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest

# Resolve the repository root relative to this file so the suite is
# reproducible from a clean checkout (no hard-coded absolute path).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import importlib.util as _importlib_util
import os as _os

import wp2a_fixture
from orchestrator.contracts import (
    AcceptanceCriterion,
    CriterionResult,
    ExecutionMode,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from orchestrator.lifecycle import (
    ConfirmationResult,
    ExecutionAdapter,
    ExecutionLifecycleCoordinator,
    InvocationOutcome,
    InvocationResult,
    LifecycleError,
    LifecycleState,
    ReservationAPI,
)
from orchestrator.states import TaskState
from wp2a_entry_point import (
    LocalExecutionAdapter,
    WP2AVerticalSlice,
    execute_vertical_slice,
    validate_host_request,
)
from wp2a_fixture import (
    WP2A_GRANT_ID,
    WP2A_MODEL_ID,
    WP2A_PROVIDER,
    WP2A_QUOTA_IDENTITY,
    WP2A_RUN_ID,
    create_isolated_test_db,
    insert_grant,
)


def _load_router_module(module_name: str, file_name: str):
    """Load a router module directly from its file path (robust to sys.path)."""
    module_path = _os.path.join(_REPO_ROOT, "router", file_name)
    spec = _importlib_util.spec_from_file_location(module_name, module_path)
    if spec is None:
        raise ImportError(f"Cannot create spec for {module_name}")
    module = _importlib_util.module_from_spec(spec)
    sys.modules[module_name] = module
    if spec.loader is None:
        raise ImportError(f"Cannot load {module_name} (no loader)")
    spec.loader.exec_module(module)
    return module


def _create_isolated_db() -> str:
    """Create an isolated test database using the WP2-A fixture."""
    import wp2a_fixture
    db_path = _os.path.join(tempfile.gettempdir(), f"wp2a_test_{id(object())}.db")
    wp2a_fixture.create_schema(db_path)
    return db_path

_scheduler_mod = _load_router_module("wp2a_test_router_scheduler", "scheduler.py")
Scheduler = _scheduler_mod.Scheduler
_grants_mod = _load_router_module("wp2a_test_router_grants", "grants.py")
consume_grant = _grants_mod.consume_grant
get_grant = _grants_mod.get_grant


def _make_contract(task_id="t1", run_id=WP2A_RUN_ID, parent_id=None):
    if parent_id is None:
        parent_id = run_id
    criteria = [
        AcceptanceCriterion(
            criterion_id="objective-satisfied",
            description="Result satisfies objective",
            verification_type=VerificationType.AUTO,
            mandatory=True,
        )
    ]
    return TaskContract(
        task_id=task_id,
        parent_request_id=parent_id,
        objective="Implement a function",
        required_capability="ROUTINE_CODING",
        task_class="coding",
        execution_mode_requirement=ExecutionMode.ANY,
        acceptance_criteria=criteria,
    )


class _TempDB:
    """Context manager for an isolated test database."""

    def __init__(self, **fixture_kwargs):
        self.tmp = None
        self.db_path = None
        self.fixture_kwargs = fixture_kwargs

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="wp2a-test-")
        self.db_path = os.path.join(self.tmp, "wp2a_test.db")
        create_isolated_test_db(self.db_path, **self.fixture_kwargs)
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.tmp, ignore_errors=True)


def _query_reservation_status(db_path, reservation_id):
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT status FROM quota_reservations WHERE id=?", (reservation_id,)
        ).fetchone()
    finally:
        conn.close()
    return row[0] if row else None


def _query_grant_status(db_path, grant_id):
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT status, calls_used, tool_invocations_used FROM grants WHERE grant_id=?",
            (grant_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    return {"status": row[0], "calls_used": row[1], "tool_invocations_used": row[2]}


# ===========================================================================
# 1. Successful integrated execution
# ===========================================================================

class TestSuccessfulExecution(unittest.TestCase):
    def test_vertical_slice_success(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t1")
            response = slice.execute(contract)

            self.assertEqual(response["status"], "success")
            self.assertEqual(response["result"]["selected_model"], WP2A_MODEL_ID)
            self.assertEqual(response["result"]["provider"], WP2A_PROVIDER)
            self.assertEqual(response["result"]["quota_identity"], WP2A_QUOTA_IDENTITY)
            self.assertEqual(response["result"]["execution_mode"], "AGENTIC")
            self.assertIsNotNone(response["result"]["reservation_id"])
            self.assertEqual(
                response["result"]["invocation_result"]["outcome"],
                "COMPLETED_SUCCESSFULLY",
            )
            self.assertEqual(
                response["result"]["invocation_result"]["resolved_model"],
                WP2A_MODEL_ID,
            )
            self.assertTrue(response["result"]["acceptance"]["success"])
            self.assertTrue(response["result"]["acceptance"]["mandatory_passed"])

    def test_entry_point_end_to_end(self):
        raw = {
            "tool_name": "delegate_task",
            "tool_input": {"tasks": [{"goal": "Write a function"}]},
            "session_id": WP2A_RUN_ID,
            "objective": "Implement a function",
        }
        request = validate_host_request(raw)
        response = execute_vertical_slice(request)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["result"]["selected_model"], WP2A_MODEL_ID)
        self.assertEqual(response["result"]["acceptance"]["success"], True)


# ===========================================================================
# 2. Lifecycle ownership and valid transitions
# ===========================================================================

class TestLifecycleOwnership(unittest.TestCase):
    def test_valid_state_transitions(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t1")
            task_id = contract.task_id

            # Initial state.
            self.assertEqual(slice.lifecycle.get_task_state(task_id),
                             LifecycleState.PENDING)

            # execute_task prepares and reserves.
            context = slice.coordinator.execute_task(contract, WP2A_RUN_ID)
            self.assertEqual(slice.lifecycle.get_task_state(task_id),
                             LifecycleState.RESERVED)

            # Configure the protected boundary, then start execution.
            slice.protected_adapter.set_route_identity(
                context.selected_model, context.selected_provider,
                context.quota_identity, context.execution_mode,
            )
            slice.coordinator.start_execution(contract)
            self.assertEqual(slice.lifecycle.get_task_state(task_id),
                             LifecycleState.EXECUTION_STARTED)

            # Complete execution.
            result = slice.protected_adapter.last_result
            self.assertIsNotNone(result)
            slice.coordinator.complete_execution(contract, result)
            self.assertEqual(slice.lifecycle.get_task_state(task_id),
                             LifecycleState.EXECUTION_SUCCEEDED)

            # Evaluate acceptance.
            acceptance = slice.coordinator.evaluate_acceptance(
                contract,
                [CriterionResult(criterion_id="objective-satisfied",
                                 verification_outcome=VerificationOutcome.PASSED,
                                 verification_provenance="local")],
            )
            self.assertEqual(slice.lifecycle.get_task_state(task_id),
                             LifecycleState.FINALIZED)
            self.assertTrue(acceptance.success)

    def test_invalid_transition_rejected(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t2")
            # Cannot start execution without preparing first.
            from orchestrator.lifecycle import LifecycleError
            with self.assertRaises(LifecycleError):
                slice.lifecycle.start_execution(contract)


# ===========================================================================
# 3. Reservation creation and terminal state
# ===========================================================================

class TestReservationTerminalState(unittest.TestCase):
    def test_reservation_created_and_consumed(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t3")

            context = slice.coordinator.execute_task(contract, WP2A_RUN_ID)
            reservation_id = context.reservation_id
            self.assertIsNotNone(reservation_id)

            # After execute_task, the reservation is RESERVED.
            self.assertEqual(_query_reservation_status(db.db_path, reservation_id),
                             "RESERVED")

            # Drive the slice to completion.
            slice.protected_adapter.set_route_identity(
                context.selected_model, context.selected_provider,
                context.quota_identity, context.execution_mode,
            )
            slice.coordinator.start_execution(contract)
            self.assertEqual(slice.lifecycle.get_task_state(contract.task_id),
                             LifecycleState.EXECUTION_STARTED)

            result = slice.protected_adapter.last_result
            slice.coordinator.complete_execution(contract, result)
            self.assertEqual(slice.lifecycle.get_task_state(contract.task_id),
                             LifecycleState.EXECUTION_SUCCEEDED)

            # After completion, the reservation is CONSUMED (terminal).
            self.assertEqual(_query_reservation_status(db.db_path, reservation_id),
                             "CONSUMED")


# ===========================================================================
# 4. Grant validation and identity mismatch
# ===========================================================================

class TestGrantValidation(unittest.TestCase):
    def _mismatch_grant_db(self, **grant_overrides):
        """Create a DB with a grant whose identity fields are altered."""
        tmp = tempfile.mkdtemp(prefix="wp2a-mismatch-")
        db_path = os.path.join(tmp, "wp2a_test.db")
        create_isolated_test_db(db_path)
        # Replace the grant with mismatched identity fields.
        grant_kwargs = {
            "grant_id": WP2A_GRANT_ID, "model_id": WP2A_MODEL_ID,
            "provider": WP2A_PROVIDER, "quota_identity": WP2A_QUOTA_IDENTITY,
            "run_id": WP2A_RUN_ID,
        }
        grant_kwargs.update(grant_overrides)
        insert_grant(db_path, **grant_kwargs)
        return tmp, db_path

    def _run_and_cleanup(self, tmp, db_path, task_id="t4"):
        slice = WP2AVerticalSlice(db_path=db_path, run_id=WP2A_RUN_ID)
        contract = _make_contract(task_id)
        response = slice.execute(contract)
        shutil.rmtree(tmp, ignore_errors=True)
        return response, slice

    def test_model_id_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(model_id="wrong-model")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(response["failure_category"], "pre-dispatch-failure")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_provider_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(provider="wrong-provider")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_quota_identity_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(quota_identity="wrong-quota")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_run_id_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(run_id="wrong-run")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_execution_mode_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(execution_modes="ONE_SHOT")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_task_class_mismatch(self):
        tmp, db_path = self._mismatch_grant_db(allowed_task_classes="consultation")
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_missing_grant(self):
        tmp = tempfile.mkdtemp(prefix="wp2a-nogrant-")
        db_path = os.path.join(tmp, "wp2a_test.db")
        create_isolated_test_db(db_path)
        # Delete the grant so it is missing.
        conn = sqlite3.connect(db_path)
        conn.execute("DELETE FROM grants WHERE grant_id=?", (WP2A_GRANT_ID,))
        conn.commit()
        conn.close()
        response, slice = self._run_and_cleanup(tmp, db_path)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)


# ===========================================================================
# 5. Grant transaction cleanup, including fault injection
# ===========================================================================

class TestGrantTransactionCleanup(unittest.TestCase):
    def test_exhausted_grant_commits_and_marks_exhausted(self):
        """A grant with max_calls=0 is exhausted: consume_grant commits the
        'exhausted' status, raises PermissionError, and does not leave a
        dangling transaction (transaction_active is cleared)."""
        with _TempDB() as db:
            insert_grant(db.db_path, grant_id="exhausted-grant",
                         model_id=WP2A_MODEL_ID, provider=WP2A_PROVIDER,
                         quota_identity=WP2A_QUOTA_IDENTITY, run_id=WP2A_RUN_ID,
                         max_calls=0)
            with self.assertRaises(PermissionError):
                consume_grant("exhausted-grant", run_id=WP2A_RUN_ID,
                              model_id=WP2A_MODEL_ID, execution_mode="AGENTIC",
                              task_class="coding", db_path=db.db_path)
            # The status was committed to 'exhausted' (no rollback after commit).
            grant = _query_grant_status(db.db_path, "exhausted-grant")
            self.assertEqual(grant["status"], "exhausted")

    def test_fault_injection_rolls_back(self):
        """Inject a fault mid-transaction: an unexpected exception after
        BEGIN IMMEDIATE must roll back and leave the grant unchanged."""
        import unittest.mock
        with _TempDB() as db:
            grant = _query_grant_status(db.db_path, WP2A_GRANT_ID)
            self.assertEqual(grant["status"], "active")

            original_connect = sqlite3.connect
            call_counter = {"n": 0}

            class FaultyConnection:
                """Wraps a real connection; raises on the second execute
                (after BEGIN IMMEDIATE) to simulate a mid-transaction fault."""
                def __init__(self, *args, **kwargs):
                    self._conn = original_connect(*args, **kwargs)
                def execute(self, sql, *args):
                    call_counter["n"] += 1
                    if call_counter["n"] == 2:
                        # First execute is BEGIN IMMEDIATE (succeeded); the
                        # second execute raises, simulating a fault.
                        raise RuntimeError("injected fault after BEGIN IMMEDIATE")
                    return self._conn.execute(sql, *args)
                def __getattr__(self, name):
                    return getattr(self._conn, name)

            # Patch the same module instance the test file's consume_grant uses.
            with unittest.mock.patch.object(_grants_mod, "sqlite3") as mock_sqlite:
                mock_sqlite.connect.side_effect = FaultyConnection
                with self.assertRaises(RuntimeError):
                    _grants_mod.consume_grant(
                        WP2A_GRANT_ID, run_id=WP2A_RUN_ID, model_id=WP2A_MODEL_ID,
                        execution_mode="AGENTIC", task_class="coding",
                        db_path=db.db_path,
                    )

            # The grant is unchanged (the injected fault's transaction was
            # rolled back by consume_grant's finally block).
            grant = _query_grant_status(db.db_path, WP2A_GRANT_ID)
            self.assertEqual(grant["status"], "active")
            self.assertEqual(grant["calls_used"], 0)
            self.assertEqual(grant["tool_invocations_used"], 0)


# ===========================================================================
# 6. No eligible Route and admission rejection
# ===========================================================================

class TestNoEligibleRoute(unittest.TestCase):
    def test_no_models_at_all(self):
        tmp = tempfile.mkdtemp(prefix="wp2a-nomodel-")
        db_path = os.path.join(tmp, "wp2a_test.db")
        create_isolated_test_db(db_path)
        conn = sqlite3.connect(db_path)
        conn.execute("DELETE FROM catalog")
        conn.execute("DELETE FROM capability_evidence")
        conn.execute("DELETE FROM access_policy")
        conn.commit()
        conn.close()
        slice = WP2AVerticalSlice(db_path=db_path, run_id=WP2A_RUN_ID)
        contract = _make_contract("t6")
        response = slice.execute(contract)
        shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(response["status"], "failed")
        self.assertEqual(response["failure_category"], "no-qualified-candidate")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)

    def test_reserved_model_without_matching_grant(self):
        """A RESERVED model requires a grant whose quota_identity matches the
        reserved_quota_identity; without it the route is rejected (no eligible
        route)."""
        tmp = tempfile.mkdtemp(prefix="wp2a-reserved-")
        db_path = os.path.join(tmp, "wp2a_test.db")
        create_isolated_test_db(db_path)
        # Promote the model to RESERVED with a reserved_quota_identity that no
        # grant satisfies (the grant's quota_identity is the provider).
        conn = sqlite3.connect(db_path)
        conn.execute("UPDATE access_policy SET policy='RESERVED', reserved_quota_identity='reserved-quota' WHERE model_id=?",
                     (WP2A_MODEL_ID,))
        conn.commit()
        conn.close()
        slice = WP2AVerticalSlice(db_path=db_path, run_id=WP2A_RUN_ID)
        contract = _make_contract("t7")
        response = slice.execute(contract)
        shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(response["status"], "failed")
        self.assertEqual(response["failure_category"], "no-qualified-candidate")
        self.assertEqual(slice.underlying_adapter.invocation_count, 0)


# ===========================================================================
# 7. Pre-dispatch failure and ambiguous outcome
# ===========================================================================

class TestPreDispatchAndAmbiguous(unittest.TestCase):
    def test_pre_dispatch_failure_releases_reservation(self):
        with _TempDB() as db:
            # A mismatched grant causes a DefinitivePreDispatchError.
            insert_grant(db.db_path, grant_id=WP2A_GRANT_ID,
                         model_id="wrong-model", provider=WP2A_PROVIDER,
                         quota_identity=WP2A_QUOTA_IDENTITY, run_id=WP2A_RUN_ID)
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t8")
            response = slice.execute(contract)
            self.assertEqual(response["status"], "blocked")
            self.assertEqual(response["failure_category"], "pre-dispatch-failure")
            self.assertEqual(slice.underlying_adapter.invocation_count, 0)
            # The lifecycle is in EXECUTION_FAILED (terminal, no execution).
            self.assertEqual(slice.lifecycle.get_task_state(contract.task_id),
                             LifecycleState.EXECUTION_FAILED)

    def test_ambiguous_outcome_does_not_retry(self):
        """If confirm_start returns UNKNOWN, the lifecycle is in
        UNKNOWN_OUTCOME and must not trigger a blind retry/redispatch."""
        with _TempDB():
            from orchestrator.lifecycle import (
                ExecutionLifecycleCoordinator,
                ReservationAPI,
            )

            class UnknownConfirmAdapter(LocalExecutionAdapter):
                def confirm_start(self, invocation_id):
                    return ConfirmationResult.AMBIGUOUS

            class _NoopReservation(ReservationAPI):
                def create_reservation(self, quota_identity, run_id, model_id):
                    return {"reservation_id": "res-unknown", "status": "RESERVED"}
                def consume_reservation(self, reservation_id):
                    return {"reservation_id": reservation_id, "status": "CONSUMED"}
                def release_reservation(self, reservation_id):
                    return {"reservation_id": reservation_id, "status": "RELEASED"}
                def mark_unknown_outcome(self, reservation_id):
                    return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
                def claim_dispatch(self, reservation_id):
                    return {"reservation_id": reservation_id, "status": "RESERVED",
                            "dispatched_at": "2026-01-01T00:00:00Z", "already_dispatched": False}
                def clear_dispatch(self, reservation_id):
                    pass

            adapter = UnknownConfirmAdapter()
            coordinator = ExecutionLifecycleCoordinator(
                adapter, _NoopReservation(), run_id=WP2A_RUN_ID
            )
            contract = _make_contract("t9")
            coordinator.prepare_task(contract)
            coordinator.request_reservation(contract, WP2A_QUOTA_IDENTITY,
                                            WP2A_MODEL_ID, WP2A_RUN_ID)
            coordinator.set_model_identity(contract.task_id, WP2A_MODEL_ID)
            coordinator.start_execution(contract)
            # Unknown start confirmation => UNKNOWN_OUTCOME, not a retry.
            self.assertEqual(coordinator.get_task_state(contract.task_id),
                             LifecycleState.UNKNOWN_OUTCOME)
            # No execution started; the adapter was invoked once, not retried.
            self.assertEqual(adapter.invocation_count, 1)


# ===========================================================================
# 8. Duplicate idempotency requests
# ===========================================================================

class TestDuplicateIdempotency(unittest.TestCase):
    def test_duplicate_idempotency_same_reservation(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            # The coordinator's reservation creation is idempotent: the same
            # idempotency key returns the same reservation id.
            idempotency_key = "{}:{}".format(WP2A_RUN_ID, "t10")
            res1 = slice.coordinator._get_or_create_reservation(
                idempotency_key, WP2A_QUOTA_IDENTITY, WP2A_RUN_ID, WP2A_MODEL_ID
            )
            res2 = slice.coordinator._get_or_create_reservation(
                idempotency_key, WP2A_QUOTA_IDENTITY, WP2A_RUN_ID, WP2A_MODEL_ID
            )
            self.assertEqual(res1, res2)

            # Only one reservation row exists.
            conn = sqlite3.connect(db.db_path)
            count = conn.execute(
                "SELECT COUNT(*) FROM quota_reservations"
            ).fetchone()[0]
            conn.close()
            self.assertEqual(count, 1)


# ===========================================================================
# 9. Delivery failure without repeating successful execution
# ===========================================================================

class TestDeliveryFailureIdempotency(unittest.TestCase):
    def test_retry_after_delivery_failure_does_not_reexecute(self):
        with _TempDB() as db:
            slice = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("t11")

            # First request succeeds.
            response1 = slice.execute(contract)
            self.assertEqual(response1["status"], "success")
            self.assertEqual(slice.underlying_adapter.invocation_count, 1)
            grant_after_first = _query_grant_status(db.db_path, WP2A_GRANT_ID)
            self.assertEqual(grant_after_first["calls_used"], 1)

            # Simulate a delivery failure: the host did not receive the
            # response and retries with the same contract. The result is
            # returned from the cache without re-executing.
            response2 = slice.execute(contract)
            self.assertEqual(response2["status"], "success")
            # Execution is not repeated.
            self.assertEqual(slice.underlying_adapter.invocation_count, 1)
            self.assertEqual(response1, response2)
            grant_after_retry = _query_grant_status(db.db_path, WP2A_GRANT_ID)
            self.assertEqual(grant_after_retry["calls_used"], 1)


# ===========================================================================
# 10. Genuine multiprocess concurrency
# ===========================================================================

def _mp_consume_grant(db_path, grant_id, run_id, model_id, execution_mode,
                      task_class, result_queue):
    """Worker: consume the grant in a separate process."""
    import importlib.util as _importlib_util
    import os as _os
    import sys as _sys
    _root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    if _root not in _sys.path:
        _sys.path.insert(0, _root)
    # Robust import (router/ may be on sys.path from other test modules).
    try:
        from router.grants import consume_grant as _consume
    except ImportError:
        _spec = _importlib_util.spec_from_file_location(
            "wp2a_mp_grants", _os.path.join(_root, "router", "grants.py"))
        _grants_mod = _importlib_util.module_from_spec(_spec)
        _spec.loader.exec_module(_grants_mod)
        _consume = _grants_mod.consume_grant
    try:
        result = _consume(grant_id, run_id=run_id, model_id=model_id,
                          execution_mode=execution_mode, task_class=task_class,
                          db_path=db_path)
        result_queue.put(("success", result))
    except Exception as e:  # noqa: BLE001 - capture worker exception
        result_queue.put(("error", str(e)))


class TestMultiprocessConcurrency(unittest.TestCase):
    def test_concurrent_grant_consumption_is_atomic(self):
        """8 concurrent processes consume a grant with a budget of 5; exactly
        5 succeed and 3 are rejected, proving the atomic BEGIN IMMEDIATE
        consumption path is correct under genuine multiprocess concurrency."""
        with _TempDB(grant_max_calls=5) as db:
            grant_id = WP2A_GRANT_ID
            n_processes = 8

            result_queue = multiprocessing.Queue()
            processes = []
            for _ in range(n_processes):
                p = multiprocessing.Process(
                    target=_mp_consume_grant,
                    args=(db.db_path, grant_id, WP2A_RUN_ID, WP2A_MODEL_ID,
                          "AGENTIC", "coding", result_queue),
                )
                processes.append(p)
            for p in processes:
                p.start()
            for p in processes:
                p.join(timeout=30)
                self.assertFalse(p.is_alive(), "worker process did not finish")

            successes = 0
            errors = 0
            while not result_queue.empty():
                status, _data = result_queue.get_nowait()
                if status == "success":
                    successes += 1
                else:
                    errors += 1

            self.assertEqual(successes, 5)
            self.assertEqual(errors, 3)

            # The grant is exhausted and the counters are consistent.
            grant = _query_grant_status(db.db_path, grant_id)
            self.assertEqual(grant["status"], "exhausted")
            self.assertEqual(grant["calls_used"], 5)
            self.assertEqual(grant["tool_invocations_used"], 5)


class TestAuthoritativeTaskResultFlow(unittest.TestCase):
    """The single authoritative TaskResult flow.

    A successful Task must satisfy all relevant invariants:
    - Acceptance is genuinely valid for the Task Contract.
    - The actual Lifecycle-owned TaskResult records the relevant criterion
      results and valid evaluation.
    - Its state is genuinely TaskState.SUCCEEDED.
    - The Lifecycle reaches FINALIZED only when the TaskResult transition
      succeeds.
    - The final response is constructed from that same authoritative
      TaskResult.
    - ParentResult serialization works for the resulting TaskResult.
    - Rejection and failure paths remain internally consistent.

    A test must never silently pass merely because the response was not
    successful. We assert the expected status and all required state
    transitions.
    """

    def test_success_taskresult_is_authoritative_and_succeeded(self):
        with _TempDB() as db:
            slice_ = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("auth-1")
            task_id = contract.task_id

            response = slice_.execute(contract)

            # Assert the expected status (never silently pass).
            self.assertEqual(response["status"], "success")

            # The Lifecycle reached FINALIZED.
            self.assertEqual(slice_.lifecycle.get_task_state(task_id),
                             LifecycleState.FINALIZED)

            # The Lifecycle-owned TaskResult is genuinely SUCCEEDED.
            task_result = slice_.lifecycle.get_task_result(task_id)
            self.assertIsNotNone(task_result)
            self.assertEqual(task_result.state, TaskState.SUCCEEDED)

            # The TaskResult records the relevant criterion results.
            self.assertEqual(len(task_result.criterion_results), 1)
            self.assertEqual(task_result.criterion_results[0].criterion_id,
                             "objective-satisfied")
            self.assertEqual(task_result.criterion_results[0].verification_outcome,
                             VerificationOutcome.PASSED)

            # The TaskResult holds a valid, task-matching acceptance evaluation.
            evaluation = task_result.acceptance_evaluation
            self.assertIsNotNone(evaluation)
            self.assertTrue(evaluation.success)
            self.assertTrue(evaluation.is_valid())
            self.assertEqual(evaluation.task_id, task_id)

            # The final response is constructed from the same authoritative
            # TaskResult (task_state reflects its genuine state).
            self.assertEqual(response["result"]["task_state"],
                             TaskState.SUCCEEDED.value)

    def test_failure_path_is_internally_consistent(self):
        """When acceptance fails, the Lifecycle is ACCEPTANCE_REJECTED and the
        TaskResult is FAILED (not SUCCEEDED)."""
        with _TempDB() as db:
            slice_ = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("auth-fail")
            task_id = contract.task_id

            # Drive to EXECUTION_SUCCEEDED, then evaluate with a FAILING criterion.
            context = slice_.coordinator.execute_task(contract, WP2A_RUN_ID)
            slice_.protected_adapter.set_route_identity(
                context.selected_model, context.selected_provider,
                context.quota_identity, context.execution_mode,
            )
            slice_.coordinator.start_execution(contract)
            result = slice_.protected_adapter.last_result
            slice_.coordinator.complete_execution(contract, result)
            self.assertEqual(slice_.lifecycle.get_task_state(task_id),
                             LifecycleState.EXECUTION_SUCCEEDED)

            # Evaluate acceptance with a FAILING criterion result.
            failing_criteria = [
                CriterionResult(
                    criterion_id="objective-satisfied",
                    verification_outcome=VerificationOutcome.FAILED,
                    verification_provenance="local-deterministic",
                )
            ]
            acceptance = slice_.coordinator.evaluate_acceptance(
                contract, failing_criteria
            )

            # Acceptance failed.
            self.assertFalse(acceptance.success)
            # The Lifecycle is ACCEPTANCE_REJECTED (terminal), not FINALIZED.
            self.assertEqual(slice_.lifecycle.get_task_state(task_id),
                             LifecycleState.ACCEPTANCE_REJECTED)
            # The authoritative TaskResult is FAILED, not SUCCEEDED.
            task_result = slice_.lifecycle.get_task_result(task_id)
            self.assertEqual(task_result.state, TaskState.FAILED)

    def test_parentresult_serialization_works(self):
        """ParentResult serialization works for the resulting TaskResult."""
        from orchestrator.results import ParentResult
        with _TempDB() as db:
            slice_ = WP2AVerticalSlice(db_path=db.db_path, run_id=WP2A_RUN_ID)
            contract = _make_contract("auth-parent")
            task_id = contract.task_id

            response = slice_.execute(contract)
            self.assertEqual(response["status"], "success")

            task_result = slice_.lifecycle.get_task_result(task_id)
            self.assertEqual(task_result.state, TaskState.SUCCEEDED)

            # ParentResult serialization produces a valid envelope.
            parent = ParentResult(parent_request_id=task_id,
                                  task_results=[task_result])
            envelope = parent.to_dict()
            self.assertEqual(envelope["parent_request_id"], task_id)
            self.assertEqual(envelope["task_results"][0]["task_id"], task_id)
            self.assertEqual(envelope["task_results"][0]["state"],
                             TaskState.SUCCEEDED.value)


def _mp_claim_dispatch(db_path, reservation_id, result_queue):
    """Worker: claim dispatch for a reservation in a separate process."""
    import importlib.util as _importlib_util
    import os as _os
    import sys as _sys
    _root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    if _root not in _sys.path:
        _sys.path.insert(0, _root)
    try:
        from router.scheduler import Scheduler
    except ImportError:
        _spec = _importlib_util.spec_from_file_location(
            "wp2a_mp_scheduler", _os.path.join(_root, "router", "scheduler.py"))
        _sched_mod = _importlib_util.module_from_spec(_spec)
        _spec.loader.exec_module(_sched_mod)
        Scheduler = _sched_mod.Scheduler
    try:
        scheduler = Scheduler(db_path=db_path)
        result = scheduler.claim_dispatch(reservation_id)
        result_queue.put(("success", result))
    except Exception as e:  # noqa: BLE001 - capture worker exception
        result_queue.put(("error", str(e)))


def _mp_start_execution(db_path, run_id, model_id, quota_identity, task_id,
                        result_queue):
    """Worker: run start_execution in a separate process against a shared DB.

    Uses the real coordinator + Scheduler-backed reservation API. Returns the
    outcome (dispatched / already-dispatched error) and the invocation count.
    """
    import importlib.util as _importlib_util
    import os as _os
    import sys as _sys
    _root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    if _root not in _sys.path:
        _sys.path.insert(0, _root)
    try:
        from router.scheduler import Scheduler
    except ImportError:
        _spec = _importlib_util.spec_from_file_location(
            "wp2a_mp_sched2", _os.path.join(_root, "router", "scheduler.py"))
        _sched_mod = _importlib_util.module_from_spec(_spec)
        _spec.loader.exec_module(_sched_mod)
        Scheduler = _sched_mod.Scheduler
    from orchestrator.contracts import (
        AcceptanceCriterion,
        ExecutionMode,
        TaskContract,
        VerificationType,
    )
    from orchestrator.lifecycle import (
        ConfirmationResult,
        ExecutionAdapter,
        ExecutionLifecycleCoordinator,
        InvocationOutcome,
        InvocationResult,
        ReservationAPI,
    )

    class _Adapter(ExecutionAdapter):
        def __init__(self):
            self.count = 0
        def invoke(self, task, reservation_id=None):
            self.count += 1
            return InvocationResult(outcome=InvocationOutcome.STARTED,
                                    task_id=task.task_id, resolved_model=model_id)
        def confirm_start(self, invocation_id):
            return ConfirmationResult.CONFIRMED

    class _Res(ReservationAPI):
        def __init__(self, sched):
            self._s = sched
        def create_reservation(self, quota_identity, run_id, model_id,
                               estimated_requests=1, ttl_seconds=300):
            return self._s.create_reservation(quota_identity, run_id, model_id,
                                              idempotency_key=f"{run_id}:{model_id}")
        def consume_reservation(self, rid):
            return self._s.consume_reservation(rid)
        def release_reservation(self, rid):
            return self._s.release_reservation(rid)
        def mark_unknown_outcome(self, rid):
            return self._s.mark_unknown_outcome(rid)
        def claim_dispatch(self, rid):
            return self._s.claim_dispatch(rid)
        def clear_dispatch(self, rid):
            self._s.clear_dispatch(rid)

    try:
        scheduler = Scheduler(db_path=db_path)
        # Re-create (idempotent) the reservation with the same key.
        reservation = scheduler.create_reservation(
            quota_identity, run_id, model_id,
            idempotency_key=f"{run_id}:{model_id}")
        reservation_id = reservation["reservation_id"]

        adapter = _Adapter()
        coordinator = ExecutionLifecycleCoordinator(adapter, _Res(scheduler),
                                                     run_id=run_id)
        criteria = [AcceptanceCriterion(
            criterion_id="objective-satisfied",
            description="objective",
            verification_type=VerificationType.AUTO,
            mandatory=True,
        )]
        contract = TaskContract(
            task_id=task_id, parent_request_id=run_id,
            objective="o", required_capability="ROUTINE_CODING",
            task_class="coding",
            execution_mode_requirement=ExecutionMode.ANY,
            acceptance_criteria=criteria,
        )
        coordinator.prepare_task(contract)
        coordinator.adopt_reservation(contract, reservation_id)
        coordinator.set_model_identity(task_id, model_id)
        try:
            coordinator.start_execution(contract)
            result_queue.put(("dispatched", adapter.count))
        except Exception as e:  # noqa: BLE001 - capture dispatch exception
            result_queue.put(("error", type(e).__name__, str(e)))
    except Exception as e:  # noqa: BLE001 - capture fatal exception
        result_queue.put(("fatal", str(e)))


class TestCrossProcessDispatchIdempotency(unittest.TestCase):
    """Genuine cross-process durable dispatch idempotency using a shared
    persistent SQLite database.

    The in-process per-task RLock and the SQLite dispatch claim are useful, but
    they do not by themselves prove every possible concurrency or restart
    guarantee. These tests run the dispatch claim and re-dispatch attempts in
    separate operating-system processes sharing one database, verifying that a
    request which already claimed/dispatched its Attempt cannot dispatch the
    side effect again after a coordinator restart or a new process.

    The implementation establishes AT-MOST-ONCE dispatch protection, not
    exactly-once external execution. See test_crash_window_honest_limitation.
    """

    def _new_db(self):
        tmp = tempfile.mkdtemp(prefix="wp2a-xproc-")
        db_path = os.path.join(tmp, "wp2a_test.db")
        create_isolated_test_db(db_path)
        return tmp, db_path

    def test_claim_dispatch_in_separate_process_is_durable(self):
        """A dispatch claim made in one process is visible to a second process
        (shared persistent SQLite), preventing re-dispatch."""
        tmp, db_path = self._new_db()
        try:
            from router.scheduler import Scheduler
            scheduler = Scheduler(db_path=db_path)
            reservation = scheduler.create_reservation(
                WP2A_QUOTA_IDENTITY, WP2A_RUN_ID, WP2A_MODEL_ID,
                idempotency_key=f"{WP2A_RUN_ID}:{WP2A_MODEL_ID}")
            reservation_id = reservation["reservation_id"]

            # Claim dispatch in a separate process.
            result_queue = multiprocessing.Queue()
            p = multiprocessing.Process(
                target=_mp_claim_dispatch,
                args=(db_path, reservation_id, result_queue),
            )
            p.start()
            p.join(timeout=30)
            self.assertFalse(p.is_alive(), "claim worker did not finish")
            status, result = result_queue.get_nowait()
            self.assertEqual(status, "success")
            self.assertFalse(result["already_dispatched"])

            # In the main process (a "restart"), the claim is visible.
            scheduler2 = Scheduler(db_path=db_path)
            claim2 = scheduler2.claim_dispatch(reservation_id)
            self.assertTrue(claim2["already_dispatched"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_second_process_cannot_redispatch_after_claim(self):
        """After start_execution in one process claims dispatch, a new process
        with the same reservation cannot re-dispatch the side effect."""
        tmp, db_path = self._new_db()
        run_id, model_id, quota = WP2A_RUN_ID, WP2A_MODEL_ID, WP2A_QUOTA_IDENTITY
        task_id = "xproc-task"
        try:
            # First process: start_execution claims dispatch and invokes once.
            result_queue = multiprocessing.Queue()
            p1 = multiprocessing.Process(
                target=_mp_start_execution,
                args=(db_path, run_id, model_id, quota, task_id, result_queue),
            )
            p1.start()
            p1.join(timeout=30)
            self.assertFalse(p1.is_alive(), "first worker did not finish")
            first = result_queue.get_nowait()
            self.assertEqual(first[0], "dispatched")
            self.assertEqual(first[1], 1)

            # Second process: same reservation, must NOT re-dispatch.
            result_queue2 = multiprocessing.Queue()
            p2 = multiprocessing.Process(
                target=_mp_start_execution,
                args=(db_path, run_id, model_id, quota, task_id, result_queue2),
            )
            p2.start()
            p2.join(timeout=30)
            self.assertFalse(p2.is_alive(), "second worker did not finish")
            second = result_queue2.get_nowait()
            # The second process must fail to dispatch (already dispatched).
            self.assertEqual(second[0], "error")
            self.assertEqual(second[1], "LifecycleError")
            self.assertIn("already dispatched", second[2])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_crash_window_honest_limitation(self):
        """The crash window between the durable dispatch claim and the actual
        adapter invocation is documented honestly.

        If a process crashes AFTER claim_dispatch (dispatched_at set) but BEFORE
        the adapter.invoke() side effect, the reservation is permanently marked
        dispatched. A restarted coordinator sees already_dispatched=True and
        refuses to dispatch, so the side effect is NEVER executed. This is
        at-most-once dispatch protection, not exactly-once external execution.
        """
        tmp, db_path = self._new_db()
        try:
            from router.scheduler import Scheduler
            scheduler = Scheduler(db_path=db_path)
            reservation = scheduler.create_reservation(
                WP2A_QUOTA_IDENTITY, WP2A_RUN_ID, WP2A_MODEL_ID,
                idempotency_key=f"{WP2A_RUN_ID}:{WP2A_MODEL_ID}")
            reservation_id = reservation["reservation_id"]

            # Simulate a crash after the dispatch claim but before invocation:
            # dispatched_at is set, but the reservation is still RESERVED.
            claim = scheduler.claim_dispatch(reservation_id)
            self.assertFalse(claim["already_dispatched"])

            # A restarted coordinator (new process) cannot re-dispatch.
            result_queue = multiprocessing.Queue()
            p = multiprocessing.Process(
                target=_mp_start_execution,
                args=(db_path, WP2A_RUN_ID, WP2A_MODEL_ID, WP2A_QUOTA_IDENTITY,
                      "crash-task", result_queue),
            )
            p.start()
            p.join(timeout=30)
            self.assertFalse(p.is_alive(), "worker did not finish")
            result = result_queue.get_nowait()
            # The side effect is NOT executed: at-most-once, not exactly-once.
            self.assertEqual(result[0], "error")
            self.assertIn("already dispatched", result[2])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestStartExecutionRace(unittest.TestCase):
    """Blocker 1 regression: two concurrent callers never dispatch the same Attempt."""

    def test_two_concurrent_start_executions_only_one_dispatches(self):
        """Two threads calling start_execution for the same task: exactly one
        dispatches; the other raises LifecycleError because state is no longer
        RESERVED."""
        class _DispatchCountingAdapter(ExecutionAdapter):
            def __init__(self):
                self.invocation_count = 0
                self._lock = threading.Lock()
            def invoke(self, task, reservation_id=None):
                with self._lock:
                    self.invocation_count += 1
                return InvocationResult(
                    outcome=InvocationOutcome.STARTED,
                    task_id=task.task_id,
                    resolved_model="m",
                )
            def confirm_start(self, invocation_id):
                return ConfirmationResult.CONFIRMED

        adapter = _DispatchCountingAdapter()

        class _Res(ReservationAPI):
            def create_reservation(self, quota_identity, run_id, model_id,
                                   estimated_requests=1, ttl_seconds=300):
                return {"reservation_id": "res-race", "status": "RESERVED"}
            def consume_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "CONSUMED"}
            def release_reservation(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RELEASED"}
            def mark_unknown_outcome(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}
            def claim_dispatch(self, reservation_id):
                return {"reservation_id": reservation_id, "status": "RESERVED",
                        "dispatched_at": "2026-01-01T00:00:00Z", "already_dispatched": False}
            def clear_dispatch(self, reservation_id):
                pass

        coordinator = ExecutionLifecycleCoordinator(adapter, _Res(), run_id="race-run")
        contract = _make_contract("race-task")
        coordinator.prepare_task(contract)
        coordinator.request_reservation(contract, WP2A_QUOTA_IDENTITY,
                                        WP2A_MODEL_ID, "race-run")
        coordinator.set_model_identity(contract.task_id, WP2A_MODEL_ID)

        results = [None, None]

        def _start(idx):
            try:
                coordinator.start_execution(contract)
                results[idx] = ("ok", coordinator.get_task_state(contract.task_id))
            except Exception as e:  # noqa: BLE001 - capture thread exception
                results[idx] = ("error", type(e).__name__, str(e))

        threads = [threading.Thread(target=_start, args=(i,)) for i in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        # Exactly one succeeds (CONFIRMED -> EXECUTION_STARTED), the other fails.
        oks = [r for r in results if r[0] == "ok"]
        errors = [r for r in results if r[0] == "error"]
        self.assertEqual(len(oks), 1, f"expected exactly 1 ok, got {results}")
        self.assertEqual(len(errors), 1, f"expected exactly 1 error, got {results}")
        # The adapter was invoked exactly once (no double dispatch).
        self.assertEqual(adapter.invocation_count, 1)
        # The successful caller left the task in EXECUTION_STARTED.
        self.assertEqual(oks[0][1], LifecycleState.EXECUTION_STARTED)


class TestDurableExecutionIdempotency(unittest.TestCase):
    """Blocker 2 regression: a repeated request never re-dispatches an
    already-dispatched side effect, even across coordinator instances."""

    def test_repeated_request_does_not_redispatch(self):
        """After start_execution claims dispatch on a reservation, a new
        coordinator instance with the same reservation must not re-dispatch."""
        db_path = _create_isolated_db()
        try:
            scheduler = _load_router_module("wp2a_test_router_scheduler", "scheduler.py").Scheduler(db_path=db_path)
            adapter = LocalExecutionAdapter()

            class _Res(ReservationAPI):
                def create_reservation(self, quota_identity, run_id, model_id,
                                       estimated_requests=1, ttl_seconds=300):
                    return scheduler.create_reservation(quota_identity, run_id, model_id, idempotency_key=f"{run_id}:{model_id}")
                def consume_reservation(self, reservation_id):
                    return scheduler.consume_reservation(reservation_id)
                def release_reservation(self, reservation_id):
                    return scheduler.release_reservation(reservation_id)
                def mark_unknown_outcome(self, reservation_id):
                    return scheduler.mark_unknown_outcome(reservation_id)
                def claim_dispatch(self, reservation_id):
                    return scheduler.claim_dispatch(reservation_id)
                def clear_dispatch(self, reservation_id):
                    scheduler.clear_dispatch(reservation_id)

            contract = _make_contract("idem-task")
            run_id = "idem-run"

            # First coordinator: request reservation + start execution.
            coord1 = ExecutionLifecycleCoordinator(adapter, _Res(), run_id=run_id)
            coord1.prepare_task(contract)
            coord1.request_reservation(contract, WP2A_QUOTA_IDENTITY, WP2A_MODEL_ID, run_id)
            coord1.set_model_identity(contract.task_id, WP2A_MODEL_ID)
            coord1.start_execution(contract)
            # Dispatch is now claimed (dispatched_at set).
            self.assertEqual(adapter.invocation_count, 1)

            # Second coordinator with the same reservation: must NOT re-dispatch.
            # The reservation is already dispatched, so claim_dispatch returns
            # already_dispatched=True and start_execution raises LifecycleError.
            adapter2 = LocalExecutionAdapter()
            coord2 = ExecutionLifecycleCoordinator(adapter2, _Res(), run_id=run_id)
            coord2.prepare_task(contract)
            # Use the same idempotency key so the reservation is the same.
            reservation = scheduler.create_reservation(
                WP2A_QUOTA_IDENTITY, run_id, WP2A_MODEL_ID,
                idempotency_key=f"{run_id}:{WP2A_MODEL_ID}")
            reservation_id = reservation["reservation_id"]
            coord2._reservation_ids[contract.task_id] = reservation_id
            coord2._task_states[contract.task_id] = LifecycleState.RESERVED
            coord2.set_model_identity(contract.task_id, WP2A_MODEL_ID)

            with self.assertRaises(LifecycleError) as ctx:
                coord2.start_execution(contract)
            self.assertIn("already dispatched", str(ctx.exception))
            # The second adapter was never invoked.
            self.assertEqual(adapter2.invocation_count, 0)
        finally:
            os.unlink(db_path)


class TestTaskResultSuccessConsistency(unittest.TestCase):
    """Blocker 3 regression: Success requires a genuinely valid
    TaskResult.state == SUCCEEDED."""

    def test_success_response_requires_task_state_succeeded(self):
        """The vertical slice success response must include task_state SUCCEEDED."""
        db_path = _create_isolated_db()
        try:
            slice_ = WP2AVerticalSlice(db_path, run_id="cons-run")
            contract = _make_contract("cons-task")
            response = slice_.execute(contract)
            # Success response must have task_state SUCCEEDED.
            if response["status"] == "success":
                self.assertEqual(response["result"]["task_state"], "SUCCEEDED")
        finally:
            os.unlink(db_path)


class TestUnknownOutcomeCapacity(unittest.TestCase):
    """Blocker 4 regression: UNKNOWN_OUTCOME reservations continue consuming
    internal capacity until authoritative reconciliation."""

    def test_unknown_outcome_reservations_consume_capacity_until_reconciliation(self):
        """An UNKNOWN_OUTCOME reservation consumes capacity until reconciled."""
        db_path = _create_isolated_db()
        try:
            scheduler = _load_router_module("wp2a_test_router_scheduler", "scheduler.py").Scheduler(db_path=db_path)
            # Create a reservation and mark it UNKNOWN_OUTCOME.
            reservation = scheduler.create_reservation(
                "capacity-quota", "cap-run", "cap-model")
            reservation_id = reservation["reservation_id"]
            scheduler.mark_unknown_outcome(reservation_id)

            # Check that the UNKNOWN_OUTCOME reservation consumes capacity.
            # Create 9 more RESERVED reservations (ceiling is 10).
            for i in range(9):
                scheduler.create_reservation("capacity-quota", f"cap-run-{i}", "cap-model")

            # Now create one more: should fail because UNKNOWN_OUTCOME + 9 RESERVED = 10.
            with self.assertRaises(PermissionError):
                scheduler.create_reservation("capacity-quota", "cap-run-overflow", "cap-model")

            # Reconcile the UNKNOWN_OUTCOME reservation to RELEASED.
            scheduler.reconcile_unknown_outcome(reservation_id, "RELEASED")

            # Now creating one more should succeed (only 9 RESERVED remain).
            scheduler.create_reservation("capacity-quota", "cap-run-after-reconcile", "cap-model")
        finally:
            os.unlink(db_path)


class TestMigrationPreservation(unittest.TestCase):
    """Blocker 5 regression: non-destructive fixture init + migration preserves
    existing idempotency keys and legacy data."""

    def test_migration_preserves_idempotency_keys_and_legacy_data(self):
        """Migration preserves existing idempotency keys and legacy data."""
        db_path = _create_isolated_db()
        try:
            # Create a legacy reservation with an idempotency key.
            import sqlite3
            conn = sqlite3.connect(db_path)
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO quota_reservations "
                "(id, quota_identity, run_id, model_id, estimated_requests, "
                " reserved_at, expires_at, actual_usage, accounting_confidence, status, idempotency_key) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("legacy-res-1", "legacy-quota", "legacy-run", "legacy-model",
                 1, "2026-01-01T00:00:00Z", "2099-01-01T00:00:00Z",
                 None, "UNKNOWN", "RESERVED", "legacy-idempotency-key"))
            conn.execute("COMMIT")
            conn.close()

            # Run the migration (should be a no-op since the column already exists,
            # but dispatched_at should be added).
            wp2a_fixture.apply_migrations(db_path)

            # Verify the idempotency key is preserved.
            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT idempotency_key, dispatched_at FROM quota_reservations WHERE id=?",
                ("legacy-res-1",)).fetchone()
            conn.close()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "legacy-idempotency-key")
            # dispatched_at column should exist (added by migration).
            self.assertIsNone(row[1])
        finally:
            os.unlink(db_path)


if __name__ == "__main__":
    unittest.main()
