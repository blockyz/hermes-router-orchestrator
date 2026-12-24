# Fifteen-Principle Defined/Enforced/Verified Matrix

**Date:** 2026-12-24

| # | Principle | Defined (where specified) | Enforced (where implementation enforces it) | Verified (which tests/formal properties prove it) |
|---|-----------|--------------------------|---------------------------------------------|---------------------------------------------------|
| 1 | **Quality First** | `docs/advanced-router-bible.md:10` | `scheduler.py:_filter_eligible()` filters by task categories and capability; `acceptance.py:evaluate_acceptance()` enforces mandatory criteria | `test_router.py:TestEligibility` (unit); `test_acceptance.py:TestMandatoryCriteria` (unit) |
| 2 | **Capability Independence** | `docs/advanced-router-bible.md:11` | `registry.py` tracks `tool_calling` and `agentic` per model; `scheduler.py:_filter_eligible():254–280` checks capability, not provider name | TLA Model A: `SelectedModelEligible` (formal); `test_router.py:TestCapabilityFilter` (unit) |
| 3 | **Execution Compatibility** | `docs/advanced-router-bible.md:12` | `scheduler.py:_filter_eligible()` checks `allowed_execution_adapters`, `task_class`, and `usage_mode`; `integration.py:_validate_route():299–337` validates route compatibility | TLA Model B: `SelectedModelSatisfiesContract` (formal); `test_integration.py:TestRouteValidation` (integration) |
| 4 | **Quota Is a Constraint** | `docs/advanced-router-bible.md:13` | `scheduler.py:_check_quota():312–340` enforces RPM/concurrency limits; `registry.py` tracks `rpm`, `max_concurrency`, `shared_quota_group` | TLA Model C: `CapacityRespected` (formal); `test_scheduler.py:TestQuotaCheck` (unit); `test_grant_concurrency.py:TestQuotaExhaustion` (unit) |
| 5 | **Quality Before Economy** | `docs/advanced-router-bible.md:14` | `acceptance.py:evaluate_acceptance()` rejects failures even when token usage is low; `scheduler.py` does not select cheaper models over quality | `test_acceptance.py:TestMandatoryFailure` (unit); `test_aggregation.py:TestQualityOverEconomy` (unit) |
| 6 | **Maximum Practical Performance** | `docs/advanced-router-bible.md:15` | `scheduler.py:schedule()` selects the best eligible model; `lifecycle.py` manages attempt lifecycle for fast recovery; `integration.py` coordinates reservation and dispatch | `test_performance.py` (deterministic simulation); `test_e2e.py:TestSequentialExecution` (E2E) |
| 7 | **Reserved Capacity** | `docs/advanced-router-bible.md:16` | `scheduler.py:create_reservation():342–432` creates reservations; `scheduler.py:consume_reservation()` / `release_reservation()` / `mark_unknown_outcome()` manage lifecycle; `accounting.py` tracks ACTUAL/ESTIMATED/UNKNOWN | TLA Model C: `ActiveReservationBounded`, `ActiveCountConservation` (formal); `test_scheduler.py:TestReservation` (unit); `test_scheduler_fault_injection.py:TestReservationFaultInjection` (fault-injection) |
| 8 | **Evidence-Based Routing** | `docs/advanced-router-bible.md:17` | `registry.py` tracks `verification_status` per model; `scheduler.py:_filter_eligible()` excludes unverified models when evidence is required | TLA Model A: `RegistrationNotEligibility` (formal); `test_router.py:TestEvidenceBasedRouting` (unit) |
| 9 | **Contract-Preserving Fallback** | `docs/advanced-router-bible.md:18` | `scheduler.py:schedule():159–207` performs fallback with contract preservation; `integration.py:_validate_route():299–337` validates fallback compatibility | TLA Model B: `CapabilityImmutable`, `ModeImmutable`, `FallbackPreservesContract`, `FallbackCountBoundedByFailures`, `FallbackChangesModel` (formal); `test_scheduler.py:TestFallback` (unit) |
| 10 | **No Unnecessary Calls** | `docs/advanced-router-bible.md:19` | `lifecycle.py` uses durable dispatch idempotency to prevent repeated side effects; `scheduler.py` uses bounded retry policy; `aggregation.py` minimal reporting | `test_durable_idempotency.py` (integration); `test_execution_trace.py` (unit) |
| 11 | **Honest Accounting** | `docs/advanced-router-bible.md:20` | `accounting.py:TokenUsage` tracks ACTUAL/ESTIMATED/UNKNOWN; `accounting.py:TotalUsage.add()` preserves distinctions; `scheduler.py` records `accounting_confidence` | `test_aggregation.py:TestUnknownNeverBecomesZero` (unit); TLA Model C: `ActiveCountConservation` (formal) |
| 12 | **No Blind Retry** | `docs/advanced-router-bible.md:21` | `lifecycle.py:complete_execution()` requires failure classification before retry; `scheduler.py:schedule()` uses bounded fallback; `integration.py` tracks `UNKNOWN_OUTCOME` | TLA Model B: `FallbackCountBoundedByFailures` (formal); `test_lifecycle.py:TestUnknownOutcome` (unit); `test_durable_idempotency.py:TestUnknownOutcome` (integration) |
| 13 | **Controlled Evolution** | `docs/advanced-router-bible.md:22` | `registry.py` tracks `verification_status`; `scheduler.py` uses evidence-based eligibility; `docs/07-roadmap-status-and-authorizations.md` tracks phase boundaries | `test_router.py:TestVerificationStatus` (unit); roadmap status document |
| 14 | **Preserve Working State** | `docs/advanced-router-bible.md:23` | Protected production files: `router.py`, `scheduler.py`, `registry.py`, `grants.py`, `pre_tool_call_enforce.py`; changes require justified approval; `docs/07-roadmap-status-and-authorizations.md` tracks protected files | `test_hook_subprocess.py` (integration); `test_grant_concurrency.py` (unit); roadmap status document |
| 15 | **Minimum Sufficient Evidence** | `docs/advanced-router-bible.md:24` | `trace.py:ExecutionTraceStore` records minimal traces; `reporting.py` generates minimal reports; `accounting.py` tracks only necessary usage data | `test_execution_trace.py` (unit); `test_reporting.py` (unit) |

## Evidence Classification

- **TLA-MODEL-CHECKED:** Proven by TLC model checking (all four models PASS).
- **TEST-VERIFIED:** Demonstrated by executed automated test.
- **SOURCE-VERIFIED:** Established from implementation source code and call sites.
- **DOCUMENTED:** Specified in a policy or roadmap document.

## Notes

- Principle 1 (Quality First) is enforced by the acceptance evaluation, not the scheduler. The scheduler selects the best eligible model; the acceptance evaluation ensures the output meets quality criteria.
- Principle 6 (Maximum Practical Performance) is partially verified by deterministic simulation. Live provider performance requires separate authorization.
- Principle 10 (No Unnecessary Calls) is verified by durable dispatch idempotency tests.
- Principle 14 (Preserve Working State) is verified by the protected-file list in the roadmap and the grant/hook tests.
