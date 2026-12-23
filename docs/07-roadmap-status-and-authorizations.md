# Roadmap, Current Status, and Authorizations

**Status baseline:** 2026-12-22  
**Canonical Bible:** 15 principles  
**Phase 3:** `IN PROGRESS — NOT ACCEPTED`

## 1. Phase status

| Phase | Status | Meaning |
|---|---|---|
| 2.5 Routing Core | Stabilized baseline | Not equivalent to complete Production Readiness |
| 2.6 Architecture/design | Established | Target design established |
| 2.7A / 2.7B.1 / 2.7B.2 / 2.7C | Closed with documented limitations | Do not assume all integration gaps closed |
| 2.8 | Reported complete in bounded foundation scope | Aggregation/reporting foundations; production linkage not established |
| 2.9 Lifecycle | Reported accepted with limitations | Does not prove full multi-Attempt fallback/E2E |
| Phase 3 overall | **IN PROGRESS — NOT ACCEPTED** | Integrated readiness remains unproven |
| Phase 3-A | Report created per agent summary; review pending | Source report itself has not been supplied here for independent review |
| Phase 3-B | Pending | Behavioral Contract and Verification Matrix after Phase 3-A acceptance/approval |
| Phase 3-C | Not started | Confirmed gap closure; requires specific authorization |
| Phase 3-D | Not started | Integrated verification; must be authorized and safely staged |
| Phase 3-E | Not started | Final acceptance review |
| Pre-4 | **NOT STARTED** | Direction accepted; wait for Phase 3 acceptance and separate authorization |
| Phase 4 | **NOT STARTED** | Scoring runtime not implemented/authorized |

## 2. Previous bounded phase evidence

- Phase 2.8D reported isolated Aggregation foundation: `aggregation.py` and tests; 23 tests reported.
- Phase 2.8E reported read-only Reporting Projection: `reporting.py` and tests; 33 reporting tests plus 23 aggregation tests reported (56 total). These foundations were non-persistent and had no production request-path callers in the report.
- Phase 2.9 lifecycle was reported accepted with limitations.
- A Phase 3 test report earlier claimed 318 tests, but its internal arithmetic conflicted with another count (302 unique plus subtests versus category totals). TLC and some formal properties were also reported incomplete. Do not reuse historical totals as current verification.
- Four TLA+ models were reported: routing eligibility, contract-preserving fallback, resource reservation safety, and candidate authorization lifecycle. Prior findings included properties not actually checked by TLC, unconditional capability/mode predicates, finite capacity assumptions, and UNKNOWN/no-fallback gaps. Re-verify current specs and outputs.

## 3. Phase 3-A status

A Source-of-Truth Reconciliation report was reportedly created at:

`E:\hermes\docs\project-reference\12-phase-3a-source-of-truth-reconciliation-report.md`

The supplied summary said completion criteria were only partially met. Reported unknowns include the upstream caller of `ExecutionIntegrationCoordinator.execute_task()`, concrete Production Adapter implementations, multiple-Attempt support, and Attempt ID propagation into trace. The actual report has not been uploaded for review in this conversation. Therefore Phase 3-A review/acceptance remains pending.

## 4. Agreed staged execution plan

The user and assistant agreed to this sequence:

| Stage | Work | Exit evidence | Current authorization |
|---|---|---|---|
| 0 | Isolate test DB and Shadow Log paths | No test touches `E:\hermes`, live `router.db`, or production Shadow Log | **AUTHORIZED**, exact limits below |
| 1 | Independently reproduce reported findings | Raw results, root cause, valid fixtures, call-path proof, hashes | **AUTHORIZED**, exact limits below |
| 2 | Limited code fixes: Grant, Provider state, Capability, Reservation | Test fails before fix and passes after; minimal diff | **NOT AUTHORIZED — review first** |
| 3 | Regression and Integration verification | Valid fixtures and assertions for block reason; isolated state | **NOT AUTHORIZED yet**; depends on Stage 2 approval |
| 4 | Behavioral Contract, State policies, consolidate selection logic | Approved semantics and single authoritative Scheduler path | **NOT AUTHORIZED yet**; Phase 3-A must be reviewed/accepted before this stage |
| 5 | E2E, Formal, Hermes Desktop/Sub-Agent | Phase 3 verification gates | **NOT AUTHORIZED yet** |
| 6 | Pre-4 | Offline scoring design/evaluation | Separate authorization after Phase 3 acceptance |

Phase 3-A report review runs in parallel with authorized Stage 0/1 work and should be accepted before Stage 4. Do not interpret this as permission to begin Stage 2/3 code changes.

## 5. Exact Stage 0 authorization

Stage 0 may create an isolated test workspace/copy and separate temporary DB/Shadow Log paths. If required, the Hook may receive a narrowly scoped, test-only path configurability change so the test copy can explicitly point to temporary files.

