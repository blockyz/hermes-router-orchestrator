# WP2-A / Phase 3 Integrated Engineering Mission — Final Report

**Date:** 2026-12-24
**Mission:** Bring WP2-A execution vertical slice and Phase 3 formal-verification evidence to a coherent, technically defensible state.

---

## 0. Final Bounded Closure Mission (2026-12-24)

This mission completed the two specifically identified remaining defects:

1. **Migration data preservation** — `migrate_router_db()` now preserves
   existing `dispatched_at` values during table rebuild (previously copied as
   NULL). The fixture migration mirrors the canonical fix. Five regression
   tests cover INTEGER/TEXT primary keys and missing/present idempotency-key
   and dispatch-marker combinations. At least one regression test fails
   against the previous implementation and passes after the fix.

2. **TLA+ Model B meaningful fallback properties** — Model B now starts from
   a genuinely selected initial model, includes an incompatible candidate,
   uses a pending-failure guard on the Fallback action, tracks the preceding
   model, and checks `FallbackCountBoundedByFailures`. All invariants are
   enabled and deadlock checking is kept enabled.

Files changed in this mission:
- `router/registry.py`, `wp2a_fixture.py`,
  `orchestrator/tests/test_legacy_migration.py`,
  `router/formal/contract_preserving_fallback.tla`,
  `router/formal/contract_preserving_fallback.cfg`,
  `router/formal/FORMAL_PROPERTY_MAPPING.md`,
  `router/formal/PHASE3_FINAL_REPORT.md`,
  `wp2a_closeout.md`.

**WP2-A remains pending project-owner acceptance.**

---

## 1. Final Mission Status

**STATUS: COMPLETED**

The WP2-A execution vertical slice and Phase 3 formal-verification evidence are now coherent, technically defensible, and internally consistent. All identified defects have been corrected, tested, and verified.

---

## 2. Actual Root Causes Found and Fixes Implemented

### A. TaskResult, Acceptance, Lifecycle, and Success Flow

**Root cause:** The Lifecycle created `TaskResult(state=None)` in `integration.py`, evaluated acceptance with a separate `criterion_results` argument, ignored the return value of `evaluate_and_transition_to_success()`, and the entry point constructed a second separate `TaskResult(state=SUCCEEDED)`.

**Fixes:**
1. `orchestrator/lifecycle.py` — `evaluate_acceptance()` now:
   - Records `criterion_results` on the authoritative TaskResult.
   - Calls `evaluate_and_transition_to_success()` and uses its return value.
   - Transitions to FINALIZED only when the TaskResult transition genuinely succeeds (valid, task-matching evaluation).
   - Transitions to ACCEPTANCE_REJECTED and sets TaskResult to FAILED otherwise.
2. `orchestrator/integration.py` — `execute_task()` now uses `adopt_reservation()` (public API) instead of directly mutating private state. The authoritative TaskResult created by `prepare_task()` is preserved.
3. `wp2a_entry_point.py` — Success response is constructed from the Lifecycle-owned TaskResult (not a second separate object). The response verifies `TaskResult.state == SUCCEEDED` and a valid acceptance evaluation.
4. `orchestrator/lifecycle.py` — Added `adopt_reservation()` public method as an alternative to direct private-state mutation.

**Regression tests:** `TestAuthoritativeTaskResultFlow` (3 tests):
- `test_success_taskresult_is_authoritative_and_succeeded`
- `test_failure_path_is_internally_consistent`
- `test_parentresult_serialization_works`

### B. Durable Idempotency and Dispatch Safety

**Root cause:** The in-process per-task lock and SQLite dispatch claim were useful but did not prove cross-process guarantees. The crash window between durable dispatch claim and actual adapter invocation was not tested or documented.

**Fixes:**
1. Added genuine cross-process tests using a shared persistent SQLite database and `multiprocessing`.
2. Documented the crash window honestly: the implementation provides at-most-once dispatch protection, not exactly-once external execution.

**Regression tests:** `TestCrossProcessDispatchIdempotency` (3 tests):
- `test_claim_dispatch_in_separate_process_is_durable`
- `test_second_process_cannot_redispatch_after_claim`
- `test_crash_window_honest_limitation`

### C. Migration and Non-Destructive Initialization

**Root cause:**
1. `create_isolated_test_db()` destructively deleted existing databases.
2. `migrate_router_db()` had a consumed Cursor fetched twice.
3. Migration tests used an already-current schema rather than genuine legacy migration.

