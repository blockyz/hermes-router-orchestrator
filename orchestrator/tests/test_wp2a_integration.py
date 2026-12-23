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
import unittest
import sys
import os
import tempfile
import shutil
import sqlite3
import multiprocessing

# Resolve the repository root relative to this file so the suite is
# reproducible from a clean checkout (no hard-coded absolute path).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from wp2a_fixture import (
    create_isolated_test_db, insert_model, insert_grant,
    WP2A_MODEL_ID, WP2A_PROVIDER, WP2A_QUOTA_IDENTITY,
    WP2A_GRANT_ID, WP2A_RUN_ID,
)
from wp2a_entry_point import (
    WP2AVerticalSlice, LocalExecutionAdapter, ProtectedDispatchBoundaryAdapter,
    validate_host_request, construct_task_contract, execute_vertical_slice,
    HostRequest,
)
from orchestrator.contracts import (
    TaskContract, AcceptanceCriterion, VerificationType, VerificationOutcome,
    CriterionResult, ExecutionMode,
)
from orchestrator.lifecycle import (
    LifecycleState, DefinitivePreDispatchError, ConfirmationResult,
)
from orchestrator.integration import IntegrationError
import importlib.util as _importlib_util
import os as _os

def _load_router_module(module_name: str, file_name: str):
    """Load a router module directly from its file path (robust to sys.path)."""
    module_path = _os.path.join(_REPO_ROOT, "router", file_name)
    spec = _importlib_util.spec_from_file_location(module_name, module_path)
    module = _importlib_util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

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
        grant_kwargs = dict(
            grant_id=WP2A_GRANT_ID, model_id=WP2A_MODEL_ID,
            provider=WP2A_PROVIDER, quota_identity=WP2A_QUOTA_IDENTITY,
            run_id=WP2A_RUN_ID,
        )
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
        with _TempDB() as db:
            from orchestrator.lifecycle import (
                ExecutionLifecycleCoordinator, InvocationResult,
                InvocationOutcome, ReservationAPI,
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
            idempotency_key = "%s:%s" % (WP2A_RUN_ID, "t10")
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
    import sys as _sys
    import os as _os
    import importlib.util as _importlib_util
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
    except Exception as e:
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


if __name__ == "__main__":
    unittest.main()
