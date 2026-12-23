# WP2-A Closeout Report (Updated)

## Mission Outcome: COMPLETED — NOT ACCEPTED (pending project-owner review)

## Summary
WP2-A first local vertical slice and Phase 3 formal-verification evidence are
complete and pushed to `origin/main`. All identified defects have been fixed,
tested, and verified. The actual remote `main` SHA is reported in the final
response (not chased in this document).

## Files Changed (this final bounded-closure mission)
- `router/registry.py` — migration preserves `dispatched_at` during table
  rebuild (was copied as NULL); non-destructive idempotency-key preservation.
- `wp2a_fixture.py` — fixture migration mirrors the canonical fix.
- `orchestrator/tests/test_legacy_migration.py` — 5 new regression tests for
  `dispatched_at` preservation across INTEGER/TEXT PK and missing/present
  idempotency-key and dispatch-marker combinations.
- `router/formal/contract_preserving_fallback.tla` — Model B rewritten with
  a genuinely selected initial model, an incompatible candidate, a
  pending-failure guard, `prev_model` tracking, and
  `FallbackCountBoundedByFailures`.
- `router/formal/contract_preserving_fallback.cfg` — Model B config updated
  (3 models, genuine initial model, all invariants, CHECK_DEADLOCK TRUE).
- `router/formal/FORMAL_PROPERTY_MAPPING.md` — Model B property mapping
  corrected.
- `router/formal/PHASE3_FINAL_REPORT.md` — Model B description and mappings
  corrected.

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

**Fix:** The Lifecycle coordinator's authoritative `TaskResult` records the
criterion results and performs the acceptance evaluation. It transitions to
`SUCCEEDED` only when the task-matching acceptance evaluation genuinely
passes. The Entry Point builds the response from that same Lifecycle-owned
object; it does not construct a second, separate successful `TaskResult`.

**Regression test:** `TestAuthoritativeTaskResultFlow::test_success_taskresult_is_authoritative_and_succeeded`
— Verifies the Lifecycle-owned result is `SUCCEEDED`, contains the criterion
results and valid acceptance evaluation, and supplies the response task state.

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
**Root cause:** The migration rebuilt the table but copied `dispatched_at` as
NULL even when the legacy table already contained a non-NULL dispatch marker.
It also did not preserve existing idempotency keys when the column was already
present.

**Fix:** The migration now preserves existing `dispatched_at` values during
table rebuild (copying the column when it exists, else NULL). It also
preserves existing idempotency keys. The fixture migration mirrors the
canonical migration.

**Regression tests:** `TestMigrationDispatchMarkerPreservation` (5 tests):
- `test_integer_pk_with_key_and_dispatched_at`
- `test_integer_pk_without_key_but_with_dispatched_at`
- `test_text_pk_without_key_but_with_dispatched_at`
- `test_repeated_migration_preserves_dispatch_marker`
- `test_fixture_apply_migrations_preserves_dispatch_marker`

At least one regression test fails against the previous implementation and
passes after the fix.

## Test Evidence
- Full suite: **395 passed, 3 subtests passed** (0 failures, 0 timeouts)
- Migration regression tests: 13 passed (8 legacy + 5 dispatch-marker)
- All four TLA+ models: PASS with all declared invariants enabled. Deadlock
  checking is enabled for Model B; Models A, C, and D use documented
  `CHECK_DEADLOCK FALSE` terminal-state exceptions.
- Entry point smoke test: success JSON with task_state SUCCEEDED
- Type/lint: pre-existing ruff (801) and mypy (module-structure + implicit
  Optional) findings unchanged by this mission; no new findings introduced.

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
WP2-A remains pending project-owner acceptance. Do not recommend the next
phase as automatically authorized.

STOP. WAIT FOR PROJECT OWNER REVIEW.
