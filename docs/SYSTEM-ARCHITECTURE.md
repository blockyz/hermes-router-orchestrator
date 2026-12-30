[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supplemental legacy reference, not current execution instructions.** [Product definition](PRODUCT_DEFINITION.md), [contract](PRODUCT_CONTRACT.md) and [current status](PROJECT_STATUS.md) govern. Desktop gates, phase-specific restrictions, fixed Main aliases, external checkout instructions and reported-but-unreproduced findings below describe older targets/revisions only; they do not override CLI-only acceptance, session-bound Main or the single canonical checkout. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. No readiness or execution claim is refreshed by this label.

Received final HTTP 500/503 is a failed, counted invocation. Preserve evidence and Task Contract, exclude route/pool and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

# Hermes Router & Orchestrator — System Architecture

**Architecture status:** Target architecture; implementation is only partially verified.  
**Core boundary:** Two systems; one runtime authority.

## Operational decision (2026-12-26)

Preserve the managed lifecycle pending equivalent live evidence. The diagram below is a target, not a list of running services. The historical proxy path was Skill → checked plugin → worker → RequestRuntime → OperationalMultiProviderSlice → integration/lifecycle → protected adapter → local proxy. See [measurements and limits](PROJECT_STATUS.md).

|Owner|Why keep it; cost or alternative|
|---|---|
|Native Hermes, Skill and Desktop guard|Native understanding, decomposition, final prose. Single-use checked arguments prevent a plain turn from authorizing dispatch. Skill text costs prompt space; no second LLM planner.|
|ParentRequest, DAG, orchestrator|Native can plan and join, but the runtime validates edges, gates children on actual acceptance and checks joined output. Removing this would lose enforcement. Per-request snapshot and topological walk; no durable workflow service.|
|Registry, liveness, Scheduler|Reviewed bindings, live projection and external evaluations precede selection. Inventory preference is not a score. Hash checks and SQLite reads trade time for drift detection; native labels alone are insufficient.|
|Resource coordinator, reservations, grants|Admission under SQLite write lock, claim fence and scoped grant consumption are distinct from upstream charges. The added pool record survives rejection even when the reservation is released. More writes, but no separate quota daemon.|
|Adapter and recovery|One controlled POST per attempt; independent fallback after definitive rejection or final received 500/503. No migration of ongoing tool sessions. Native delegation and proxy retries are outside this boundary.|
|Acceptance, aggregation, accounting, reporting|Executable cases, producer artifacts and exact joins can reject HTTP success. Reuse task attempts and parent rollup; extra verification subprocess and receipt bytes buy testable acceptance and attribution. Hermes still presents the result.|

A thinner alternative would delegate checked edges, acceptance and aggregation back to the host. Native parallel work is demonstrated, but equivalent rejection, settlement and replay guarantees are not. No second orchestrator was added or existing guarantee removed. The common allocation pass replaces per-plan provider-pool checking and runs before provider filtering.

## 1. System map

```mermaid
flowchart TD
    U[User Request / Job] --> I[Request Intake and Validation]
    I --> A[Request Assessment]
    A -->|Simple / one unit| T[Single Task Contract]
    A -->|Real multi-unit need| D[Task Planner / Decomposer]
    D --> G[Task + Dependency + Resource Graph]
    T --> R[Shared TaskRunner Path]
    G --> O[Parent Orchestrator]
    O --> R
    R --> C[Task Contract Validation]
    C --> M[Execution Mode per Task]
    M --> S[Scheduler: Eligibility and Route Selection]
    S --> X[Resource Admission: Grant / Reservation / Capacity]
    X --> L[Task / Attempt Lifecycle]
    L --> AD[Execution Adapter]
    AD --> F[Failure / Retry / Fallback / Reconciliation]
    F --> L
    AD --> AC[Acceptance]
    AC --> AG[Aggregation]
    AG --> TR[Lean Trace / Accounting / Report]
    TR --> RESP[Final User Response]
    EV[Execution Evidence] -.-> MI[Future Model Intelligence & Scoring]
    MI -. route preferences only .-> S
```

The diagram shows intended component relationships. It does not prove all current call paths exist. The real Hermes Desktop entry point and production Adapter chain still require source/operational verification.

## 2. Two systems

### System 1 — Routing & Orchestration Runtime

Owns all runtime decisions and state transitions:

- request intake and validation;
- Job/Task creation and conditional decomposition;
- canonical Task Contract creation/validation;
- dependency and resource graph;
- parent orchestration;
- authoritative route eligibility and selection;
- live availability and resource admission;
- Grant enforcement and Reservation lifecycle;
- Execution Mode per Task;
- Task and Attempt lifecycle;
- Adapter invocation;
- failure classification, bounded retry, and contract-preserving fallback;
- UNKNOWN reconciliation;
- acceptance and aggregation;
- lean trace and truthful accounting/reporting.

### System 2 — Model Intelligence & Scoring

A future evidence system. It qualifies identity-matched model/provider/route evidence, evaluates task-specific capabilities and quality, compares formula candidates, and emits route preferences with provenance. It has no runtime authority. Its output cannot override Scheduler eligibility, live capacity, Grant, Reservation, Contract, Attempt, Fallback, UNKNOWN, or Acceptance.

## 3. Runtime authority chain

> **Scoring recommends preferences; Scheduler determines eligibility and execution selection; Orchestrator manages execution.**

- **Task Contract** defines what must be done and accepted.
- **Planner/Decomposer** determines whether one Task is enough or several are justified.
- **Parent Orchestrator** coordinates Tasks and their dependencies.
- **Scheduler** is the single authoritative component for runtime route eligibility and selection.
- **Resource Coordination** enforces capacity/reservation rules; it does not invent Provider usage.
- **TaskRunner/Lifecycle** manages the Task's Attempts and outcomes.
- **Adapter** performs the actual Provider/tool boundary operation.
- **Acceptance** determines whether the Contract's requirements were met.
- **Aggregator** assembles the Job result from Task outcomes.

Actual current-code owners must be confirmed by Phase 3 source review. This is the target ownership model.

## 4. One shared execution path

Simple and complex requests should not become two incompatible runtime systems. A simple request bypasses unnecessary graph construction and multi-Task coordination, but still uses the same canonical Contract, Scheduler, resource checks, TaskRunner, Adapter, Acceptance, Trace, and Accounting semantics.

```text
Simple: Job -> 1 Task -> 1 Contract -> shared TaskRunner path
Complex: Job -> Task Graph -> Parent Orchestrator -> shared TaskRunner(s)
```

One Task can use Agentic execution and multiple Attempts. Task count does not determine Execution Mode.

## 5. Independent decision dimensions

| Dimension | Values | Meaning |
|---|---|---|
| Task granularity | SINGLE_TASK / MULTI_TASK | Number of logically separate work units |
| Task Execution Mode | ONE_SHOT / AGENTIC / HYBRID | How an individual Task is executed |
| Parent Orchestration Strategy | SINGLE / SEQUENTIAL / PARALLEL / HYBRID | How multiple Tasks are coordinated |
| Physical dispatch admission | concurrent / paced / serialized / queued / blocked | What current resource limits permit |

Do not collapse these dimensions into one “simple/complex” label.

## 6. State ownership and evidence

Job, Task, Attempt, Reservation, Grant, and Provider-route availability are separate state domains. A Task can be operationally finalized as `NEEDS_RECONCILIATION` while its associated Reservation remains `UNKNOWN_OUTCOME`. Ending a Task does not prove that an external Provider stopped executing or that quota was not consumed.

Every state transition must have an owner, a legal predecessor state, an event/evidence condition, and idempotent behavior where required. See `09-open-decisions-and-state-policy.md` for provisional state candidates and open decisions.

## 7. Reporting and evidence flow

Routine user output should be concise and report the actual outcome. Detailed operational reports are retained as minimum-sufficient structured evidence and surfaced on user/admin request or through a separately approved administrative mechanism. Do not add a model call solely to produce a report.

The trace should explain route selection, task/attempt execution, failure/retry/fallback, acceptance, and accounting. It must not store secrets or full payloads by default. `ACTUAL`, `ESTIMATED`, and `UNKNOWN` values remain distinguishable.
