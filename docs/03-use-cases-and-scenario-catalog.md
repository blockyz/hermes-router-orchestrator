[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

# Use Cases and Scenario Coverage Map

The complete Cloud test catalog is preserved in `04-cloud-test-scenarios-132-fa.md` (132 scenarios: 105 from the prior catalog and 27 Cloud additions). That file is the detailed scenario source. This document explains the use-case families and their relationship to the project goals.

## 1. Primary use cases

| Use case | User value | Expected system behavior |
|---|---|---|
| Simple request | Fast, low-overhead completion | One Job, one Task, one Contract; suitable route; no unnecessary decomposition |
| Single Task with tools | Reliable work that needs iteration | One Task with Agentic execution; tool loop and attempts stay traceable |
| Multi-output request | Separate deliverables | Distinct Task Contracts only when independence/acceptance boundaries justify them |
| Dependency chain | Correct stage ordering | Dependent Tasks wait for accepted prerequisite outputs |
| Independent inspections | Lower wall-clock time | Safe read-only branches may run in parallel; aggregate after completion |
| Conflicting code changes | Avoid lost updates/corruption | Serialize, isolate, or block; do not assume declared file scopes are enforced |
| Task-specific routing | Better result per work type | Each Task gets a suitable Model/Provider Route, not one global model |
| Severe RPM restriction | Avoid Agentic stalls | Valid One-shot alternative only if same Contract is achievable; otherwise another Agentic route or bounded queue |
| Provider outage / quota | Recover safely | Classify, exclude/pause Route as appropriate, use eligible fallback or stop |
| Ambiguous timeout | Avoid duplicate side effects and false accounting | UNKNOWN remains explicit; no blind redispatch |
| Hermes Sub-Agent delegation | Make actual desktop workflow work | Verify actual delegation tool invocation, child activation, contract/permission propagation, result return, and stop behavior |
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

- `H`: actual Hermes Desktop operational test. A real Provider call can consume quota; use only with explicit budget approval or a verified test Provider.
- `F`: code-level test with deterministic Fake Adapter and isolated temporary state.
- `U`: Unit or Property-Based test.
- `PASS`: expected behavior demonstrated with valid setup and evidence.
- `FAIL`: test ran through the intended path and observed behavior violated the expectation.
- `BLOCKED`: required capability/path is absent or unavailable in the test environment; not a product failure verdict.

A blocking test must assert *why* it blocked. A test that blocks because its Model is absent from Registry does not prove that Grant or Eligibility blocked the dispatch.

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
- Job-level token/attempt budget exhausted while some Tasks remain.
- Cancellation races with an in-flight successful Provider response.
- Two independent reconcilers process the same UNKNOWN reservation concurrently.
- Restart after result returned but before persistence.
- Retry/new-Task fairness and starvation under a sustained queue.
- Late response from an older Attempt after fallback result was accepted, including delayed usage evidence.
- Agentic partial workspace changes followed by failure and safe recovery/commit.
- Sub-Agent inherits a stricter Token/Tool/Workspace limit than Parent and cannot escalate.
- A task is delivered but evidence is insufficient for acceptance.
- A quota reset window is unknown or stale.
- Provider/account concurrency shared across distinct Models and Routes.

## 6. Interpretive corrections for the preserved Cloud source

The Persian source catalog is preserved byte-for-byte. The following clarifications are normative for future test design and prevent ambiguous expectations from being interpreted incorrectly:

- **HERM-10:** “no quota touched” must not mean that an authorized live Provider call somehow consumes no quota. The acceptance condition is: no unapproved Provider/quota use, no access to production credentials or live database, and no spend beyond the explicit approved test budget. Fake Adapter tests must not call real Providers.
- **SEC-03:** a local test can prove that the synthetic canary does not appear in local prompts, logs, traces, or persisted test artifacts. It cannot prove that an external Provider retains or does not retain data; that requires Provider policy/evidence and is outside a local Fake test.
- **HERM-01/HERM-02:** a successful pasted prompt or textual claim is not sufficient. Observe the actual Hermes Desktop tool invocation and Sub-Agent activation.
- **CAP-08 / UNK-04 / ATT retry limits / queue waits / retention:** the source catalog correctly marks some criteria unresolved. Do not invent numerical production limits. Define test parameters first, then obtain explicit approval for production policy values.
- **HERM tests:** use a dedicated workspace and explicit budget approval if a real Provider is involved. The default path should be Fake/test Provider; do not test against the main workspace or live `router.db`.

## 7. Test inventory policy

The 132 rows are scenario definitions, not 132 passing tests. Maintain a separate canonical Test Inventory mapping each Scenario ID to concrete test file/function, category, fixtures, expected state, evidence, and latest execution status. Report unique tests, parametrized cases, and subtests separately. A scenario can map to several test cases, and one test can cover multiple related invariants only when each is asserted explicitly.

Use W/FINAL_ACCEPTANCE_MATRIX.csv (W in status). Keep 132 Persian definitions, S01–S45, P0 and M1–M4 distinct. M1–M4 exercise zero to three rejections; extend the same chain with test_server_recovery, not new scenario numbers. No inferred S01–S30 mapping.