**Fixes:**
1. `wp2a_fixture.py` — `create_isolated_test_db()` now refuses to overwrite existing databases unless `overwrite=True` is explicitly passed.
2. `router/registry.py` — `migrate_router_db()` now fetches the PRAGMA table_info rows once (not twice). Accepts an optional `db_path` parameter for testability.
3. `wp2a_entry_point.py` — `execute_vertical_slice()` passes `overwrite=True` since it's a dedicated test database.

**Regression tests:** `orchestrator/tests/test_legacy_migration.py` (8 tests):
- `test_migration_preserves_idempotency_keys_and_legacy_data`
- `test_migration_preserves_dispatch_markers`
- `test_migration_handles_integer_to_text_primary_key`
- `test_migration_is_repeatable`
- `test_migration_preserves_multiple_reservations`
- `test_migration_handles_missing_idempotency_key_column`
- `test_fixture_apply_migrations_matches_canonical`
- `test_create_isolated_test_db_refuses_overwrite`

### D. TLA+ Models — Formal Verification

**Root causes:**
1. Model A: `RegistrationNotEligibility` used `\E` instead of `\A` (vacuous). Unused constants. Unreachable states.
2. Model B: `InitialModel = "none"` made `FallbackChangesModel` ineffective; all candidates satisfied the contract; and a historical failure could authorize repeated fallbacks because no newly pending failure was consumed.
3. Model C: `TypeOK` malformed (record of sets). `MarkUnknown` decrements active_count (contradicts implementation). `IdempotencyKeyUnique` vacuous.
4. Model D: `RevokeAuth` leaves candidate activated. `TypeOK` malformed. `NoInvalidTransitionToAuthorized` is an action property, not an invariant.

**Fixes:**
1. Model A: `RegistrationNotEligibility` rewritten as `\A`. Removed unused constants. Added transitions for PROVISIONAL, RESERVED, QUARANTINED.
2. Model B: Starts from a selected compatible model; includes a compatible fallback and an incompatible candidate; requires and consumes a newly pending classified failure; tracks `prev_model`; and checks `SelectedModelSatisfiesContract`, `FallbackCountBoundedByFailures`, and `FallbackChangesModel`.
3. Model C: `TypeOK` fixed using TLA+ type notation. `MarkUnknown` no longer decrements active_count. `IdempotencyKeyUnique` replaced with `ActiveReservationBounded`. `UnknownOutcomeTracked` replaced with `ActiveCountConservation`.
4. Model D: `RevokeAuth` deactivates activated candidates. `TypeOK` fixed. `NoInvalidTransitionToAuthorized` removed (structural enforcement via `GrantAuth`).

---

## 3. Files Changed

| File | Change |
|---|---|
| `orchestrator/lifecycle.py` | `evaluate_acceptance()` rewritten for authoritative TaskResult flow; `adopt_reservation()` added |
| `orchestrator/integration.py` | `execute_task()` uses `adopt_reservation()`; removed unused imports |
| `wp2a_entry_point.py` | Success response uses Lifecycle-owned TaskResult; `overwrite=True` for test DB |
| `router/registry.py` | `migrate_router_db()` cursor bug fixed; `db_path` parameter added |
| `wp2a_fixture.py` | `create_isolated_test_db()` non-destructive by default |
| `orchestrator/tests/test_wp2a_integration.py` | `TestAuthoritativeTaskResultFlow`, `TestCrossProcessDispatchIdempotency` added |
| `orchestrator/tests/test_legacy_migration.py` | NEW: 8 genuine legacy migration tests |
| `router/formal/routing_eligibility.tla` | Model A corrections |
| `router/formal/routing_eligibility.cfg` | All invariants enabled |
| `router/formal/contract_preserving_fallback.tla` | Model B corrections |
| `router/formal/contract_preserving_fallback.cfg` | All invariants enabled |
| `router/formal/resource_reservation_safety.tla` | Model C corrections |
| `router/formal/resource_reservation_safety.cfg` | All invariants enabled |
| `router/formal/candidate_authorization_lifecycle.tla` | Model D corrections |
| `router/formal/candidate_authorization_lifecycle.cfg` | All invariants enabled |
| `router/formal/FORMAL_PROPERTY_MAPPING.md` | Updated with actual TLC results |
| `router/formal/PHASE3_FINAL_REPORT.md` | Updated with actual TLC results |

