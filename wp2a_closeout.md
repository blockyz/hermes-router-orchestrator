# WP2-A Closeout Report

## Mission Outcome: COMPLETED — NOT ACCEPTED (pending review)

## Summary
WP2-A first local vertical slice is complete and pushed to `origin/main`.
All 9 independently verified defects have been fixed. Five additional
acceptance blockers have been fixed and demonstrated. Comprehensive tests
added and passing.

## Committed SHA
`3b54605305880d079e34a2fcd0220bd3ce31bb0c`

## Files Changed (9 files, +744 / -204)
- `orchestrator/integration.py` — SchedulerReservationAPI: claim_dispatch, clear_dispatch
- `orchestrator/lifecycle.py` — RLock for per-task locks; start_execution holds
  lock across adapter.invoke; durable execution idempotency via claim_dispatch
- `orchestrator/tests/test_execution_trace.py` — FakeReservationAPI: claim_dispatch, clear_dispatch
- `orchestrator/tests/test_orchestrator.py` — FakeReservationAPI, FakeScheduler: claim_dispatch, clear_dispatch
- `orchestrator/tests/test_wp2a_integration.py` — NEW: 5 regression tests for the 5 blockers
- `router/registry.py` — schema: dispatched_at column; migration preserves idempotency keys
- `router/scheduler.py` — claim_dispatch, clear_dispatch; UNKNOWN_OUTCOME consumes capacity
- `wp2a_entry_point.py` — TaskResult.state == SUCCEEDED check in success response
- `wp2a_fixture.py` — schema: dispatched_at column; migration preserves idempotency keys

## Blockers Fixed

### Blocker 1: Race in start_execution()
**Root cause:** The initial RESERVED check was under the per-task lock, but
adapter.invoke() was called outside the lock. Two concurrent callers could
both see RESERVED and both dispatch.

**Fix:** Changed the per-task lock to an RLock (reentrant). The entire
start_execution() method body now runs under the per-task lock. The second
caller blocks until the first completes, then sees the state is no longer
RESERVED and raises LifecycleError.

**Regression test:** `TestStartExecutionRace::test_two_concurrent_start_executions_only_one_dispatches`
— Two threads call start_execution for the same task. Exactly one succeeds;
the other raises LifecycleError. The adapter is invoked exactly once.

### Blocker 2: Durable execution idempotency
**Root cause:** The coordinator used in-memory state to track execution. If
the coordinator was restarted, the state was lost. A repeated request would
re-execute the already-dispatched Attempt.

**Fix:** Added a `dispatched_at` column to `quota_reservations`. Added
`claim_dispatch()` and `clear_dispatch()` methods to the Scheduler.
`start_execution()` atomically claims dispatch via `claim_dispatch()`. If
the reservation is already dispatched, it raises LifecycleError. On
pre-dispatch failure, `clear_dispatch()` clears the marker.

**Regression test:** `TestDurableExecutionIdempotency::test_repeated_request_does_not_redispatch`
— After start_execution claims dispatch, a new coordinator instance with the
same reservation must not re-dispatch. The second adapter is never invoked.

### Blocker 3: TaskResult/Acceptance/LifecycleState/Success response consistency
**Root cause:** The success response did not check `TaskResult.state == SUCCEEDED`.

**Fix:** The success response now builds a `TaskResult` with `state=SUCCEEDED`
and the acceptance evaluation. It verifies `TaskResult.state == SUCCEEDED`
before returning the success response. The `task_state` field is included in
the response.

**Regression test:** `TestTaskResultSuccessConsistency::test_success_response_requires_task_state_succeeded`
— The vertical slice success response must include `task_state: SUCCEEDED`.

### Blocker 4: UNKNOWN_OUTCOME reservations consume capacity
**Root cause:** The capacity check only counted `RESERVED` reservations, not
`UNKNOWN_OUTCOME` reservations.

**Fix:** The capacity check now includes `UNKNOWN_OUTCOME` reservations (with
no `expires_at` filter) until authoritative reconciliation. `RESERVED`
reservations still use the `expires_at` filter.

**Regression test:** `TestUnknownOutcomeCapacity::test_unknown_outcome_reservations_consume_capacity_until_reconciliation`
— An UNKNOWN_OUTCOME reservation consumes capacity until reconciled. After
reconciliation, capacity is released.

### Blocker 5: Non-destructive fixture init + migration preservation
**Root cause:** The migration rebuilt the table but did not preserve existing
idempotency keys when the column was already present.

**Fix:** The migration now preserves existing idempotency keys during table
rebuild. It also adds the `dispatched_at` column. The fixture migration
mirrors the canonical migration.

**Regression test:** `TestMigrationPreservation::test_migration_preserves_idempotency_keys_and_legacy_data`
— Migration preserves existing idempotency keys and legacy data.

## Test Evidence
- Full suite: **376 passed, 3 subtests passed** (0 failures, 0 timeouts)
- Orchestrator: 278 passed (including 5 new regression tests)
- Router: 98 passed
- Entry point smoke test: success JSON with task_state SUCCEEDED

## Authority Model Preserved
- Scheduler alone selects Routes.
- Resource Admission only admits or rejects the selected Route.
- Orchestrator owns Attempt lifecycle.
- Grant authorization enforced at the protected dispatch boundary.
- Adapter executes the exact selected Route.
- Acceptance and delivery separate from execution.
- UNKNOWN outcomes do not trigger blind retries or redispatch.

## No Unauthorized Changes
- No E:\hermes modifications.
- No Desktop configuration changes.
- No plugin changes.
- No credentials or Provider configuration changes.
- No real Provider requests or quota consumption.
- No branch or history changes (stayed on main).
- No official project status change.

## Next Recommendation
WP2-B.

STOP. WAIT FOR PROJECT OWNER REVIEW.