This authorization is limited to path selection/isolation:

- production default paths must remain unchanged;
- the test path must be explicit and isolated;
- no Grant, route selection, capability, dispatch, Reservation, accounting, or enforcement behavior may be changed;
- do not access the live DB or log for tests;
- no source outside the necessary test-isolation seam may be modified;
- preserve before/after hashes and exact diff.

If isolation requires any broader Hook change, stop and report the need; do not improvise.

## 6. Exact Stage 1 authorization

Stage 1 may inspect and execute deterministic reproductions against the isolated copy only. It may use Fake Adapters and temporary DB/log files. It must produce raw output, exact source path/symbol/line evidence, test preconditions, final persisted state, root cause, and hashes.

The copy used for Stage 1 must include the components needed for the claim. A prior Cloud copy reportedly lacked `orchestrator/`; do not describe results from that incomplete tree as integrated-system tests. Include router, hooks, orchestrator, relevant tests, and required fixtures in a complete isolated copy before claiming cross-component findings.

Cloud's reproduction scripts were offered but have not yet been supplied as files in this package. If they are supplied, inspect them before execution; do not run unknown scripts against the main workspace.

## 7. Grant control scope for the current pilot

The approved initial Grant enforcement scope is limited to:

- `delegate_task`
- `ask_model_once`

The intended path should use the valid authoritative `consume_grant()` helper where applicable, and verify run identity, mode, expiry, task class, and invocation capacity.

**The main-model execution path is explicitly not covered by this initial Grant pilot.** Do not imply global Grant Enforcement. Its actual call path remains a separate item to map and decide later.

The helper's Task Class support is reported missing and is a candidate for Stage 2, not Stage 1 modification.

## 8. Open behavior requiring a decision

When Hook `option` is absent, the current report says no Grant checks occur. This may be intentional for some operation classes or may be Fail-Open. During Stage 1, reproduce and report exact paths and affected operations. Do not choose or implement the missing-option policy. User decision is required before Stage 2.

Two of four Cloud-reported failing tests expected Grant consumption for a `NORMAL` model. Determine whether those tests contradict the intended Grant contract or the Hook's actual policy. Do not change the tests or behavior merely to make them green; report evidence and the semantic decision needed.

## 9. Reported Cloud execution evidence (not independently reproduced here)

Cloud reported a separate-copy run of 78 tests: 74 passed and 4 failed. Two failures were attributed to a missing `orchestrator/` directory in the copy; two expected Grant consumption for model class `NORMAL`. Cloud also reported that removing Hook Grant enforcement still allowed four blocking tests to pass because the model fixture was absent from Registry—an important false-positive discovery.

Cloud further reported a 100-round, 8-process concurrency experiment against the last Grant slot: exactly one process succeeded per round in the tested `consume_grant()` path. This supports atomic Grant capacity counting in that test scenario. It does not prove the Hook calls the helper, that all Grant dimensions are enforced, or that all helper preconditions/transactions are correct.

These reports are evidence inputs for Stage 1, not independently verified facts in this reference set.

## 10. Non-negotiable environmental constraints

- Windows 11, Hermes Desktop—not a CLI-only substitute for operational tests. Historical reported versions: Hermes Desktop `1.0.6`, Advanced Delegation `1.2.1`, and CLIProxyAPI `v8.1.18`; CLIProxyAPI was reported on `localhost:8317` with config under `D:\cliproxy`. Re-verify before operational tests; do not access its Management API or Usage Queue.
- `E:\hermes` is the shared workspace root and is not a Git repository.
- Canonical English project references live directly under `E:\hermes\docs\project-reference\`.
- Router: `E:\hermes\router`; Orchestrator: `E:\hermes\orchestrator`.
- Preserve main model/working state (reported main model: `sealion coding`) and credentials/configuration.
- Protected production files require separate explicit approval for changes: `router.py`, `scheduler.py`, `registry.py`, `grants.py`, `pre_tool_call_enforce.py`.
- Never authenticate to CLIProxyAPI Management or access Usage Queue; prior attempts reportedly caused IP lockout.
- No real Provider probes, quota discovery, inference, live quota spend, or service/process restart without explicit authorization.
- No test against live `router.db`; use isolated temporary SQLite and fake adapters.

## 11. Stop conditions

- Stop Stage 0 if path isolation requires a behavior change beyond path configurability.
- Stop Stage 1 after the reproduction report; do not patch the defects.
- Stage 2 requires a separate user approval after review.
- Do not begin Phase 3-B/Stage 4 before Phase 3-A review and acceptance.
- Do not start Pre-4 before Phase 3 acceptance and separate authorization.
- Do not integrate Scoring into runtime before Phase 4 approval.
