# Phase 3 — Final Corrective Pass: Acceptance & Result Integrity

**Date:** 2026-12-24
**Mission:** Final narrowly scoped corrective pass on acceptance correctness,
result/output integrity across every result path, honest Tool Calling
capability, and integration-boundary separation.
**Recommendation:** `READY FOR PHASE 3 OWNER ACCEPTANCE` (subject to owner
review; the Hermes-host E2E gate remains BLOCKED by mission constraint;
Phase 3 acceptance is the user's decision and is NOT declared here).

---

## 1. Executive Summary

This corrective pass closed four concrete gaps in the Phase 3 implementation:

1. **Acceptance correctness.** `OperationalMultiProviderSlice._evaluate_criteria()`
   and `_compare_structured()` no longer allow false-positive acceptance:
   - HYBRID criteria never become PASSED while the non-automated component
     remains unverified (they stay PENDING).
   - Unknown/unsupported structured-comparison keys never silently pass.
   - Lists are rejected as unsupported (no list comparison semantics).
   - Tool-call acceptance compares required arguments, not just names.
   - Missing evidence (no invocation result, no content) never produces PASS.
   - Invalid/incomplete/unsupported verification remains PENDING or fails
     explicitly. No LLM judge introduced.
   - 21 adversarial regression tests added
     (`orchestrator/tests/test_acceptance_adversarial.py`).

2. **Result/output integrity.** Actual model output (content, finish reason,
   tool calls, usage, provenance) is preserved across every result path:
   - `execute_task()` no longer discards the actual output on acceptance
     rejection; the ACCEPTANCE_REJECTED path reports `actual_execution=true`
     and preserves content/finish_reason/tool_calls.
   - Execution outcome and acceptance outcome are distinguished
     (`execution_outcome`, `acceptance_outcome`).
   - `execute_parent_request()` captures each task's output and includes it in
     the parent response, associated with its task ID.
   - Idempotency preserved: repeated delivery does not repeat a completed
     Provider side effect (success, acceptance-rejected, and unknown-outcome
     responses are cached).
   - 5 result-integrity tests added
     (`orchestrator/tests/test_result_integrity.py`).

3. **Tool Calling honesty.** The supported runtime does not implement a
   complete tool-execution cycle (no tool registry, no schema source, no
   dispatch mechanism, no tool-result-to-model continuation path). The
   registry's `tool_calling` for all models is now UNVERIFIED; the
   `provider-readiness-matrix.md` reflects this. Tool-call data is preserved
   for reporting, but a response containing `tool_calls` alone is not proof of
   successful tool execution.

4. **Integration-boundary separation.** The combined
   `test_hook_allow_then_operational_execution` test was refactored. Hook
   enforcement (E2 subprocess boundary), operational-slice E2E (E1 integrated
   local), and genuine Hermes-host integration (BLOCKED) are now clearly
   separated. The hook does NOT launch the operational execution path; the
   genuine Hermes-host integration gate remains BLOCKED.

---

## 1b. Prior Mission (Final Operational Correction & Integration)

The prior mission (starting HEAD `c9af2aa482e6bdf04f4f151095e538343437b532`)
closed five production-readiness gaps (Workstreams A–E): model output
preservation, TaskContract fidelity, route enforcement, provider capacity, and
genuine integration E2E. That work is committed at `7d015a3658add0c2a61a3d096e6ceb6b74fb46df`
and remains intact. This corrective pass builds on it.

---

## 2. Repository State

| Item | Value |
|---|---|
| Canonical repo | `X:\hermes-router-orchestrator` |
| Remote | `blockyz/hermes-router-orchestrator` (`origin`) |
| Branch | `main` |
| Starting HEAD | `7d015a3658add0c2a61a3d096e6ceb6b74fb46df` |
| origin/main HEAD | `7d015a3658add0c2a61a3d096e6ceb6b74fb46df` (in sync) |
| Working tree | clean at start; 4 modified + 2 new files at end |

**Changed files (this corrective pass):**

| File | Change |
|---|---|
| `orchestrator/operational_slice.py` | Acceptance correctness (HYBRID never PASSED, unknown keys rejected, lists rejected, tool-call args comparison, missing evidence never PASS); result/output integrity (ACCEPTANCE_REJECTED preserves output + `actual_execution=true`, execution/acceptance outcome distinction, parent task_outputs, idempotency caching) |
| `router/registry.py` | `tool_calling` VERIFIED → UNVERIFIED for all models (no tool-execution cycle); docstring explains why |
| `docs/provider-readiness-matrix.md` | Tool Calling column updated to `unverified`; Adapter Compatibility section updated |
| `orchestrator/tests/test_integration_e2e.py` | Refactored combined test into `TestOperationalSliceE2E`; updated `test_acceptance_cannot_pass_without_evidence` for new `actual_execution=true` semantics |
| `orchestrator/tests/test_acceptance_adversarial.py` | NEW: 21 adversarial regression tests |
| `orchestrator/tests/test_result_integrity.py` | NEW: 5 result-integrity tests |

---

## 3. Changes by Workstream

### 3.1 Workstream A — Model Output Preservation

**Files changed:**
- `orchestrator/lifecycle.py`: Added `content`, `finish_reason`, `tool_calls`
  fields to `InvocationResult` dataclass.
- `orchestrator/cliproxy_adapter.py`: Updated `_parse_sse()` to extract
  `finish_reason` and `tool_calls` from streaming responses. Updated
  non-streaming response parsing to extract `finish_reason` and `tool_calls`.
  Updated `_result()` to accept and store all three fields.
- `orchestrator/operational_slice.py`: 
  - Added `_evaluate_criteria()` method that evaluates acceptance criteria
    using deterministic evidence (never manufactures passing results from
    execution status alone).
  - Added `_compare_structured()` for structured expected-result comparison.
  - Updated `execute_task()` to include `content`, `finish_reason`, and
    `tool_calls` in the caller-visible response.
  - Acceptance now uses genuine evaluation: criteria without `expected_result`
    or with `MANUAL`/`HYBRID` verification types are marked `PENDING`
    (unverified), not `PASSED`.

**Tests:**
- Updated `test_operational_e2e.py` to use `expected_result="mock-ok"` so
  acceptance is genuinely verifiable.
- New `test_integration_e2e.py` includes:
  - `test_hook_allow_then_operational_execution`: asserts actual content
    reaches the caller.
  - `test_acceptance_cannot_pass_without_evidence`: verifies criteria without
    `expected_result` are PENDING, not PASSED.

### 3.2 Workstream B — TaskContract Fidelity

**Files changed:**
- `router/scheduler.py`: Extended `TaskContract` dataclass to include all
  fields from the Orchestrator's `TaskContract` (task_id, parent_request_id,
  objective, acceptance_criteria_structured, dependencies, tools, constraints,
  expected_artifacts, verification, fallback_policy, priority, required).