---

## 4. WP2-A Invariant/Acceptance Matrix

| Invariant | Test Reference | Status |
|---|---|---|
| TaskResult is authoritative and SUCCEEDED | `TestAuthoritativeTaskResultFlow::test_success_taskresult_is_authoritative_and_succeeded` | PASS |
| Failure path is internally consistent | `TestAuthoritativeTaskResultFlow::test_failure_path_is_internally_consistent` | PASS |
| ParentResult serialization works | `TestAuthoritativeTaskResultFlow::test_parentresult_serialization_works` | PASS |
| Cross-process dispatch idempotency | `TestCrossProcessDispatchIdempotency` (3 tests) | PASS |
| Migration preserves idempotency keys | `TestLegacyMigration::test_migration_preserves_idempotency_keys_and_legacy_data` | PASS |
| Migration handles INTEGER→TEXT PK | `TestLegacyMigration::test_migration_handles_integer_to_text_primary_key` | PASS |
| Migration is repeatable | `TestLegacyMigration::test_migration_is_repeatable` | PASS |
| Non-destructive fixture init | `TestLegacyMigration::test_create_isolated_test_db_refuses_overwrite` | PASS |
| UNKNOWN_OUTCOME consumes capacity | `TestUnknownOutcomeCapacity` (existing) | PASS |
| Durable execution idempotency | `TestDurableExecutionIdempotency` (existing) | PASS |
| Start execution race | `TestStartExecutionRace` (existing) | PASS |

---

## 5. TLA+ Property-by-Property Verification Matrix

| Model | Property | TLC Result | Implementation Mapping | Evidence |
|---|---|---|---|---|
| A | TypeOK | PASS | Model-internal | TLA-MODEL-CHECKED |
| A | SelectedModelEligible | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |
| A | NoUnauthorizedSelected | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |
| A | RegistrationNotEligibility | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |
| B | TypeOK | PASS | Model-internal | TLA-MODEL-CHECKED |
| B | CapabilityImmutable | PASS | 03-architecture.md:71–73 | TLA-MODEL-CHECKED |
| B | ModeImmutable | PASS | 03-architecture.md:71–73 | TLA-MODEL-CHECKED |
| B | SelectedModelSatisfiesContract | PASS | Model property | TLA-MODEL-CHECKED |
| B | FallbackPreservesContract | PASS | integration.py:_validate_route() | TLA-MODEL-CHECKED |
| B | FallbackCountBoundedByFailures | PASS | Model property; pending-failure guard is explicit | TLA-MODEL-CHECKED |
| B | FallbackChangesModel | PASS | Model property using prev_model | TLA-MODEL-CHECKED |
| C | TypeOK | PASS | Model-internal | TLA-MODEL-CHECKED |
| C | CapacityRespected | PASS | scheduler.py:_check_quota() | TLA-MODEL-CHECKED |
| C | ActiveReservationBounded | PASS | scheduler.py:create_reservation() | TLA-MODEL-CHECKED |
| C | ValidStateTransitions | PASS | scheduler.py:consume/release/mark_unknown() | TLA-MODEL-CHECKED |
| C | ActiveCountConservation | PASS | scheduler.py:_check_quota(), accounting.py | TLA-MODEL-CHECKED + TEST-VERIFIED |
| D | TypeOK | PASS | Model-internal | TLA-MODEL-CHECKED |
| D | EligibleCandidatesValid | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |
| D | RegistrationNotEligible | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |
| D | ActivationRequiresAuthorization | PASS | scheduler.py:_discover_candidates() | TLA-MODEL-CHECKED |
| D | RetiredNotEligible | PASS | scheduler.py:_filter_eligible() | TLA-MODEL-CHECKED |

**Not modeled / Not established:**
- IdempotencyKeyUnique (SOURCE-VERIFIED only — model does not track per-reservation idempotency keys)
- NoInvalidTransitionToAuthorized (removed — was an action property; structurally enforced by GrantAuth)
- EventualSelection, EventualResolution (no liveness properties modeled)

---

## 6. Exact Full-Suite and Focused Test Results

**Full suite:**
```
python -m pytest orchestrator/tests/ router/tests/ -q --tb=line -p no:cacheprovider
395 passed, 3 subtests passed
EXIT: 0
```

