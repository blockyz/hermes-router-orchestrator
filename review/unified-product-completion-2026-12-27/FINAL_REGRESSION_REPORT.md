# Regression evidence

881 unique pytest identities passed, 3 additional subtests. Counts deduplicated by JUnit classname/name. No skipped or failed cases in these green runs. Component and integration evidence only. Regression and additional groups ran concurrently; MI bridge/type edits finished during the broader pass, so the 27 affected MI/history and receipt cases were rerun on the final files. Not an atomic full-suite snapshot. Existing property, fault injection, subprocess, concurrency, workspace, delivery and legacy suites included. No independently traceable V1–V12 label mapping found; do not infer named coverage.

- regression.log: exit 0, 965.79s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short tests orchestrator/tests desktop_router test_mission.py --junitxml=X:\unified-1227\regression.xml`
- additional.log: exit 0, 207.99s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short router/tests staging --junitxml=X:\unified-1227\additional.xml`
- mi-final.log: exit 0, 52.57s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short tests/test_model_intelligence_workflow.py tests/test_model_intelligence_e2e.py tests/test_intelligence_history_compat.py desktop_router/test_receipts.py --junitxml=X:\unified-1227\mi-final.xml`
- lint-fixed.log: exit 0, 1.49s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py skills/model-intelligence/worker.py`
- types-fixed.log: exit 0, 0.84s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy router orchestrator desktop_router/worker.py skills/model-intelligence/worker.py`
- compiled.log: exit 0, 0.26s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m compileall -q router orchestrator desktop_router skills`
- format-final.log: exit 0, 0.15s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format --check desktop_router/worker.py router/capacity.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py`
- restart.log: exit 0, 2.82s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe tests/test_process_restart.py`
- race.log: exit 0, 11.25s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\race.py`
- host2.log: exit 0, 50.90s wall; `C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe -B scripts/host_delivery_probe.py`
- sdk.log: exit 0, 2.26s wall; `C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe X:\unified-1227\execution_probe.py`
- scenarios.log: exit 0, 18.47s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\scenarios.py E:\hermes\skills\model-routing-policy\registry.json`
- installed-preflight.log: exit 0, 1.75s wall; `C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe X:\unified-1227\installed_preflight.py E:\hermes\plugins\advanced-router-orc E:\hermes\skills\model-routing-policy\registry.json`
- MI-B.log: exit 0, 3.33s wall; `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\mi_b.py`
- apply-fixed.log: exit 0, 0.10s wall; `git apply X:\unified-1227\candidate.patch`

Ruff: changed Python files only; formatting checked on five files. Mypy: 63 sources, default untyped-body limitations. Python compileall, not a packaged Desktop build. See .meta for cwd, .xml for test identities. Host 2 used isolated installation before final MI bridge cleanup. Host and wire were controlled; host2/delivery-evidence.json is the per-case record.

## Unmodified bounded TLC models

### candidate_authorization_lifecycle (exit 0)

```
31 183 states generated, 49 distinct states found, 0 states left on queue.
32 The depth of the complete state graph search is 7.
3 INVARIANT TypeOK
4 INVARIANT EligibleCandidatesValid
5 INVARIANT RegistrationNotEligible
6 INVARIANT ActivationRequiresAuthorization
7 INVARIANT RetiredNotEligible
14 CHECK_DEADLOCK FALSE
```
### contract_preserving_fallback (exit 0)

```
31 317 states generated, 90 distinct states found, 0 states left on queue.
32 The depth of the complete state graph search is 9.
3 INVARIANT TypeOK
4 INVARIANT CapabilityImmutable
5 INVARIANT ModeImmutable
6 INVARIANT SelectedModelSatisfiesContract
7 INVARIANT FallbackPreservesContract
8 INVARIANT FallbackCountBoundedByFailures
9 INVARIANT FallbackChangesModel
20 CHECK_DEADLOCK TRUE
```
### DispatchFence (exit 0)

```
38 27217 states generated, 6318 distinct states found, 0 states left on queue.
39 The depth of the complete state graph search is 23.
4 INVARIANTS Capacity Bounded
5 PROPERTY UnknownFence ClaimSafe
```
### resource_reservation_safety (exit 0)

```
32 14361 states generated, 4617 distinct states found, 0 states left on queue.
33 The depth of the complete state graph search is 9.
3 INVARIANT TypeOK
4 INVARIANT CapacityRespected
5 INVARIANT ActiveReservationBounded
6 INVARIANT ValidStateTransitions
7 INVARIANT ActiveCountConservation
15 CHECK_DEADLOCK FALSE
```
### routing_eligibility (exit 0)

```
31 8041 states generated, 1152 distinct states found, 0 states left on queue.
32 The depth of the complete state graph search is 9.
3 INVARIANT TypeOK
4 INVARIANT SelectedModelEligible
5 INVARIANT NoUnauthorizedSelected
6 INVARIANT RegistrationNotEligibility
14 CHECK_DEADLOCK FALSE
```
Existing deadlock exceptions concern terminal states, not new overrides. DispatchFence models bounded recovery and width changes; no proof of Python, disk durability, middleware, or mixed-score behavior follows.