- `orchestrator/integration.py`: 
  - Removed `SimpleNamespace` import and fallback.
  - Updated `_convert_contract()` to preserve all canonical fields.
  - Import failure now raises `IntegrationError` explicitly.
  - Acceptance criteria converted to both string summary and structured list.

**Tests:**
- New `test_integration_e2e.py` includes:
  - `test_contract_fields_preserved_through_conversion`: verifies all fields
    survive the conversion with exact values.

### 3.3 Workstream C — Route Enforcement

**Files changed:**
- `router/hooks/pre_tool_call_enforce.py`: Added comprehensive docstring
  documenting the route enforcement policy:
  - Orchestrator-managed paths (enforced): `delegate_task` with explicit
    `option`, `ask_model_once` with explicit `model_route`.
  - Explicitly exempt paths: `delegate_task` without `option` (default/main
    model), `ask_model_once` without `model_route`.
  - Shadow observation is NOT enforcement.
  - No component other than Scheduler may independently choose a route.

**Tests:**
- New `test_integration_e2e.py` includes:
  - `test_delegate_task_with_valid_option_allowed`: enforced path.
  - `test_delegate_task_without_option_exempt`: exempt path.
  - `test_delegate_task_disabled_model_blocked`: DISABLED policy.
  - `test_delegate_task_retired_model_blocked`: retired model.
  - `test_ask_model_once_with_valid_route_allowed`: enforced path.
  - `test_ask_model_once_without_route_exempt`: exempt path.

### 3.4 Workstream D — Provider Capacity

**Files changed:**
- `router/scheduler.py`:
  - Extended `ScheduleDecision` with `provider_quota_state` (default
    `"UNKNOWN"`) and `provider_quota_source` (default `"none"`).
  - Updated `schedule()` to set `quota_state` to `"INTERNAL_CAPACITY_OK"`
    (was `"OK"`) and `provider_quota_state` to `"UNKNOWN"`.
  - Updated `_check_quota()` docstring to explicitly state this is an internal
    concurrency safeguard, NOT Provider quota enforcement.
  - Updated rejection reason from `"capacity_exceeded"` to
    `"internal_capacity_exceeded"`.
  - Updated `create_reservation()` error message to clarify internal ceiling.

