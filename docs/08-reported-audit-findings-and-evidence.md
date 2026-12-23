# Reported Audit Findings and Evidence Register

**Important:** This file consolidates reports supplied by the user from Cloud, Kiro, Hermes and other agents. The findings below are not all independently source-verified by this documentation task. Preserve provenance and re-run them against a complete isolated copy before making implementation claims.

## 1. Cloud separate-copy test report

Cloud reported executing 78 tests on a separate copy: **74 passed, 4 failed**. The copy reportedly did not include `orchestrator/`, so two failures were attributed to missing Orchestrator files and those results cannot establish integrated Orchestrator behavior. The remaining two failures expected Grant consumption for a model class called `NORMAL`; whether the tests are wrong or the Hook's policy is wrong remains an open semantic question.

Cloud also reported removing Grant enforcement from the Hook and observing that four “blocked” tests still passed because the target Model was not present in Registry. This is a false positive: the dispatch was blocked by missing fixture eligibility, not by Grant enforcement. Future block tests must assert the exact block reason and prove the route fixture is otherwise eligible.

Cloud reported that the Hook has a direct Grant-update path that does not commit the counter as expected: with a one-use Grant, three sequential calls were accepted and usage remained zero. The report says using `consume_grant()` caused the second and third calls to be blocked.

Cloud reported that `consume_grant()` itself passed a concurrency experiment: 100 rounds, 8 processes per round competing for the last Grant slot, exactly one success per round. This supports atomic capacity counting in that tested helper path. It does not prove the Hook invokes it or that all authorization dimensions are checked.

Cloud reported:

1. Hook direct Grant consumption path bypasses the helper and appears not to commit; sequential reuse was accepted.
2. Hook path does not verify `run_id`, execution mode, or Task Class in the reported path.
3. Missing `option` appears to bypass checks; intended behavior is undecided.
4. Scheduler appears to select Routes in `QUOTA_EXHAUSTED`, `COOLDOWN`, `RATE_LIMITED`, or `QUARANTINED` states; Router also reportedly admits QUARANTINED.
5. A requested capability string such as `NONSENSE` reportedly still received a Model Route.
6. UNKNOWN Reservation capacity appears to be released from active capacity too early: after 10 UNKNOWN reservations, an eleventh reservation was accepted. `CONSUMED -> UNKNOWN -> RELEASED` was reportedly permitted.
7. RPM enforcement was reported absent; a fixed active reservation ceiling of 10 was observed instead. A fixed concurrency cap is not RPM enforcement.
8. Route ordering reportedly falls back to alphabetical behavior because `quality_comparable` is always False. This is not an approved quality-ranking algorithm.
9. Three selection paths reportedly exist in `scheduler.py`, `router.py`, and the Hook with inconsistent rules.
10. Shadow classification reportedly hardcodes tasks as `coding`; a `deep-debug` request was recorded as coding. Such records are not qualified Scoring evidence.

The full Cloud scenario catalog is preserved in `04-cloud-test-scenarios-132-fa.md`.

## 2. Earlier independent audit claims

Previous Kiro/Gemini reports included:

- Hook paths for `delegate_task` and `ask_model_once` did not call `consume_grant()`.
- `consume_grant()` itself might have a concurrency race due to a read/modify/write sequence without a sufficiently broad transaction.
- Scheduler/Router filtering of `QUARANTINED` or `RATE_LIMITED` may be inconsistent.
- `classify_failure(status_code=None)` may raise `TypeError`.
- Registry migration may consume a cursor twice and skip a type migration.
- TaskContract shapes/conversions across Router/Scheduler/Orchestrator may differ.
- UNKNOWN Reservation capacity might not be counted after state change.

The newer Cloud concurrency experiment is positive evidence for the helper's last-slot capacity check, and narrows the old atomicity claim. The likely distinction is **helper atomicity versus Hook bypass**. Kiro's exact path and source context have not been supplied here, so the discrepancy must be resolved by direct reproduction and source review rather than treating either agent report as universally correct.

## 3. Current interpretation of Grant evidence

| Concern | Current evidence status |
|---|---|
| `consume_grant()` allows only one winner for last slot | Reported pass: 100 × 8-process runs |
| Hook calls `consume_grant()` on target paths | Reported no; reproduce |
| Hook direct update commits consumption | Reported no; sequential repro |
| `run_id` bound correctly | Reported missing; reproduce |
| Execution Mode bound correctly | Reported missing; reproduce |
| Task Class supported by helper | Reported missing; candidate Stage 2 change |
| Missing `option` behavior | Observed/reported bypass; policy undecided |
| Main-model dispatch Grant coverage | Explicitly outside current pilot; unknown globally |

Do not say “Grant enforcement is atomic” without qualifying the exact helper and test path. Do not say “Grant system is fixed” based on helper-only concurrency evidence.

## 4. Test false-positive rule

A security/eligibility block test is valid only if:

