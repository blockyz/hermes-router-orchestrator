[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Received final HTTP 500/503 is a failed, counted invocation. Preserve evidence and Task Contract, exclude route/pool and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted sealion coding as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

# Test and Failure Matrix

**Date:** 2026-12-24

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

## Coverage Summary

- **Total critical scenarios:** 22
- **TEST-VERIFIED:** 22
- **TLA-MODEL-CHECKED:** 1 (scenario 18 also has formal verification)
- **NOT COVERED:** 0

## Notes

- All 22 critical scenarios are covered by executed automated tests.
- Scenario 18 (Contract-preserving fallback) is additionally verified by TLA Model B.
- All tests are deterministic and do not require live provider calls.