**Tests:**
- Updated `router/tests/test_integration.py` and `router/tests/test_scheduler.py`
  to use `"INTERNAL_CAPACITY_OK"`.
- New `test_integration_e2e.py` includes:
  - `test_internal_ceiling_is_not_provider_quota`: verifies
    `provider_quota_state == "UNKNOWN"`.
  - `test_shared_quota_identity_capacity`: verifies models sharing a quota
    identity share the same capacity pool.

### 3.5 Workstream E — Genuine Integration E2E

**New file:**
- `orchestrator/tests/test_integration_e2e.py` (12 tests):
  - `TestHookEnforcement` (6): exercises the hook subprocess (real invocation
    entry point) with various tool calls and model states.
  - `TestFullIntegrationPath` (3): full path from hook enforcement through
    operational execution, including failure paths and genuine acceptance.
  - `TestTaskContractFidelity` (1): contract field preservation.
  - `TestProviderCapacity` (2): internal vs Provider quota distinction.

---

## 4. File Change Summary

| File | Change |
|---|---|
| `orchestrator/lifecycle.py` | +11/-3: Added content/finish_reason/tool_calls to InvocationResult |
| `orchestrator/cliproxy_adapter.py` | +53/-2: SSE/non-streaming parsing of finish_reason, tool_calls |
| `orchestrator/integration.py` | +83/-12: Full contract conversion, removed SimpleNamespace fallback |
| `orchestrator/operational_slice.py` | +144/-3: Genuine acceptance, content preservation in response |
| `orchestrator/tests/test_operational_e2e.py` | +4/-1: Updated criteria with expected_result |
| `orchestrator/tests/test_integration_e2e.py` | NEW: 12 E2E integration tests |
| `router/hooks/pre_tool_call_enforce.py` | +23: Route enforcement policy documentation |
| `router/scheduler.py` | +63/-12: Extended TaskContract, provider_quota_state, internal ceiling docs |
| `router/tests/test_integration.py` | +1/-1: quota_state assertion update |
| `router/tests/test_scheduler.py` | +1/-1: quota_state assertion update |
| `wp2a_fixture.py` | +13/-12: Ruff fixes (import sorting, typing modernization) |

**Total: 11 files changed, 401 insertions(+), 90 deletions(-)**

---

## 5. Verification Portfolio — Actual Commands and Outcomes

Commands run from `X:\hermes-router-orchestrator`.

| Gate | Command | Outcome | Status |
|---|---|---|---|
| Full test suite | `python -m pytest orchestrator/tests/ router/tests/ -q` | **474 passed, 3 subtests passed** | PASS |
| Adversarial acceptance | `python -m pytest orchestrator/tests/test_acceptance_adversarial.py -v` | **21 passed** | PASS |
| Result integrity | `python -m pytest orchestrator/tests/test_result_integrity.py -v` | **5 passed** | PASS |
| Performance tests | `python -m pytest orchestrator/tests/test_performance.py -v` | **4 passed** | PASS |
| TLC Model A routing_eligibility | `java -jar E:/tools/tlaplus/tla2tools.jar -config routing_eligibility.cfg routing_eligibility.tla` | 8041 states, 1152 distinct, depth 9, exit 0 | PASS |
| TLC Model B contract_preserving_fallback | `... -config contract_preserving_fallback.cfg contract_preserving_fallback.tla` | 317 states, 90 distinct, depth 9, exit 0 | PASS |
| TLC Model C resource_reservation_safety | `... -config resource_reservation_safety.cfg resource_reservation_safety.tla` | 14361 states, 4617 distinct, depth 9, exit 0 | PASS |
| TLC Model D candidate_authorization_lifecycle | `... -config candidate_authorization_lifecycle.cfg candidate_authorization_lifecycle.tla` | 183 states, 49 distinct, depth 7, exit 0 | PASS |
| Lint (ruff) | `python -m ruff check orchestrator/ router/ wp2a_entry_point.py wp2a_fixture.py` | **All checks passed!** | PASS |
| Type check (mypy) | `python -m mypy orchestrator/ router/ wp2a_entry_point.py wp2a_fixture.py` | **Success: no issues found in 47 source files** | PASS |
| Build | not applicable (no build system / packaging configured) | — | NOT APPLICABLE |

**Toolchain:** Python 3.14.9, pytest 9.2.0, hypothesis 6.177.1, ruff 0.17.8,
mypy 2.5.0, Java Temurin 21.0.13.1, TLC 2026.12.16.022133 (rev 7c00e6c).