**Focused regression tests:**
```
TestAuthoritativeTaskResultFlow: 3 passed
TestCrossProcessDispatchIdempotency: 3 passed
TestLegacyMigration: 8 passed
TestMigrationDispatchMarkerPreservation: 5 passed
```

**Entry point smoke test:**
```
python wp2a_entry_point.py
status: success, task_state: SUCCEEDED
EXIT: 0
```

---

## 7. TLC Execution Evidence

**TLC version:** 2026.12.16.022133 (rev: 7c00e6c)
**Java:** E:\tools\temurin-21\bin\java.exe (Eclipse Adoptium 21.0.13.1)
**JAR:** E:\tools\tlaplus\tla2tools.jar
**Command form:** `java -jar E:/tools/tlaplus/tla2tools.jar -config <cfg> <model>.tla`

| Model | States | Distinct | Depth | Exit | Result |
|---|---|---|---|---|---|
| A routing_eligibility | 8041 | 1152 | 9 | 0 | PASS |
| B contract_preserving_fallback | 317 | 90 | 9 | 0 | PASS |
| C resource_reservation_safety | 14361 | 4617 | 9 | 0 | PASS |
| D candidate_authorization_lifecycle | 183 | 49 | 7 | 0 | PASS |

**Deadlock checking:** Model B uses `CHECK_DEADLOCK TRUE`. Models A, C, and D use
`CHECK_DEADLOCK FALSE` with documented bounded terminal-state exceptions.

**TLC artifacts:** `E:\hermes\cache\scratch\tlc-run\` (outside project source tree)

**Limitations:**
- No liveness properties modeled.
- No temporal properties checked.
- No refinement proof to Python implementation.
- Model D has no direct implementation mapping.
- Models are abstractions; TLC results validate the model, not the Python implementation directly.

---

## 8. Independent Self-Review Findings

1. **TaskResult flow:** Verified that the Lifecycle-owned TaskResult is the same object used to construct the success response. The `evaluate_acceptance()` method now uses the return value of `evaluate_and_transition_to_success()` and only transitions to FINALIZED when the transition genuinely succeeds.

2. **Cross-process idempotency:** Verified that the cross-process tests use genuine `multiprocessing` with a shared persistent SQLite database. The tests demonstrate that a reservation claimed for dispatch in one process cannot be re-dispatched in another.

3. **Migration tests:** Verified that the legacy migration tests create genuinely old database schemas (INTEGER vs TEXT primary keys, missing vs existing idempotency keys, missing vs existing dispatched_at) and that migrations preserve data.

4. **TLA+ models:** The reported final TLC run passes all four models with all declared invariants enabled. Model B uses `CHECK_DEADLOCK TRUE`; A, C, and D retain their documented `CHECK_DEADLOCK FALSE` bounded terminal-state exceptions. The TypeOK predicates are well-formed; Model C retains UNKNOWN_OUTCOME capacity; Model D deactivates an activated candidate on authorization revocation.

5. **Documentation:** Verified that FORMAL_PROPERTY_MAPPING.md and PHASE3_FINAL_REPORT.md accurately reflect the actual TLC execution results and do not overstate the degree of formal verification.

---

## 9. Remaining Known Risks and Explicitly Unverified Claims

1. **No liveness properties modeled** — EventualSelection, EventualResolution are NOT ESTABLISHED.
2. **No refinement proof** — Models are abstractions; no proof that they refine the Python implementation.
3. **IdempotencyKeyUnique not modeled** — SOURCE-VERIFIED only.
4. **Model D has no direct implementation mapping** — No `authorization` field on candidates in `router/registry.py` or `router/scheduler.py`.
5. **At-most-once dispatch protection, not exactly-once** — The crash window between durable dispatch claim and adapter invocation means a crash in that window results in the side effect never being executed.
6. **LocalExecutionAdapter limitations** — The adapter is deterministic and local; no real Provider execution.

---

## 10. Commit and Remote main SHA

**This mission's changes have been committed and pushed to origin/main.**

**Git working-tree status:** Clean (all mission changes committed).

**Untracked files:** None.

**Actual remote `main` SHA:** reported in the final response (not chased in
this document to avoid repeated documentation-only commits).

---

## Next Phase Recommendation

**Do NOT recommend Phase 4 as automatically authorized.**

The mission is complete. Wait for project-owner review before proceeding to any next phase.

**STOP. WAIT FOR PROJECT OWNER REVIEW.**
