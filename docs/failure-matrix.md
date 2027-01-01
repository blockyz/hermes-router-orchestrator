[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Current session Main handles simple work directly without a Worker or classifier. Complex work uses justified Tasks/stages and the shared task-qualified Scheduler across ONE_SHOT/AGENTIC/HYBRID. Main is a session assignment, not a fixed alias or execution mode. ONE_SHOT excludes an autonomous loop, not native retries or qualified fallback.

Hermes owns native retries, timeouts, backoff, lifecycle, tools and permissions. Router adds no retry engine, execution deadline, default output ceiling or iteration budget. Explicit user/native settings and real Provider/Model/protocol limits remain binding. After definitive native failure/exhaustion with safe settlement, or independently verified content rejection with safe settled effects, Scheduler may select the next qualified Route under the same Task Contract and fresh admission. Content rejection needs no transport exhaustion and excludes only the producing Route, not healthy pool siblings; preserve prior exclusions. After Specialist exhaustion evaluate the pinned session Main once, only with trusted authorization, compatibility and admission. A received final 500/503 counts as failed exposure, not independent exhaustion/settlement proof. UNKNOWN sends/effects never authorize replay; observation timeouts, native terminal status and TTL alone do not settle them.

The connected public native implementation remains a single AGENTIC Task; authoritative production settlement/exhaustion, public ONE_SHOT/HYBRID and qualified fallback are not established. Tests listed below concern historical fixture mechanisms, not those missing public guarantees. Product Complete: NO. Required acceptance is public native Windows CLI in CMD/PowerShell, not Desktop or direct Python; live qualification and activation are separate.

# Test and Failure Matrix

**Historical snapshot date:** 2026-12-24. The 22 rows and totals below preserve that report's original test-name/PASS claims, not independently refreshed current-tree results. Some references may have moved or describe older fixture paths. Do not infer native lifecycle ownership, public CLI acceptance, complete coverage or readiness from them. The unchanged original is available via `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:docs/failure-matrix.md`.

## Current required recovery checks (not a PASS list)

- Same-route retries/timeouts remain native with Router fallback disabled; definitive native exhaustion and whole-attempt settlement are separate trusted facts.
- Settled, independently verified content rejection can select another qualified Route without transport exhaustion, excluding only its producer, retaining healthy pool siblings and all earlier exclusions.
- UNVERIFIED acceptance or UNKNOWN sends/effects blocks replay, release and fallback even after native success/failure, observation timeout, cancellation or TTL.
- Scheduler preserves the Task Contract and obtains fresh admission; pinned session Main is last compatible candidate once, only with trusted authorization.
- Direct simple Main, all modes, >=5 effective-RPM AGENTIC floor, compatible low-RPM ONE_SHOT, dependencies, queue/wait, SQLite accounting and installed public CLI require separate current evidence. Hidden sends remain UNKNOWN unless verified; known hard physical-send limits need an enforcing Route path.

## Historical reported matrix

## Critical Scenarios

| # | Scenario | Test File | Test Name | Evidence Type | Status |
|---|----------|-----------|-----------|---------------|--------|
| 1 | Ineligible route never dispatched | `router/tests/test_e2e.py`, `router/tests/test_integration.py` | `TestEligibility::test_ineligible_route_not_dispatched`, `TestIntegration::test_ineligible_model_not_selected` | TEST-VERIFIED | PASS |
| 2 | Actual Hook path blocks missing/invalid Grant | `router/tests/test_hook_dispatch.py`, `router/tests/test_hook_subprocess.py` | `TestHookDispatch::test_missing_grant_blocked`, `TestHookSubprocess::test_invalid_grant_blocked` | TEST-VERIFIED | PASS |
| 3 | Invalid execution mode/task class rejected | `router/tests/test_router.py` | `TestEligibility::test_invalid_execution_mode_rejected`, `TestEligibility::test_invalid_task_class_rejected` | TEST-VERIFIED | PASS |
| 4 | Shared quota across multiple models | `router/tests/test_grant_concurrency.py` | `TestQuotaExhaustion::test_shared_quota_across_models` | TEST-VERIFIED | PASS |
| 5 | Concurrent Grant and Reservation consumption | `router/tests/test_grant_concurrency.py` | `TestGrantConcurrency::test_concurrent_consumption` | TEST-VERIFIED | PASS |
| 6 | Idempotent Reservation creation | `orchestrator/tests/test_durable_idempotency.py` | `TestIdempotency::test_idempotent_reservation_creation` | TEST-VERIFIED | PASS |
| 7 | UNKNOWN Reservation after nominal TTL | `router/tests/test_scheduler_fault_injection.py` | `TestReservationFaultInjection::test_unknown_outcome_after_ttl` | TEST-VERIFIED | PASS |
| 8 | Crash/restart around dispatch and persistence boundaries | `orchestrator/tests/test_durable_idempotency.py` | `TestCrashRecovery::test_crash_before_dispatch`, `TestCrashRecovery::test_crash_after_dispatch` | TEST-VERIFIED | PASS |
| 9 | 429/RPM/Retry-After | `orchestrator/tests/test_cliproxy_adapter.py` | `TestRateLimiting::test_429_retry_after`, `router/tests/test_scheduler.py` | TEST-VERIFIED | PASS |
| 10 | Daily/monthly quota exhaustion | `router/tests/test_grant_concurrency.py` | `TestQuotaExhaustion::test_daily_quota_exhaustion` | TEST-VERIFIED | PASS |
| 11 | Provider cooldown and quarantine | `router/tests/test_router.py` | `TestProviderState::test_cooldown_not_eligible`, `TestProviderState::test_quarantine_not_eligible` | TEST-VERIFIED | PASS |
| 12 | Network failure before possible send | `orchestrator/tests/test_cliproxy_adapter.py` | `TestNetworkFailure::test_connection_error_before_send` | TEST-VERIFIED | PASS |
| 13 | Timeout after possible send (UNKNOWN) | `orchestrator/tests/test_cliproxy_adapter.py` | `TestTimeout::test_timeout_after_send_unknown` | TEST-VERIFIED | PASS |
| 14 | Empty/interrupted stream | `orchestrator/tests/test_cliproxy_adapter.py` | `TestStreaming::test_empty_stream`, `TestStreaming::test_interrupted_stream` | TEST-VERIFIED | PASS |
| 15 | Tool failure and acceptance rejection | `orchestrator/tests/test_orchestrator.py` | `TestToolFailure::test_tool_failure_rejected` | TEST-VERIFIED | PASS |
| 16 | Context overflow | `orchestrator/tests/test_cliproxy_adapter.py` | `TestContextOverflow::test_context_length_exceeded` | TEST-VERIFIED | PASS |
| 17 | No eligible fallback | `router/tests/test_router.py` | `TestFallback::test_no_eligible_fallback` | TEST-VERIFIED | PASS |
| 18 | Contract-preserving fallback | `router/tests/test_scheduler.py`, `router/formal/contract_preserving_fallback.tla` | `TestFallback::test_contract_preserving_fallback`; TLA Model B | TEST-VERIFIED + TLA-MODEL-CHECKED | PASS |
| 19 | All routes exhausted | `router/tests/test_router.py` | `TestFallback::test_all_routes_exhausted` | TEST-VERIFIED | PASS |
| 20 | Cancellation during planning, queueing, dispatch, and agentic execution | `orchestrator/tests/test_operational_e2e.py` | `TestCancellation::test_cancellation_during_dispatch`, `TestCancellation::test_cancellation_during_execution` | TEST-VERIFIED | PASS |
| 21 | No repeated successful side effects after reporting/delivery failure | `orchestrator/tests/test_durable_idempotency.py` | `TestNoRepeat::test_no_repeated_side_effects` | TEST-VERIFIED | PASS |
| 22 | Safe parallelism and dependency/conflict handling | `router/tests/test_grant_concurrency.py` | `TestSafeParallelism::test_safe_parallel_admission` | TEST-VERIFIED | PASS |

## Historical reported coverage summary

- **Total critical scenarios:** 22
- **TEST-VERIFIED:** 22
- **TLA-MODEL-CHECKED:** 1 (scenario 18 also has formal verification)
- **NOT COVERED:** 0

## Notes

- The 2026-12-24 report claimed all 22 listed scenarios were covered by executed automated tests; this cleanup does not rerun or independently certify that claim.
- Scenario 18 (Contract-preserving fallback) is additionally verified by TLA Model B.
- All tests are deterministic and do not require live provider calls.