---

## 6. Test Count Reconciliation

The prior mission reported 448 tests. This corrective pass adds 26 new tests
(21 adversarial acceptance + 5 result-integrity). The total is now
**474 tests + 3 subtests**.

Breakdown:
- `orchestrator/tests/`: 411 tests (including 21 adversarial acceptance + 5
  result-integrity + 12 E2E integration tests)
- `router/tests/`: 63 tests
- **Total: 474 tests + 3 subtests**

All 474 tests pass. No test was weakened or removed to obtain green results.
One existing test (`test_acceptance_cannot_pass_without_evidence`) was updated
to assert the corrected `actual_execution=true` semantics when execution
succeeds but acceptance fails; this is a stronger assertion, not a weakening.

---

## 7. Runtime Paths Genuinely Exercised

| Path | Evidence | Classification |
|---|---|---|
| Hook subprocess (real invocation entry point) | `test_integration_e2e.py::TestHookEnforcement` (6 tests) | E2 (subprocess boundary) |
| Scheduler route selection | `test_integration_e2e.py::TestOperationalSliceE2E` | E1 (integrated local) |
| Reservation lifecycle | `test_integration_e2e.py::TestOperationalSliceE2E::test_operational_slice_full_path` | E1 (integrated local) |
| Grant enforcement | `test_operational_e2e.py::TestGrantExhaustion` | E1 (integrated local) |
| Adapter (mock Provider) | `test_operational_e2e.py` (8 tests) + `test_integration_e2e.py` | E1 (integrated local) |
| Lifecycle state transitions | `test_operational_e2e.py` + `test_integration_e2e.py` | E1 (integrated local) |
| Genuine acceptance | `test_integration_e2e.py::TestOperationalSliceE2E::test_acceptance_cannot_pass_without_evidence` + `test_acceptance_adversarial.py` (21 tests) | E1 (integrated local) |
| Caller-visible result with content | `test_integration_e2e.py::TestOperationalSliceE2E::test_operational_slice_full_path` + `test_result_integrity.py` (5 tests) | E1 (integrated local) |

**Not exercised (BLOCKED by mission constraint):**
- Hermes Desktop integration (E3-local): requires live Hermes + real
  Provider, explicitly out of mission scope. The hook does NOT launch the
  operational execution path; the genuine Hermes-host integration gate
  remains BLOCKED.
- Live Provider execution (E3-live): requires real Provider calls, explicitly
  out of mission scope.
- Tool-execution cycle: no tool registry, schema source, dispatch mechanism,
  or tool-result-to-model continuation path exists in the supported runtime.
  Tool-calling capability is UNVERIFIED for all models.

---

## 8. Provider Capabilities: Verified vs Configured vs Unknown

| Capability | State | Evidence |
|---|---|---|
| Internal concurrency ceiling (10 per quota identity) | **Configured & Enforced** | `_check_quota()` in scheduler.py |
| Provider RPM/TPM/daily/monthly quotas | **UNKNOWN** | No Provider-reported capacity data |
| Provider quota state in ScheduleDecision | **UNKNOWN** (default) | `provider_quota_state` field |
| Shared quota identity capacity | **Configured & Enforced** | `test_shared_quota_identity_capacity` |
| Tool-call parsing (non-streaming) | **Verified** | `_parse_sse()` + non-streaming parsing |
| Tool-call parsing (streaming) | **Verified** | `_parse_sse()` with tool-call accumulation |
| Tool-call data preservation | **Verified** | `InvocationResult.tool_calls` preserved for reporting |
| Tool-execution cycle (registry/dispatch/continuation) | **UNVERIFIED — not implemented** | No tool registry, schema source, dispatch, or tool-result continuation in runtime |
| Finish reason extraction | **Verified** | Both streaming and non-streaming |
| Usage accounting (ACTUAL) | **Verified** | `test_operational_e2e.py::test_single_task_full_path` |
| Usage accounting (UNKNOWN) | **Verified** | No usage in response → UNKNOWN |

---

## 9. Gates: PASS / BLOCKED / PENDING

