[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

# Use Cases and Scenario Coverage Map

The complete Cloud test catalog is preserved in `04-cloud-test-scenarios-132-fa.md` (132 scenarios: 105 from the prior catalog and 27 Cloud additions). That file is a historical scenario-definition source, not current execution authority or a passed-test count. Current flow and CLI-only acceptance below supersede its older Desktop, retry-engine and default-budget assumptions. This document explains the use-case families and their relationship to the project goals.

## 1. Primary use cases

| Use case | User value | Expected system behavior |
|---|---|---|
| Simple request | Fast, low-overhead completion | Current session Main completes directly; no Worker, classifier or unnecessary decomposition |
| Single Task with tools | Reliable work that needs iteration | One Task with Agentic execution; tool loop and attempts stay traceable |
| Multi-output request | Separate deliverables | Distinct Task Contracts only when independence/acceptance boundaries justify them |
| Dependency chain | Correct stage ordering | Dependent Tasks wait for accepted prerequisite outputs |
| Independent inspections | Lower wall-clock time | Safe read-only branches may run in parallel; aggregate after completion |
| Conflicting code changes | Avoid lost updates/corruption | Serialize, isolate, or block; do not assume declared file scopes are enforced |
| Task-specific routing | Better result per work type | Each Task gets a suitable Model/Provider Route, not one global model |
| Severe RPM restriction | Avoid Agentic stalls | Valid One-shot alternative only if same Contract is achievable; otherwise another qualified Agentic route or capacity queue/wait; no Router execution deadline |
| Provider outage / quota | Recover safely | Classify, exclude/pause Route as appropriate, use eligible fallback or stop |
| Ambiguous timeout | Avoid duplicate side effects and false accounting | UNKNOWN remains explicit; no blind redispatch |
| Native Hermes delegation | Prove the installed public Windows CLI workflow | Observe actual native child activation, route/contract binding, permissions, result return and delivery; Desktop is not a gate |
| On-demand reporting | Accountability without constant overhead | Store lean evidence; detailed reports on demand, without an extra LLM judge |

## 2. Coverage groups in the 132-scenario source catalog

| Section | IDs | Focus |
|---|---|---|
| Request intake / decomposition | REQ-01…REQ-10 | Single-task default, real decomposition, ambiguous request |
| Route / execution mode | SEL-01…SEL-12 | Capability, task-specific route, One-shot/Agentic/Hybrid |
| Provider limits / One-shot | LIM-01…LIM-13 | 1 RPM, Retry-After, daily quota, TPM, artificial decomposition |
| Dependency / Parallel | PAR-01…PAR-16 | Read/write conflicts, isolation, cycles, aggregation safety |
| Capacity / Reservation | CAP-01…CAP-10 | Concurrency, RPM, unknown capacity, race, TTL, priority |
| Attempt / Retry / Fallback | ATT-01…ATT-25 | Failure classification, idempotency, stale response, partial writes |
| UNKNOWN / Accounting | UNK-01…UNK-10 | Usage evidence, reconciliation, time/token accounting |
| Acceptance / Aggregation / Reporting | AGG-01…AGG-12 | Partial completion, unverified output, access, retention |
| Hermes Desktop / Sub-Agent | HERM-01…HERM-10 | Real tool delegation, permissions, application path |
| Validation / Cancel / Recovery / Security | VAL-01…VAL-04, CAN-01…CAN-02, REC-01…REC-03, SEC-01…SEC-05 | Inputs, cancellation, crash/restart, injection, secrets, recursive delegation |

## 3. Test execution labels

- `H`: historical catalog label for Hermes Desktop operational tests only. It is not a current CLI PASS. New acceptance records must identify public Windows CMD/PowerShell CLI separately from component/fake and live-provider evidence. Live calls require explicit authorization and current capacity.
- `F`: code-level test with deterministic Fake Adapter and isolated temporary state.
- `U`: Unit or Property-Based test.
- `PASS`: expected behavior demonstrated with valid setup and evidence.
- `FAIL`: test ran through the intended path and observed behavior violated the expectation.
- `BLOCKED`: a named prerequisite/path is absent or unavailable; not a PASS. Distinguish an external-provider limitation from a missing repository implementation or acceptance capability.

A blocking test must assert *why* it blocked. A test that blocks because its Model is absent from Registry does not prove that Grant or Eligibility blocked the dispatch.

## Current flow assertions for all families

The shared task-qualified Scheduler selects Routes across ONE_SHOT/AGENTIC/HYBRID. ONE_SHOT means no autonomous model-driven loop, not exactly one physical send. AGENTIC requires >=5 effective available RPM plus separate tool/protocol/continuation capability evidence; compatible ~1-RPM ONE_SHOT remains possible. Unknown capacity is not unlimited.

Hermes owns native retries/timeouts/tools/permissions; Router adds no execution deadline, output ceiling, iteration default or competing retry loop. Transport fallback requires definitive native failure/exhaustion and safe settlement. Independently verified Task/Attempt-bound content rejection with safe settled effects may fall back without transport exhaustion: exclude only the producing Route, not healthy shared-pool siblings, retaining earlier exclusions. Scheduler preserves the same contract and re-admits each candidate. Session Main is final compatible fallback once after Specialist exhaustion, with trusted authorization. UNKNOWN effects/sends, elapsed time or native terminal status alone never permit replay.

The public native path remains single-AGENTIC with no established authoritative settlement/exhaustion producer. These are required scenarios, not a completeness claim. Initial sourced inventory assessment needs neither shadow mode nor continuous rescoring/full calibration; ordinary history supports explicit on-demand improvement, not automatic promotion.

## 4. Global assertions for each scenario

Where applicable, every scenario should verify:

1. Job, Task, Attempt and model/provider call counts.
2. Route selection and exact decision reason.
3. Task/Attempt/Job final states.
4. Reservation and Grant persisted state and resource effect.
5. Actual/estimated/unknown usage labels.
6. Trace/report consistency.
7. Contract preservation and acceptance criteria.
8. Correct access/permission boundary and absence of unintended side effects.

## 5. Beyond 132: required expansion candidates

These are additional candidate scenarios, not yet individually approved/tested. Give stable IDs during Phase 3-B:

- Shared quota bucket: two models share one Provider/account RPM or TPM limit.
- Explicit user/native or real Provider budget exhausted while some Tasks remain; no invented Router default budget.
- Cancellation races with an in-flight successful Provider response.
- Two independent reconcilers process the same UNKNOWN reservation concurrently.
- Restart after result returned but before persistence.
- Retry/new-Task fairness and starvation under a sustained queue.
- Late response from an older Attempt after fallback result was accepted, including delayed usage evidence.
- Agentic partial workspace changes followed by failure and safe recovery/commit.
- Native child permissions and explicit user/resource limits propagate without escalation; Router does not create a parallel workspace/permission engine.
- A task is delivered but evidence is insufficient for acceptance.
- A quota reset window is unknown or stale.
- Provider/account concurrency shared across distinct Models and Routes.

## 6. Interpretive corrections for the preserved Cloud source

The Persian source catalog is preserved byte-for-byte. The following clarifications are normative for future test design and prevent ambiguous expectations from being interpreted incorrectly:

- **HERM-10:** “no quota touched” must not mean that an authorized live Provider call somehow consumes no quota. The acceptance condition is: no unapproved Provider/quota use, no access to production credentials or live database, and no spend beyond the explicit approved test budget. Fake Adapter tests must not call real Providers.
- **SEC-03:** a local test can prove that the synthetic canary does not appear in local prompts, logs, traces, or persisted test artifacts. It cannot prove that an external Provider retains or does not retain data; that requires Provider policy/evidence and is outside a local Fake test.
- **HERM-01/HERM-02:** a successful pasted prompt or textual claim is not sufficient. Observe actual native delegation through the installed public Windows CLI. Original Desktop observations remain historical and cannot satisfy that gate.
- **CAP-08 / UNK-04 / ATT retry limits / queue waits / retention:** do not invent numerical production limits. Hermes owns retries/timeouts/backoff; test harness watchdogs and observation intervals are not execution deadlines or exhaustion evidence. Explicit user settings and real Provider/Model/protocol limits still apply.
- **HERM tests:** use a dedicated workspace and explicit budget approval if a real Provider is involved. The default path should be Fake/test Provider; do not test against the main workspace or live `router.db`.

## 7. Test inventory policy

The 132 rows are scenario definitions, not 132 passing tests. Maintain a separate canonical Test Inventory mapping each Scenario ID to concrete test file/function, category, fixtures, expected state, evidence, and latest execution status. Report unique tests, parametrized cases, and subtests separately. A scenario can map to several test cases, and one test can cover multiple related invariants only when each is asserted explicitly.

Historical references to `W/FINAL_ACCEPTANCE_MATRIX.csv` refer to the revision/workspace recorded in their evidence, not permission to use an external checkout or proof of a current inventory. Consult [current status](PROJECT_STATUS.md) for retained evidence. Keep 132 Persian definitions, S01–S45, P0 and M1–M4 distinct. M1–M4 exercise zero to three rejections; extend the same chain with test_server_recovery, not new scenario numbers. No inferred S01–S30 mapping.