- the model and route exist in Registry;
- they satisfy all unrelated eligibility requirements;
- the test demonstrably reaches the enforcement under test;
- the expected block reason is asserted;
- the final persisted Grant/Reservation/Trace state is inspected;
- removing the target guard causes the test to fail.

A fixture failure is not evidence of correct enforcement.

## 5. RPM, route ranking and Shadow evidence

The reported fixed reservation ceiling of 10 must not be described as RPM control. Real route inventory must distinguish Provider/account/model/route/shared bucket limits. The reported alphabetical ordering is not a task-specific quality ranking. Before Scoring is designed, use only a clearly documented baseline preference; do not claim measured quality superiority.

The reported Shadow classifier that labels `deep-debug` as `coding` makes those misclassified records unsuitable for task-specific scoring. Existing Shadow records must not be silently treated as verified evidence. Retain as historical diagnostic artifacts if policy permits, but mark their task-class provenance invalid/unknown pending a repair and data-quality decision.

## 6. Phase 3-A source-of-truth summary (reported)

The Phase 3-A report summary supplied by the user claimed:

- `ExecutionIntegrationCoordinator.execute_task()` in `orchestrator/integration.py` is an integration-level execution method;
- its upstream caller / real user-facing entry point remains UNKNOWN;
- a TaskContract definition was reported at `orchestrator/contracts.py` with conversion in `SchedulerAdapter._convert_contract()`;
- `Scheduler.schedule()` was reported as authoritative selection;
- Reservation functions were reported in `router/scheduler.py`;
- `ExecutionLifecycleCoordinator` was reported as Task lifecycle owner;
- ExecutionAdapter interface was found but concrete Production implementations were not verified;
- Hook paths do not directly invoke Orchestrator;
- multi-Attempt support and Attempt ID propagation remain unverified.

The Phase 3-A report itself has not been attached here for independent line-by-line review. Do not promote these claims to source-verified without the original report and current source evidence. Hook-to-Orchestrator absence may be intentional depending on each Hook's responsibility; establish semantics before calling it a defect.

## 7. Other known verification concerns

- Earlier test-count reports conflicted (318 category total versus 302 unique plus subtests and arithmetic inconsistencies).
- Formal reports claimed four TLC runs, but only one property per config appeared checked; 21 properties were reported with only four confirmed checks.
- Previous TLA+ concerns included unconditional capability/mode predicates, finite capacity bounds, `NoValidFallback` stuttering without an explicit terminal outcome, and UNKNOWN capacity release semantics.
- 2.8 aggregation/reporting foundations were reported as isolated utilities with no production request-path caller.

## 8. Required next evidence

Stage 1 should provide raw output and source-level evidence for each current reported finding, including line numbers, valid fixtures, before/after DB state, Hook call chain, Grant helper invocation, Reservation query/state transitions, route filters, capability validation, and `classify_failure(None)` where relevant. Include a complete copy with router, hooks, orchestrator, tests, and required config. Hash all relevant files before/after.


## 9. Consolidated historical risk register (R-01…R-22)

These risks preserve the earlier project-reference register and are not all current confirmed defects. Status wording reflects the available reports and target requirements; Stage 1 must re-establish current source truth.