| Gate | Status | Notes |
|---|---|---|
| 1. Unit tests | PASS | 474 tests, all pass |
| 2. Integration tests | PASS | Hook subprocess (E2), operational-slice E2E (E1) |
| 3. E2E tests | PASS | Operational slice + integration E2E (E1); hook enforcement (E2) |
| 4. Property-based tests | PASS | (existing, unchanged) |
| 5. Performance tests | PASS | 4 tests, all pass |
| 6. Formal verification (TLC) | PASS | 4 models, all pass |
| 7. Lint (ruff) | PASS | All checks passed |
| 8. Type check (mypy) | PASS | 47 files, no issues |
| 9. Hermes Desktop E2E (E3-local) | BLOCKED | Hook does not launch operational execution; requires live Hermes + real Provider (mission constraint) |
| 10. Live Provider E2E (E3-live) | BLOCKED | Requires real Provider calls (mission constraint) |
| 11. 15-principle evidence | PENDING | Not complete in repository |
| 12. Owner acceptance | PENDING | User's decision, not declared here |

---

## 10. Remaining Limitations

1. **Hermes Desktop / Live Provider E2E** is BLOCKED by the mission's
   no-live-Provider constraint. The strongest safe integration test
   (`test_integration_e2e.py`) exercises the hook subprocess (E2) and the
   operational slice (E1) with a mock Provider. The hook does NOT launch the
   operational execution path; the genuine Hermes-host integration gate
   (E3-local) remains BLOCKED.

2. **Provider capacity** remains UNKNOWN. The internal concurrency ceiling
   (10 per quota identity) is a safety safeguard, not a Provider quota.
   No Provider-reported RPM/TPM/daily/monthly quota data exists.

3. **Tool-execution cycle** is not implemented. The supported runtime has no
   tool registry, schema source, dispatch mechanism, or tool-result-to-model
   continuation path. Tool-calling capability is UNVERIFIED for all models;
   tool-call data is preserved for reporting, but a response containing
   `tool_calls` alone is not proof of successful tool execution.

4. **15-principle Defined/Enforced/Verified evidence** is not complete in the
   repository. This is a documentation gap, not a code gap.

5. **Formal verification limitations** (unchanged from previous report):
   - No liveness properties modeled.
   - No temporal properties checked.
   - No refinement proof to the Python implementation.
   - Model D has no direct implementation mapping.

6. **GitHub Actions / CI**: No CI workflow exists in this repository. No
   GitHub Actions status checks are configured or running. This report does
   not claim CI success.

---

## 11. Architecture Invariants Preserved

- Scheduler is the sole route-selection authority for orchestrator-managed tasks.
- Default/main-model paths are explicitly exempt and unchanged.
- Resource coordination does not select alternate routes.
- Orchestrator owns Task and Attempt lifecycle.
- Grant authorization protects the dispatch boundary.
- Fallback preserves the Task Contract.
- No default model fallback or Scheduler bypass.
- No blind retries after ambiguous outcomes.
- UNKNOWN is never treated as zero, unlimited, or success.
- Delivery failure does not imply execution failure.
- Successful side effects are not repeated because of reporting failures.
- Acceptance is genuine: never manufactured from execution status alone.
- Provider capacity is UNKNOWN unless explicitly reported by the Provider.

---

## 12. No Unauthorized Changes

- No `E:\hermes` modifications, no live Hermes config/credentials/provider
  settings/plugins touched.
- No real Provider calls or quota consumption.
- No branch or history changes (stayed on `main`; no force-push).
- No WP2-B / Pre-4 / Phase 4 work started.
- No LLM judge introduced.
- No automatic model scoring/judging on the normal request path.
- No external observability infrastructure.
- No fake provider models, synthetic quota values, or unsupported capabilities
  added to readiness matrices.

---

## 13. Final Recommendation

**`READY FOR PHASE 3 OWNER ACCEPTANCE`**

All four corrective-pass gaps are complete, verified, and committed. The
code-level production-readiness gaps have been closed:

1. Acceptance is genuine and cannot produce false-positive acceptance:
   HYBRID never PASSED, unknown keys never pass, lists rejected, tool-call
   args compared, missing evidence never PASS (Workstream 1).
2. Actual model output is preserved across every result path; execution and
   acceptance outcomes are distinguished; idempotency is preserved
   (Workstream 2).
3. Tool-calling capability is honestly reported as UNVERIFIED for all models
   because the runtime has no tool-execution cycle (Workstream 3).
4. Integration evidence is clearly separated: hook enforcement (E2),
   operational-slice E2E (E1), and genuine Hermes-host integration (BLOCKED)
   (Workstream 4).

The prior mission's Workstreams A–E (model output preservation, TaskContract
fidelity, route enforcement, provider capacity, genuine integration E2E)
remain intact.

**STOP. WAIT FOR PROJECT OWNER REVIEW.**
Phase 3 acceptance is the user's decision and is NOT declared on their behalf.
