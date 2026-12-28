[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Dated observations below are historical, not current route authority or acceptance.

# Fifteen-Principle Defined/Enforced/Verified Matrix

**Date:** 2026-12-25
**Bible source:** `docs/advanced-router-bible.md` (principles at lines 9–23)

Status values: **IMPLEMENTED** (enforcement code exists and is exercised by
tests), **PARTIALLY IMPLEMENTED** (enforcement exists but verification is
incomplete), **UNVERIFIED** (no executed test or formal evidence), **PENDING**
(evidence required from outside this mission's authority).

| # | Principle | Defined | Enforced (implementation) | Verified (executed evidence) | Status |
|---|-----------|---------|---------------------------|------------------------------|--------|
| 1 | **Quality First** | bible:9 | `orchestrator/acceptance.py:evaluate_acceptance()` enforces mandatory criteria; `orchestrator/operational_slice.py:_evaluate_criteria()` evaluates acceptance only against deterministic evidence (no PASS without evidence) | `orchestrator/tests/test_acceptance_adversarial.py` (66 tests: missing/empty/unknown evidence never PASS); `orchestrator/tests/test_orchestrator.py:TestAcceptanceCriteria`, `TestAcceptanceEnforcement` | IMPLEMENTED (local test-verified); live-provider quality UNVERIFIED |
| 2 | **Capability Independence** | bible:10 | `router/scheduler.py:_filter_eligible()` (disabled/retired/reserved/quarantined/policy gates); `router/registry.py` tracks `tool_calling` and `agentic` per model | TLA Model A: `SelectedModelEligible`, `NoUnauthorizedSelected`; `router/tests/test_integration.py:TestModelProviderStateEligibility` | IMPLEMENTED (formal + test-verified); capability evidence quality UNVERIFIED (no live probing) |
| 3 | **Execution Compatibility** | bible:11 | `router/scheduler.py:_filter_eligible()` (execution-mode compatibility gate); `orchestrator/integration.py:_validate_route()` validates route against the Task Contract | TLA Model B: `SelectedModelSatisfiesContract`; `router/tests/test_integration.py:TestModelProviderStateEligibility`, `TestSchedulerReservationIntegration` | IMPLEMENTED (formal + test-verified) |
| 4 | **Quota Is a Constraint** | bible:12 | `router/scheduler.py:_check_quota()` enforces internal RPM/concurrency ceilings from `router/registry.py`; `scheduler.py:create_reservation()` bounds active reservations | TLA Model C: `CapacityRespected`, `ActiveReservationBounded`; `router/tests/test_grant_concurrency.py`, `router/tests/test_scheduler.py:test_scheduler_basic` | IMPLEMENTED (internal ceilings only). **Internal ceilings are not Provider quota enforcement; real Provider quota deduction remains UNKNOWN and UNVERIFIED** |
| 5 | **Quality Before Economy** | bible:13 | `orchestrator/acceptance.py:evaluate_acceptance()` rejects mandatory-criterion failures regardless of token usage; `router/scheduler.py` contains no cost/price ranking factor (source-verified: no cost terms in `schedule()`/`_rank_by_quality()`) | `orchestrator/tests/test_acceptance_adversarial.py` (mandatory failure → FAILED); `orchestrator/tests/test_orchestrator.py:TestAcceptanceEnforcement` | IMPLEMENTED (local test-verified) |
| 6 | **Maximum Practical Performance** | bible:14 | `router/scheduler.py:schedule()` + `_rank_by_quality()` select the best eligible model (quality score, then latency, deterministic tie-break); `orchestrator/lifecycle.py` manages the attempt lifecycle | `orchestrator/tests/test_performance.py:TestPerformanceEvaluation` (4 deterministic tests); `router/tests/test_e2e.py:TestE2EMultiProviderFallback` | PARTIALLY IMPLEMENTED — deterministic simulation only; live-provider performance UNVERIFIED (requires authorization) |
| 7 | **Reserved Capacity** | bible:15 | `router/scheduler.py:create_reservation()`, `consume_reservation()`, `release_reservation()`, `mark_unknown_outcome()`; `orchestrator/integration.py:_get_or_create_reservation()` | TLA Model C: `ActiveReservationBounded`, `ValidStateTransitions`, `ActiveCountConservation`; `orchestrator/tests/test_durable_idempotency.py:TestDurableReservationIdempotency`, `TestIdempotencyConflictDetection`; `router/tests/test_scheduler_fault_injection.py:TestSchedulerReservationFaultInjection` | IMPLEMENTED (formal + test-verified). Internal reservation is not proof of Provider execution (see bible:15) |
| 8 | **Evidence-Based Routing** | bible:16 | `router/registry.py` tracks `verification_status`/evidence state; `router/scheduler.py:_filter_eligible()` rejects `evidence_state != "VERIFIED"` for production eligibility | TLA Model A: `RegistrationNotEligibility`; `router/tests/test_integration.py:TestModelProviderStateEligibility` | IMPLEMENTED (formal + test-verified); evidence for 9 of 13 active models is unverified/unknown (see `docs/provider-readiness-matrix.md`) |
| 9 | **Contract-Preserving Fallback** | bible:17 | `router/scheduler.py:schedule()` performs fallback with the same contract; `orchestrator/integration.py:_validate_route()` validates the fallback route | TLA Model B: `CapabilityImmutable`, `ModeImmutable`, `FallbackPreservesContract`, `FallbackCountBoundedByFailures`, `FallbackChangesModel`; `router/tests/test_scheduler.py:test_fallback_policy`; `router/tests/test_router.py:TestRetryFallbackCorrectness`; `router/tests/test_integration.py:TestFailureAttributionRetryFallback` | IMPLEMENTED (formal + test-verified) |
| 10 | **No Unnecessary Calls** | bible:18 | Durable dispatch idempotency (`router/scheduler.py` idempotency key; `orchestrator/lifecycle.py`); `orchestrator/operational_slice.py:_result_cache` prevents repeated Provider side effects on repeated delivery; minimal reporting in `orchestrator/reporting.py` | `orchestrator/tests/test_durable_idempotency.py`; `orchestrator/tests/test_result_integrity.py:TestRepeatedDelivery`, `TestMetadataPropagation::test_rejected_cached_delivery_same_metadata`; `orchestrator/tests/test_execution_trace.py` | IMPLEMENTED (local test-verified) |
| 11 | **Honest Accounting** | bible:19 | `orchestrator/accounting.py:TokenUsage` keeps ACTUAL/ESTIMATED/UNKNOWN distinct (UNKNOWN value must be None); `orchestrator/cliproxy_adapter.py:_extract_usage()` emits ACTUAL only for a complete provider usage block, UNKNOWN when absent/incomplete, and never estimates | `orchestrator/tests/test_aggregation.py:TestUnknownNeverBecomesZero`, `TestReservationQuantityNotActualUsage`, `TestUnknownProviderMetricsRemainUnknown`; `orchestrator/tests/test_operational_e2e.py` (ACTUAL usage from mock) | IMPLEMENTED (local test-verified); Provider-side actual consumption UNVERIFIED |
| 12 | **No Blind Retry** | bible:20 | `orchestrator/lifecycle.py:complete_execution()` requires failure classification; `orchestrator/cliproxy_adapter.py` never retries a request — 429 is classified as QUOTA with Retry-After recorded in evidence, timeout yields UNKNOWN, no transport-level backoff; fallback is bounded by recorded failures | TLA Model B: `FallbackCountBoundedByFailures`; `orchestrator/tests/test_execution_trace.py` (unknown-outcome handling, `test_unknown_execution_outcome_cleanup`); `orchestrator/tests/test_result_integrity.py:TestUnknownOutcome` (unknown outcome cached, never re-dispatched) | IMPLEMENTED (formal + test-verified) |
| 13 | **Controlled Evolution** | bible:21 | `router/registry.py` tracks verification status; phase boundaries and protected-file list in `docs/07-roadmap-status-and-authorizations.md` | DOCUMENTED only — no automated test verifies the governance process itself | PARTIALLY IMPLEMENTED — governance is documented; process compliance is UNVERIFIED / PENDING (owner review) |
| 14 | **Preserve Working State** | bible:22 | Protected production files: `router/router.py`, `router/scheduler.py`, `router/registry.py`, `router/grants.py`, `router/hooks/pre_tool_call_enforce.py`; grant enforcement at the protected dispatch boundary | `router/tests/test_hook_subprocess.py` (hook enforcement incl. expired/exhausted grant); `router/tests/test_grant_concurrency.py` | IMPLEMENTED (mechanism test-verified); protected-file compliance itself is documentation-tracked |
| 15 | **Minimum Sufficient Evidence** | bible:23 | `orchestrator/trace.py:ExecutionTraceStore` records minimal traces; `orchestrator/reporting.py` generates minimal reports; `orchestrator/accounting.py` tracks only necessary usage data | `orchestrator/tests/test_execution_trace.py`; `orchestrator/tests/test_reporting.py` | IMPLEMENTED (local test-verified) |

## Evidence Classification

- **TLA-MODEL-CHECKED:** Proven by TLC model checking (all four models PASS,
  re-executed 2026-12-25; see `router/formal/FORMAL_PROPERTY_MAPPING.md`).
- **TEST-VERIFIED:** Demonstrated by executed automated test in this repository.
- **SOURCE-VERIFIED:** Established from implementation source code and call
  sites.
- **DOCUMENTED:** Specified in a policy or roadmap document; no executed test.

## Overall Evidence Gap (PENDING)

The following evidence is required but unavailable within this mission's
authority, and the corresponding gate remains PENDING:

1. **Live Provider execution evidence** — real model calls, real quota
   deduction, real latency/quality. Requires owner authorization.
2. **Complete tool-execution capability** — no tool registry, schema source,
   dispatch, tool-result propagation, or model continuation is implemented.
   Tool calling is UNVERIFIED for every model (see
   `docs/provider-readiness-matrix.md`).
3. **Hermes Desktop host E2E** — operational slice is not launched from the
   live Hermes host in this mission.
4. **Owner acceptance** — Gate 12; outside this mission's authority.

## Notes

- Principle 1 (Quality First) is enforced by the acceptance evaluation, not
  the scheduler. The scheduler selects the best eligible model; the
  acceptance evaluation ensures the output meets quality criteria.
- Principle 6 (Maximum Practical Performance) is verified only by
  deterministic simulation; live-provider performance requires authorization.
- Principle 13 (Controlled Evolution) is governance: the enforcement is
  documentation + review process, not executable code; it cannot be marked
  fully verified without an owner review trail.