| ID | Risk | Impact | Required control/evidence | Current status |
|---|---|---|---|---|
| R-01 | User request does not reach expected Integration entry point | Runtime may be disconnected | Verify root caller and Hermes Desktop path | UNKNOWN in Phase 3-A summary |
| R-02 | Production Adapter missing/disconnected | Fake tests pass while real execution is unavailable | Identify concrete Production Adapter path | NOT VERIFIED |
| R-03 | Task and Attempt lifecycles conflated | Retry/fallback not traceable or safe | Separate lifecycle/transition tests | NOT VERIFIED |
| R-04 | Hook/Grant enforcement bypass | Tool permissions/limits not enforced | Trace each protected dispatch path; test Grant helper invocation | Reported by Cloud; Stage 1 reproduction |
| R-05 | UNKNOWN Reservation releases capacity too early | Oversubscription or duplicate execution | Inspect capacity queries, TTL, transition and reconciliation behavior | Reported by Cloud; Stage 1 reproduction |
| R-06 | Idempotency scope/retention unclear | Collisions or unexpected duplicate/reused operations | Verify schema, uniqueness, transaction and key policy | Requires source proof |
| R-07 | Failure classifier mishandles missing status | Classifier may crash before correct branch | Deterministic `None`, timeout, network and status tests | Reported previously; reproduce |
| R-08 | QUARANTINED/RATE_LIMITED/other Provider states not filtered consistently | Ineligible Route may dispatch | Scheduler/Router state tests and path inspection | Reported by Cloud; reproduce |
| R-09 | TaskContract definitions/conversions diverge | Requirements may be lost between components | Canonical schema, conversion and round-trip tests | Earlier Phase 3-A summary claims one definition; verify boundaries |
| R-10 | Agentic Route with 1 RPM stalls | Incomplete work and wasted tokens/time | Route/mode compatibility, queue and fallback tests | Target requirement; RPM implementation reported absent |
| R-11 | One-shot used for Task requiring tools/iteration | Acceptance/quality failure | One-shot eligibility and acceptance counterexamples | Target requirement |
| R-12 | Parallel writes conflict | Workspace corruption/inconsistent output | Access profile, isolation and conflict tests | Target requirement |
| R-13 | Declared Task access mistaken for enforced isolation | Undetected side effects | Verify sandbox/worktree/tool restrictions | Target requirement |
| R-14 | Aggregation/reporting disconnected from production path | Final report incomplete or inaccurate | Caller-path verification and E2E | Previously unproven |
| R-15 | UNKNOWN usage becomes zero | Misleading accounting/optimization | ACTUAL/ESTIMATED/UNKNOWN end-to-end tests | Target requirement |
| R-16 | Mock data contaminates verified evidence | Invalid Scoring decisions | Separate Simulation and Evidence provenance/storage | Pre-4 requirement |
| R-17 | Formula overweights speed/tokens | Fast/cheap but unacceptable result wins | Hard gates, task-specific quality, counterexamples, held-out evaluation | Pre-4 open |
| R-18 | Extra LLM judge creates runtime cost | Violates no-unnecessary-calls/quota goals | No normal-path judge absent separate approval | Prohibited for now |
| R-19 | Hermes Desktop does not activate Sub-Agent path | Code-level tests overstate readiness | Operational tool/delegation E2E | Not verified |
| R-20 | Excess report retention stores sensitive data | Privacy/security/storage risk | Minimal metadata, access controls, redaction and retention | Policy open |
| R-21 | Test counts/categories do not reconcile | False readiness claim | Canonical test inventory and arithmetic reconciliation | Historical discrepancy reported |
| R-22 | Formal properties not actually checked | Formal verification overstated | TLC each intended property and map to implementation tests | Historical gap reported |

## 10. Protected Core and environment preservation

The following files have been treated as protected in the project workflow and must not be changed without explicit approval:

- `router/router.py`
- `router/scheduler.py`
- `router/registry.py`
- `router/grants.py`
- `hooks/pre_tool_call_enforce.py`

Historical SHA-256 baselines previously recorded for these files must be recalculated against the current source before use; they are not asserted as current values in this package. No CLIProxyAPI Management API or Usage Queue access is permitted. Preserve the reported main model/working state (`sealion coding`) and credentials/configuration.


## 11. Historical formal-verification and test-count evidence

Earlier reports described these four TLA+ models and TLC state counts:

| Model | Generated states | Distinct states | Reported result |
|---|---:|---:|---|
| Routing eligibility | 823 | 168 | PASS reported |
| Contract-preserving fallback | 189 | 33 | PASS reported |
| Resource reservation safety | 14,633 | 4,673 | PASS reported |
| Candidate authorization lifecycle | 241 | 64 | PASS reported |

The state counts are historical report values, not freshly rerun in this documentation task. Four model runs do not imply that every listed property was checked. A later audit counted 21 reported properties (4 TypeOK plus 17 others) while only four checks appeared confirmed—one per config. The remaining property coverage and correct classification as invariant/action/temporal property require reconciliation.

A Phase 3 test report once claimed 318 tests with this category breakdown: Router unit 34, Integration 17, E2E 8, property-based 7, Orchestrator 252. Other passages reportedly stated 302 unique tests plus 3 subtests and “Unit 302/302”; the category arithmetic and terminology did not consistently reconcile. Another Kiro report referred to 14 `test_router` tests while a Hermes report described the file as nearly empty. These may involve different workspace copies or test paths. Historical `pytest` last-failed cache entries are not current execution evidence.

Do not repeat historical pass counts as current Phase 3 verification. A fresh canonical Test Inventory must identify exact files/functions, unique tests, parameterized cases, subtests, category membership, and environment.

## 12. Historical protected-file hashes

The following SHA-256 values were previously recorded as protected-file baselines. They are **historical references only**; recalculate against the active source before comparing or claiming preservation.

| Protected file | Historical SHA-256 |
|---|---|
| `router.py` | `a556201ef75e34ddb103b32f8a7d85546800a2212413b70e4040de1051f2b29c` |
| `scheduler.py` | `67c80965c3d3c8513f7d195ef9927ef98597e0285e998681debc0cdd41a7dc65` |
| `registry.py` | `a416e9171d185011e548f6ac608e1db32df0363bca5f4cd7936a17c064580d42` |
| `grants.py` | `08d91a4261e45d9a47387891b55fab56aabf9590cd4032bee19a364557cbb4bb` |
| `pre_tool_call_enforce.py` | `75f29cc48115c054ea960a8f64efbc8f01037e9bde9ce7bb00f4e48562f9b3c2` |

Any Stage 0 test-isolation change to `pre_tool_call_enforce.py` on the isolated test copy must be documented separately and must not silently change the production default or enforcement behavior.
