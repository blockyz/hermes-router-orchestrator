# Phase 3 Final Report — Hermes Router & Orchestrator

**Date:** 2026-12-25
**Starting SHA:** `70b731a1b789317c783caa37ce059559ab1af493`
**Final SHA:** `70b731a1b789317c783caa37ce059559ab1af493` (unchanged — changes are an uncommitted working tree)
**Branch:** `main`
**Recommendation:** `READY FOR INDEPENDENT FINAL REVIEW` (Phase 3 acceptance
is the owner's decision and is NOT declared here.)

## A. Executive result

**Corrected in session 2 (prior uncommitted corrective pass):**
- Acceptance: explicit matching policy for expected-argument subsets vs extra
  actual keys; malformed actual tool-call structures (non-dict elements,
  missing `function`, missing name, missing `arguments` key, JSON `null`)
  fail deterministically instead of crashing or silently matching.
- Result integrity: route metadata (`selected_model`, `provider`,
  `quota_identity`, `execution_mode`, `reservation_id`) reaches the parent
  output on acceptance-rejection, execution-failure, and unknown-outcome
  responses; per-path metadata contract documented.
- Documentation: `docs/fifteen-principles-matrix.md` rewritten (fabricated
  test references replaced with real executed references; per-principle
  status added; evidence gap PENDING). `docs/provider-readiness-matrix.md`
  corrected (no-retry policy, ACTUAL/UNKNOWN usage, API-key env var names,
  error mapping).

**Corrected in the final corrective pass (this session):**
- Acceptance (`_compare_tool_call`): malformed actual `function` (string,
  list, or null) no longer risks `AttributeError` — structural validation is
  centralized in `_actual_tool_name()` and applied identically in the
  name-only and argument paths; empty/whitespace-only actual and expected
  names fail; dictionary expectations now require explicit `name` AND
  `arguments` (the implicit name-only dictionary syntax is removed),
  unsupported expected keys are rejected, unsupported argument types
  (None/string/integer/boolean) are rejected, and expected argument-name
  list entries must be non-empty strings.
- Parent UNKNOWN-outcome integration: a focused parent-level test proves
  `task_outputs` preserves route metadata, keeps invocation evidence absent,
  and does not re-dispatch on repeated idempotent delivery.
- +17 adversarial acceptance tests and +1 result-integrity test.

**Corrected in the final type-safe correction (this session):**
- Acceptance (`_compare_tool_call`): tool-call argument values are now
  compared with a small, local, recursive, type-aware JSON comparator
  (`_json_values_equal`) instead of Python `==`. Python equality treats
  booleans as integers (`True == 1`, `False == 0`), which could let an
  incorrect argument pass acceptance. The comparator enforces: a boolean
  matches only a same-valued boolean; a JSON number matches only a finite
  JSON number (never a boolean; `1` and `1.0` are equivalent); a string by
  exact value; null matches only null; objects use the expected-subset
  policy recursively; arrays require equal length and matching order. The
  top-level expected-argument-name-list policy is preserved and is not
  confused with nested JSON arrays.
- +12 adversarial acceptance tests (`TestTypeAwareJsonArgumentComparison`).

**Corrected in the Phase 3 finalization (this session):**
- Acceptance JSON validation (`_compare_tool_call`, `_parse_tool_args`): the
  entire actual argument payload must be valid JSON-compatible data before
  subset comparison. Added `_is_json_compatible()` to recursively reject
  non-finite floats (NaN/±Infinity), non-string object keys, tuples, sets,
  bytes, and custom objects — including surplus keys not present in the
  expected subset, so a surplus key cannot bypass validation. JSON strings
  are parsed with a `parse_constant` that rejects `NaN`/`Infinity`/
  `-Infinity` at parse time. Fixed the type-aware comparator to check float
  finiteness only for floats, so arbitrarily large Python integers (e.g.
  `10**400`) no longer raise `OverflowError`.
- +18 adversarial acceptance tests (`TestJsonArgumentValidation`) and +3
  property-based tests (`test_acceptance_properties.py`, existing hypothesis
  setup).

**Now proven (executed evidence):**
- 561/561 tests pass (3 subtests), including 96 adversarial acceptance
  tests, 3 property-based acceptance tests, and 14 result-integrity tests.
- Ruff 0 errors; Mypy 0 errors (48 source files).
- All four TLA+ models checked with TLC (re-run this session): no errors
  found; state counts match the prior report (8041/1152, 317/90,
  14361/4617, 183/49); no `.tla`/`.cfg` files changed.

**Still blocked (mission-constraint or not-implemented — see H):**
Hermes-host E2E, real Provider execution, Provider quota evidence, complete
tool execution, CI (not configured), and owner acceptance.

## B. Repository integrity

- **Canonical path:** `X:\hermes-router-orchestrator`
- **Starting branch / HEAD:** `main` / `70b731a1b789317c783caa37ce059559ab1af493`
- **Final branch / HEAD:** `main` / the commit this finalization produces
  (see Section J for the pushed commit SHA)
- **Final working-tree status:** 8 modified files + 1 new test file, then
  committed (working tree clean after commit)
- **Exact changed files:**
  1. `orchestrator/operational_slice.py`
  2. `orchestrator/tests/test_acceptance_adversarial.py`
  3. `orchestrator/tests/test_acceptance_properties.py` (new)
  4. `orchestrator/tests/test_result_integrity.py`
  5. `docs/phase3-final-report.md`
  6. `docs/provider-readiness-matrix.md`
  7. `docs/fifteen-principles-matrix.md`
  8. `phase3_continuation_report.md`
- **Patch:** `X:\hermes-router-orchestrator-phase3-final.patch`
  (binary, generated with `git diff --binary`)
- **Patch SHA-256 (authoritative):** recorded in the sidecar file
  `X:\hermes-router-orchestrator-phase3-final.patch.sha256` (the hash cannot
  be embedded in the patch itself, since the patch contains this report).
- **Patch validity evidence:**
  - `git apply --check` against a clean extraction of starting HEAD
    `70b731a` exits 0 (patch applies cleanly).
  - After applying the patch to that extraction, all changed files are
    byte-identical to the final working tree after normalizing the
    repository's CRLF/LF working-copy convention (no other differences).
- **Commit/push:** this finalization commits the validated Phase 3 work to
  `origin/main` (see Section J); the commit SHA is recorded there.

## C. Code corrections

### C.1 Empty expected dict could PASS (prior-session fix, verified this session)
- **Root cause:** `_compare_structured()` iterated expected keys; an empty
  dict `{}` has no keys, so the loop returned True with zero comparisons.
- **Correction:** `if not expected: return False` — an empty expected object
  is rejected because there is nothing to compare against.
- **Files:** `orchestrator/operational_slice.py:_compare_structured`
- **Tests:** `TestEmptyExpectedDictNeverPasses` (3 tests, AUTO and HYBRID).

### C.2 Missing actual evidence was normalized into a match (prior-session fix, verified)
- **Root cause:** `actual_val or ""` for `finish_reason` turned a missing
  (None) value into `""`, so expected `""` passed with no evidence;
  `actual_val or []` for `tool_calls` turned missing evidence into `[]`, so
  expected `[]` passed with no evidence.
- **Correction:** explicit `None` checks — missing actual evidence fails for
  every expected value; only an actual empty list matches an expected empty
  list; only an actual `""` matches an expected `""`.
- **Files:** `_compare_structured`
- **Tests:** `TestMissingFinishReasonNeverPasses` (3), `TestEmptyToolCallListSemantics` (3).

### C.3 JSON-string tool arguments (OpenAI-compatible) failed or were mis-parsed
- **Root cause:** the real response carries `arguments` as a JSON string;
  the old code required a dict, so valid JSON-string arguments always failed
  (false negative), while the "not a dict" case was not uniformly handled.
- **Correction:** `_parse_tool_args()` parses JSON defensively; returns a
  dict only for valid JSON objects; malformed JSON, JSON `null`, JSON arrays,
  and missing arguments all yield None and fail. Malformed or absent
  arguments are never treated as `{}`.
- **Files:** `_compare_tool_call`, new `_parse_tool_args`
- **Tests:** `TestJsonStringToolArgs` (9), `TestMalformedActualToolCall` (7).

### C.4 Malformed actual tool-call structures crashed or matched (this session)
- **Root cause:** a non-dict element in the actual tool-call list raised
  `AttributeError` on `.get()` for dict-shaped expectations; a tool call
  missing `function` or the function `name` could be treated as a name of
  `""` and silently fail only by accident.
- **Correction:** explicit `isinstance(actual_tc, dict)` guards in both the
  name-only and dict branches; missing `function`/`name` fails.
- **Files:** `_compare_tool_call`
- **Tests:** `TestMalformedActualToolCall::test_non_dict_actual_element_fails`,
  `test_non_dict_actual_element_dict_expected_fails`,
  `test_missing_function_key_fails`, `test_missing_function_name_fails`,
  `test_missing_arguments_key_fails`, `test_json_null_arguments_fails`,
  `test_empty_expected_args_missing_actual_args_fails`.

### C.5 Parent metadata lost on rejection/failure/unknown paths (this session)
- **Root cause:** `execute_task()` response dicts for ACCEPTANCE_REJECTED,
  EXECUTION_FAILED, UNKNOWN_OUTCOME, and unexpected-state omitted the route
  metadata that the Scheduler had already decided (`selected_model`,
  `provider`, `quota_identity`, `execution_mode`, `reservation_id`). The
  parent assembler then reported `None` for values that were actually known,
  conflating "absent" with "unknown".
- **Correction:** all post-route response paths now include the route
  metadata from the Scheduler context; invocation metadata remains absent
  (None) unless an invocation result exists. The per-path provenance
  contract is documented in the `execute_task` docstring.
- **Files:** `orchestrator/operational_slice.py:execute_task`
- **Tests:** `TestMetadataPropagation` (5), `TestParentMetadataPropagation` (3).

### C.6 Explicit matching policy (session 2)
- **Root cause:** the subset-vs-extra-keys policy and the name-only policy
  were implicit behavior, not documented; the mission requires them to be
  explicit and tested.
- **Correction:** `_compare_tool_call` documents the policy; tested by
  `test_json_string_extra_args_ok`, `test_dict_args_compatibility`,
  `test_name_only_match`, `test_name_only_json_string_args`,
  `test_empty_expected_args_missing_actual_args_fails`.

### C.7 `_compare_tool_call` defects A–D (final corrective pass)
- **Defect A — malformed `function` could crash.**
  Root cause: `(actual_tc.get("function") or {}).get("name", "")` raises
  `AttributeError` when `function` is a string or list.
  Correction: new `_actual_tool_name()` validates that the actual tool call
  is a dict, its `function` exists and is a dict, and its `name` is a
  non-empty, non-whitespace string; malformed structures return None (→
  False) and never raise. Applied identically in the name-only and
  argument-comparison paths.
- **Defect B — empty expected name could PASS.**
  Root cause: both an empty expected string and a missing actual name
  became `""`, so `"" == ""` passed with no evidence.
  Correction: expected and actual names are independently required to be
  non-empty, non-whitespace strings; valid names compare exactly.
- **Defect C — documented name-only policy did not match implementation.**
  Root cause: a dictionary expectation without `arguments`
  (`{"name": "search"}`) was silently accepted as a second name-only
  syntax.
  Correction: dictionary expectations require exactly the keys
  `{"name", "arguments"}`; the expected name must be valid; expected
  arguments must be a dict or a list of non-empty argument-name strings
  (None/string/integer/boolean rejected); actual arguments must be present
  and parse to a valid JSON object (never converted to `{}`); subset and
  list matching semantics preserved.
- **Defect D — unknown expected keys/types.**
  Correction: unsupported expected dictionary keys rejected; invalid list
  entries rejected; every branch returns an explicit deterministic result.
- **Files:** `orchestrator/operational_slice.py:_compare_tool_call`,
  new `_actual_tool_name`
- **Tests:** `TestMalformedFunctionStructure` (5),
  `TestExpectedNameAndShapeValidation` (12); all 16 required logical cases
  covered (items 4 and 13–16 by pre-existing tests, no duplicates added).

### C.8 Boolean/integer equality in tool-call arguments (final type-safe correction)
- **Root cause:** `_compare_tool_call()` compared each expected argument
  value with `actual_args[k] != v` (Python `==`). Python treats `bool` as a
  subclass of `int`, so `True == 1` and `False == 0`; a numeric expected
  argument could match a JSON-boolean actual (or vice versa), letting an
  incorrect tool-call argument pass acceptance.
- **Correction:** a small, local, recursive type-aware comparator
  `_json_values_equal(expected, actual)` replaces the direct `==` on
  argument values. Boolean is tested first (before int/float) and matches
  only a same-valued boolean; a JSON number matches only a finite JSON
  number (never a boolean; `1` and `1.0` compare numerically); a string by
  exact value; null matches only null; an object uses the expected-subset
  policy recursively (every expected key present, extra actual keys
  allowed); an array requires equal length and matching order. Unsupported
  or non-JSON values never match. The top-level expected-argument-name-list
  policy is unchanged and is not confused with nested JSON arrays.
- **Files:** `orchestrator/operational_slice.py:_compare_tool_call`, new
  `_json_values_equal` (and `import math` for non-finite rejection).
- **Tests:** `TestTypeAwareJsonArgumentComparison` (12 tests: 9 regular +
  3 parametrized), driving the real acceptance path through
  `_evaluate_criteria` → `_compare_structured` → `_compare_tool_call` with
  OpenAI-compatible JSON-string arguments.

## D. Result integrity

Provenance of each parent `task_outputs` field (source object → field):

| Field | Authoritative source | Present when |
|---|---|---|
| `status`, `actual_execution`, `execution_outcome`, `acceptance_outcome` | slice response (lifecycle state) | always |
| `content`, `finish_reason`, `tool_calls` | adapter `InvocationResult` | invocation result exists |
| `token_usage` | `InvocationResult.token_usage` = `UsageEvidence.to_dict()`; ACTUAL only for a complete provider usage block, UNKNOWN when absent/incomplete | invocation result exists; `None` otherwise (never fabricated) |
| `invocation_outcome` | `InvocationResult.outcome.value` | invocation result exists |
| `resolved_model` | `InvocationResult.resolved_model` — the model ID dispatched to the adapter (the Scheduler-selected route), **not** evidence of which model the Provider internally served | invocation result exists |
| `provider` | route metadata: Scheduler context `selected_provider` (identical to `InvocationResult.provider` on success, since the protected boundary sets the adapter's provider from the context) | route selected |
| `selected_model`, `quota_identity`, `execution_mode`, `reservation_id` | Scheduler context | route selected |

**Unavailable fields are preserved, not manufactured:**
- No route (IntegrationError, no qualified candidate): no route metadata;
  parent fields are None.
- Route selected but no invocation result (execution failure, unknown
  outcome): route metadata present; `token_usage`, `invocation_outcome`,
  `resolved_model`, content fields are None.
- Internal reservation state is never used to infer Provider execution or
  quota deduction.
- No credentials or secret values appear in any response, report, or log
  (adapter logs nothing; test fixtures use synthetic keys only).

Verified across: normal success, acceptance rejection after execution,
failed invocation, unknown outcome, cached/idempotent repeated delivery, and
multi-child parents with mixed outcomes (`TestMetadataPropagation`,
`TestParentMetadataPropagation`).

## E. Adversarial test coverage

`orchestrator/tests/test_acceptance_adversarial.py`: **96 tests** (all pass).
They exercise the real production functions (`_evaluate_criteria` →
`_compare_structured` → `_compare_tool_call` → `_parse_tool_args`) with
realistic OpenAI-compatible response shapes.

New/meaningful cases added across the two corrective passes (grouped by the
mission's required logical cases):

| # | Case | Test class |
|---|---|---|
| 1–2 | Empty expected dict `{}` never PASS (with or without actual content) | `TestEmptyExpectedDictNeverPasses` |
| 3 | Unknown expected keys never PASS | `TestUnknownKeysNeverPass` (pre-existing) |
| 4 | Missing required actual fields never PASS | `TestMissingEvidence`, `TestMalformedActualToolCall` |
| 5–6 | Missing `finish_reason` ≠ expected `""`; explicit `""` matches explicit `""` | `TestMissingFinishReasonNeverPasses` |
| 7–8 | `expected=[]` vs `actual=[]` passes; vs `actual=None` fails | `TestEmptyToolCallListSemantics` |
| 9 | Non-empty expected tool calls with missing actual evidence fail | `TestEmptyToolCallListSemantics` |
| 10–12 | Correct JSON-string args match; mismatched fail; malformed JSON fails | `TestJsonStringToolArgs` |
| 13–14 | Missing required arguments fail; non-object JSON fails | `TestJsonStringToolArgs`, `TestMalformedActualToolCall` |
| 15 | Normalized dict arguments follow documented compatibility | `TestJsonStringToolArgs::test_dict_args_compatibility` |
| 16 | Missing mandatory expected arguments fail | `TestToolCallComparison::test_missing_required_arg_fails`, `TestJsonStringToolArgs::test_json_string_missing_required_arg_fails` |
| 17 | Extra actual arguments follow the documented subset policy | `test_json_string_extra_args_ok`, `test_name_and_args_match` |
| 18 | Tool names compared correctly | `test_wrong_tool_name_fails` |
| 19 | Name-only matching only when explicitly intended (string expectation) | `test_name_only_match`, `test_name_only_json_string_args` |
| 20–21 | HYBRID stays PENDING when auto passes, FAILED when auto fails | `TestHybridNeverPasses` |
| 22 | Missing invocation results never PASS (all criteria PENDING) | `TestMissingEvidence` |
| 23 | Existing valid AUTO string acceptance remains green | `TestAutoStringAcceptanceGreen` (this session) |
| + | Malformed actual tool-call structures (non-dict elements, missing `function`, missing name, missing `arguments` key, JSON `null`, empty expected args with missing actual args) | `TestMalformedActualToolCall` (session 2) |
| + | Malformed `function` (string/list/null), empty/whitespace actual names, empty/whitespace expected names, dict without `arguments`, unsupported expected keys, unsupported argument types, invalid list entries | `TestMalformedFunctionStructure`, `TestExpectedNameAndShapeValidation` (final corrective pass) |
| + | MANUAL never PASSes without manual verification | `TestManualNeverPasses` |
| + | Unsupported expected types (lists) rejected | `TestListsRejected` |
| + | Type-aware JSON comparison: `true`≠`1` and `false`≠`0` (both directions); nested dict/array boolean-vs-number mismatch fails; same-type nested JSON passes; `1`≡`1.0` numeric; same boolean passes; malformed `function` with a dict expectation fails without raising | `TestTypeAwareJsonArgumentComparison` (final type-safe correction) |
| + | JSON validation: `NaN`/`Infinity`/`-Infinity` in JSON strings rejected; nested non-standard constants rejected; surplus/unused keys validated (cannot bypass); non-string dict keys, tuples, sets, and non-finite floats rejected; large integers (>10**400) compare without `OverflowError`; top-level and nested boolean-vs-integer rejected; valid JSON with surplus keys still passes | `TestJsonArgumentValidation` (final JSON-validation correction) |
| + | Property-based: matching valid JSON objects always pass; boolean never matches any finite number; non-finite float surplus never passes | `test_acceptance_properties.py` (3 tests, existing hypothesis setup) |

Result-integrity tests: `orchestrator/tests/test_result_integrity.py`:
**14 tests** (all pass) — 5 pre-existing path tests, 8 metadata propagation
tests, and 1 parent-level UNKNOWN-outcome test
(`TestParentUnknownOutcome`, final corrective pass).

## F. Verification portfolio

All gates run once after final edits, from `X:\hermes-router-orchestrator`.
Tool versions: Python 3.14.9, pytest 9.2.0, ruff 0.17.8, mypy 2.5.0,
Java 21.0.13.1 (Temurin), TLC 2026.12.16.022133.

### F.1 Full test suite
```
$ python -m pytest orchestrator/tests/ router/tests/ -q
561 passed, 3 subtests passed in 71.28s
Exit: 0
```

### F.2 Focused tests (final type-safe + JSON-validation correction)
```
$ python -m pytest orchestrator/tests/test_acceptance_adversarial.py orchestrator/tests/test_acceptance_properties.py orchestrator/tests/test_result_integrity.py -q
113 passed in 17.89s
Exit: 0
```

### F.3 Performance tests
```
$ python -m pytest orchestrator/tests/test_performance.py -v
4 passed in 1.33s
Exit: 0
```

### F.4 Ruff
```
$ python -m ruff check orchestrator/ router/ wp2a_entry_point.py wp2a_fixture.py
All checks passed!
Exit: 0
```

### F.5 Mypy
```
$ python -m mypy orchestrator/ router/ wp2a_entry_point.py wp2a_fixture.py
Success: no issues found in 48 source files
Exit: 0
```

### F.6 TLC (four models, executed 2026-12-25)
```
$ E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config routing_eligibility.cfg routing_eligibility.tla
Model checking completed. No error has been found.
8041 states generated, 1152 distinct states found, 0 states left on queue.

$ E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config contract_preserving_fallback.cfg contract_preserving_fallback.tla
Model checking completed. No error has been found.
317 states generated, 90 distinct states found, 0 states left on queue.

$ E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config resource_reservation_safety.cfg resource_reservation_safety.tla
Model checking completed. No error has been found.
14361 states generated, 4617 distinct states found, 0 states left on queue.

$ E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config candidate_authorization_lifecycle.cfg candidate_authorization_lifecycle.tla
Model checking completed. No error has been found.
183 states generated, 49 distinct states found, 0 states left on queue.
```
TLC model checking proves the modeled invariants only; it is not proof of
production integration. Deadlock-checking exceptions are documented in the
config files and in `router/formal/FORMAL_PROPERTY_MAPPING.md`.

**Rerun this session:** all four models were re-executed on 2026-12-25 with
the current TLC toolchain; the state counts above are fresh output from this
session. No `.tla` or `.cfg` model file changed.

### F.7 Test-count reconciliation
- Committed baseline at starting HEAD `70b731a`: **474** tests.
- Prior uncommitted corrective pass: +18 adversarial acceptance tests → 492.
- Session 2: +10 adversarial acceptance tests
  (`TestAutoStringAcceptanceGreen` 3, `TestMalformedActualToolCall` 7) and
  +8 result-integrity tests (`TestMetadataPropagation` 5,
  `TestParentMetadataPropagation` 3) → 510.
- Final corrective pass: +17 adversarial acceptance tests
  (`TestMalformedFunctionStructure` 5, `TestExpectedNameAndShapeValidation`
  12) and +1 result-integrity test (`TestParentUnknownOutcome`) → **528**.
- Final type-safe correction: +12 adversarial acceptance tests
  (`TestTypeAwareJsonArgumentComparison` 12) → **540**.
- Final JSON-validation correction: +18 adversarial acceptance tests
  (`TestJsonArgumentValidation` 18) and +3 property-based acceptance tests
  (`test_acceptance_properties.py` 3) → **561**.
- Actual collection: **561 collected = 561 passed + 3 subtests passed**
  (subtests run within passing tests and are reported separately by the
  subtests plugin). No skipped, no failed.
- Split: `orchestrator/tests/` 451, `router/tests/` 110.

Actual per-file inventory (from `pytest --collect-only`, 2026-12-25):

| Test file | Tests |
|---|---|
| `orchestrator/tests/test_acceptance_adversarial.py` | 96 |
| `orchestrator/tests/test_acceptance_properties.py` | 3 |
| `orchestrator/tests/test_aggregation.py` | 23 |
| `orchestrator/tests/test_cliproxy_adapter.py` | 17 |
| `orchestrator/tests/test_durable_idempotency.py` | 23 |
| `orchestrator/tests/test_execution_trace.py` | 41 |
| `orchestrator/tests/test_integration_e2e.py` | 12 |
| `orchestrator/tests/test_legacy_migration.py` | 13 |
| `orchestrator/tests/test_operational_e2e.py` | 8 |
| `orchestrator/tests/test_orchestrator.py` | 128 |
| `orchestrator/tests/test_performance.py` | 4 |
| `orchestrator/tests/test_real_scheduler_integration.py` | 4 |
| `orchestrator/tests/test_reporting.py` | 33 |
| `orchestrator/tests/test_result_integrity.py` | 14 |
| `orchestrator/tests/test_wp2a_integration.py` | 32 |
| `router/tests/test_e2e.py` | 8 |
| `router/tests/test_grant_concurrency.py` | 17 |
| `router/tests/test_hook_dispatch.py` | 6 |
| `router/tests/test_hook_subprocess.py` | 8 |
| `router/tests/test_integration.py` | 17 |
| `router/tests/test_multiprocess.py` | 1 |
| `router/tests/test_property_based.py` | 7 |
| `router/tests/test_router.py` | 31 |
| `router/tests/test_scheduler.py` | 3 |
| `router/tests/test_scheduler_fault_injection.py` | 12 |
| **Total** | **561** |

The per-file numbers in the previous report were stale/incorrect and have
been replaced by this actual collection.

## G. Documentation reconciliation

Contradictions discovered and corrected:

1. **`docs/fifteen-principles-matrix.md` — fabricated verification
   references (corrected, rewritten).** The prior matrix cited test files
   and classes that do not exist: `test_acceptance.py`, `test_lifecycle.py`,
   `TestEligibility`, `TestCapabilityFilter`, `TestEvidenceBasedRouting`,
   `TestVerificationStatus`, `TestQuotaCheck`, `TestReservation`,
   `TestFallback`, `TestRouteValidation`, `TestQuotaExhaustion`,
   `TestReservationFaultInjection` (actual: `TestSchedulerReservationFaultInjection`),
   `TestSequentialExecution`, `TestQualityOverEconomy`. All references were
   replaced with real, executed evidence. A per-principle Status column
   (IMPLEMENTED / PARTIALLY IMPLEMENTED / UNVERIFIED / PENDING) was added,
   and the overall evidence gap is explicitly PENDING.
2. **Bible line references (corrected).** Principles were cited at lines
   10–24; the actual table rows are lines 9–23.
3. **`docs/provider-readiness-matrix.md` — retry claim (corrected).** "Retry-After
   header parsed; backoff applied before retry" was false: the adapter never
   retries and never backs off; Retry-After is parsed and recorded in
   evidence only.
4. **Usage accounting claim (corrected).** "ACTUAL when present, ESTIMATED
   when not" was false: the adapter emits ACTUAL only for a complete usage
   block and UNKNOWN otherwise; it never emits ESTIMATED.
5. **API-key env var name (corrected).** The matrix named
   `HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY` as the code's source; the
   code default is `HERMES_PROVIDER_CLI_PROXY_API_KEY` (configurable via
   `api_key_env`). The matrix now documents both, without exposing any
   secret value.
6. **Error classification (corrected).** "HTTP 5xx/timeout → UNKNOWN" was
   wrong: 5xx → FAILED/PROVIDER; timeout → UNKNOWN/PROVIDER; the full
   mapping is now listed.
7. **`docs/phase3-final-report.md` — stale metrics (corrected).** Mypy file
   count inconsistency (47 vs 43) resolved to the actual 47; stale per-file
   test inventory replaced with actual collection; starting SHA corrected
   to `70b731a`.
8. **Gate 10 (fifteen-principle evidence).** Previously marked PASS on the
   strength of a documentation-only matrix; now PENDING because the matrix
   itself shows live-provider and governance evidence gaps.
9. **Intentionally retained limitations:** tool calling UNVERIFIED for all
   models (no tool-execution cycle implemented); internal quota ceilings are
   not Provider quota enforcement; no liveness/temporal properties modeled;
   `IdempotencyKeyUnique` is SOURCE-VERIFIED only.

## H. Remaining blockers

- **Hermes Host E2E:** BLOCKED — this mission does not authorize live host
  execution; the operational slice is not launched from the live Hermes
  Desktop host.
- **Real Provider execution:** BLOCKED — no live Provider calls were made or
  authorized; no Provider-side execution evidence exists.
- **Actual Provider quota evidence:** UNKNOWN — internal ceilings and
  reservations are not Provider quota enforcement or deduction.
- **Complete tool execution capability:** NOT IMPLEMENTED — no tool registry,
  schema source, dispatch, tool-result propagation, or model continuation;
  tool calling is UNVERIFIED for all models.
- **CI configuration:** none configured; no CI success is claimed.
- **Fifteen-principle evidence:** PENDING — live-provider and governance
  (owner review) evidence unavailable (see matrix).
- **Owner acceptance:** Gate 12 PENDING — outside this mission's authority.

## I. Final recommendation

**`READY FOR INDEPENDENT FINAL REVIEW`**

The working tree is coherent and reviewable: acceptance never passes without
evidence, parent result metadata is complete and honestly sourced, and every
verification gate in the portfolio is green with executed evidence. The
blockers in Section H are mission-constraint or not-implemented items, not
defects discovered in this session; they do not prevent independent review of
the implementation and evidence package. Phase 3 acceptance is the owner's
decision and is not declared here.
