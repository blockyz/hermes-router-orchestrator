[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supporting design reference, not implementation acceptance.** [Product definition](PRODUCT_DEFINITION.md) and [contract](PRODUCT_CONTRACT.md) govern; [current status](PROJECT_STATUS.md) records verified implementation. Historical findings below remain explicitly historical. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. Acceptance is native Windows Hermes CLI in CMD/PowerShell, not Desktop.

## Settled flow and ownership

The current session Main completes simple requests directly, without a Worker or extra classification/aggregation call. Complex work is decomposed only for justified deliverables, dependencies, capabilities or acceptance boundaries. Select ONE_SHOT/AGENTIC/HYBRID per Task from the prepared exact Model/Provider/Route inventory; Scheduler applies task-qualified eligibility before approved scoped preference. AGENTIC needs >=5 effective RPM plus capability evidence; roughly 1 RPM may serve compatible ONE_SHOT work. Logical parallelism remains separate from physical capacity and queueing.

Hermes alone owns execution timeouts, native retries, Retry-After/backoff, connection/stream recovery, tools, workspace/permission decisions and termination; native retries do not depend on Router fallback consent. Router has no independent retry engine, request-type whitelist, generation-token ceiling, iteration/deadline defaults or workspace/permission system. Native safety, explicit user settings and real Provider/Model/protocol limits still apply. Admission estimates are not generation limits.

Definitively failed/exhausted native execution, or trusted content rejection of a settled result, may enter qualified Scheduler fallback under the unchanged Task Contract. Content rejection does not require transport retry exhaustion and excludes its producing Route, not a healthy shared pool. Exclude failed routes/pools as required; session Main is last, explicitly authorized, freshly admitted and non-recursive. Observation timeout, disconnect, elapsed time or native terminal status alone cannot establish exhaustion, settlement, release or replay safety. UNKNOWN sends/effects remain fenced. Admit launches/exposed invocations and label hidden-send coverage UNKNOWN; known hard physical-send limits require route-specific native/provider/transport enforcement.

SQLite retains attributable Job/Task/Attempt/invocation, exact Model/Provider/Route, admission/grant, usage, timing, failures, recovery lineage, settlement and acceptance. Keep input/output ACTUAL/ESTIMATED/UNKNOWN separate; never erase failed costs. Do not reconstruct native transcripts or journal every Tool effect. Initial sourced documentary assessment and existing accepted evidence are valid inputs under unchanged v1.0 formulas; missing empirical evidence stays UNKNOWN/INDETERMINATE. Later review is explicit/on-demand, with no automatic scoring, promotion or activation; shadow mode is not a prerequisite.

Only explicit `/advanced-router-orc` checks the external plugin/tool dependency; absence is a clear prerequisite diagnostic, not a substitute implementation or global Host gate. Ordinary inference is unchanged.

# Open Decisions, State Policies, and Numeric Parameters

This document distinguishes settled ownership from remaining state-policy details. Native execution controls are not open Router design decisions; no production retry/timeout/quota numbers are invented here.

## 1. Four independent state domains

Job, Task, Attempt, and Reservation must have separately defined state machines. Grant and Provider/Route availability are additional state domains. Do not collapse Attempt UNKNOWN into Task state or Reservation state.

The following labels are **candidate state names for design discussion only**. They are not current-code facts or approved enums.

### Job — candidate states

`CREATED`, `ASSESSING`, `PLANNING`, `READY`, `RUNNING`, `COMPLETED`, `PARTIAL`, `FAILED`, `CANCEL_REQUESTED`, `CANCELLED`, `NEEDS_RECONCILIATION`.

### Task — candidate states

`PENDING`, `READY`, `RUNNING`, `ACCEPTED`, `REJECTED`, `BLOCKED`, `FAILED`, `CANCEL_REQUESTED`, `CANCELLED`, `NEEDS_RECONCILIATION`, `DELIVERED_UNVERIFIED`, `NEEDS_USER_REVIEW`.

### Attempt — candidate states

`CREATED`, `ELIGIBILITY_CHECKED`, `RESERVED`, `DISPATCHING`, `DISPATCHED`, `SUCCEEDED`, `FAILED`, `REJECTED`, `UNKNOWN_OUTCOME`, `CANCEL_REQUESTED`, `CANCELLED`, `SUPERSEDED`, `RECONCILED`.

### Reservation — candidate states

`REQUESTED`, `RESERVED`, `CONSUMED`, `RELEASED`, `UNKNOWN_OUTCOME`, `RECONCILIATION_REQUIRED`, `EXPIRED`.

Do not implement these exact states until current source state is reconciled and transitions are approved.

## 2. State transition contract required for each entity

For every transition document:

- source state and target state;
- triggering event;
- single authoritative owner;
- evidence/precondition;
- transactional/persistence boundary;
- idempotency behavior;
- whether the transition releases or holds each resource dimension;
- race behavior and late event handling;
- invalid transition behavior;
- trace/accounting side effects.

Tests must assert the final state and transition reason, not only an API return value.

## 3. UNKNOWN and reconciliation decisions

### Confirmed requirement

UNKNOWN is not SUCCESS, FAILED, zero usage, or unlimited capacity. A timeout after possible dispatch must not be blindly redispatched.

### Proposed split

- Task can reach `NEEDS_RECONCILIATION` to stop remaining indefinitely in active execution.
- Attempt/Reservation retain `UNKNOWN_OUTCOME` until evidence or an approved resource policy resolves them.
- A Task operationally closing does not imply external execution or quota consumption has been resolved.

### Still open

- Which Provider evidence can reconcile a request and at what identity scope?
- What if no evidence ever arrives?
- How are concurrency slots, RPM windows, TPM, daily quota, and internal capacity treated differently?
- Can an administrative decision release a local hold while Provider consumption remains UNKNOWN?
- What audit record and authorization are required for manual reconciliation?
- How do late responses update usage without overwriting a newer accepted Task result?

A single generic Reservation TTL is not sufficient to answer all these questions. Expiry alone does not prove no dispatch or no Provider consumption.

## 4. Retry, deadline, queue and fairness parameters

The following are ownership/definition questions, not authorization to impose Router defaults. Hermes settings and actual limits already govern native execution:

| Parameter | Required definition |
|---|---|
| Native retry count / failure-class caps | Hermes-owned; retain attributable events, do not implement another loop |
| Qualified fallback scope | Exhaust qualified Specialists, then authorized session Main once; fresh admission each time |
| Explicit user resource constraints | Preserve supplied bounds without adding a Router Job-level attempt ceiling |
| Token accounting | Retain all attributable consumption; no Router generation-token ceiling or aggregate default |
| Queue observation interval | Re-evaluate capacity fairly; not an execution deadline or permission to stop native work |
| Explicit user deadline | Preserve through native settings where supported; no Router execution deadline |
| Retry-After/backoff | Native Hermes execution ownership; Router observes, not sleeps/resends |
| Cooldown and quota reset | Route/account/model bucket semantics |
| Reservation lease/reconciliation | Resource-specific hold/release rules |
| Retry vs new Task priority | Fairness/deadline/reserved capacity; avoid starvation |
| Sub-Agent depth/fan-out | Native Hermes/user settings; physical concurrency separately admitted by actual capacity |
| Context/iteration limits | Actual Model/Provider/protocol fit and native/user settings; no Router iteration default |

Do not insert arbitrary defaults into Production behavior to close a test gap.

## 5. Grant policy open decisions

Received final HTTP 500/503 is a failed, counted invocation, not sufficient evidence of native exhaustion. After definitive native exhaustion and independent settlement, preserve the Task Contract, exclude route/pool as required and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

Grant dimensions that need a clear Contract include run identity, mode, expiry, task class, invocation budget, allowed tools, and scope. The `consume_grant()` helper is reported to have passed a last-slot concurrent-count test but Task Class support was reported absent. Hook bypass and helper behavior must be tested separately.

## 6. Provider/Route state policy open decisions

Define meanings, allowed transitions, recovery, and selection behavior for:

- `HEALTHY` / available;
- `DISABLED`;
- `QUARANTINED`;
- `RATE_LIMITED`;
- `COOLDOWN`;
- `QUOTA_EXHAUSTED`;
- `UNAVAILABLE`;
- unknown/unreported state.

Some states are administrative/terminal until changed; others are temporary and reset after a time/window. Eligibility must not ignore an unavailable or quarantined route, but a temporary state must not be treated as permanently invalid.

## 7. Capability and task-class policy

Validate capability/task-class metadata for route matching against a canonical registry/schema, not a whitelist of user request types. Unknown metadata must not silently behave as a supported capability; preserve open-ended user intent and clarify or record unresolved classification where needed. Distinguish:

- invalid/unknown requested capability;
- known capability unsupported by a Route;
- capability evidence unknown for a Route;
- capability demonstrated by verified evidence.

Do not confuse “not known” with “unsupported,” and do not silently accept `NONSENSE` as a valid capability.

## 8. Acceptance policy

Acceptance must be derived from Task Contract. Candidate labels: `ACCEPTED`, `REJECTED`, `DELIVERED_UNVERIFIED`, `NEEDS_USER_REVIEW`, `BLOCKED`. Decide:

- which criteria are deterministic;
- which are human-reviewable;
- what self-review can and cannot establish;
- how optional versus required Tasks affect Job success;
- how aggregation failure behaves;
- what confidence/evidence is enough to claim acceptance.

Do not introduce an extra runtime LLM Judge by default.

## 9. Reporting retention and privacy

Detailed reports are on-demand or authorized-admin/configuration driven. Retain minimum sufficient structured metadata. Exact retention duration, role-based access, redaction, deletion, and treatment of prompts/tool payloads remain open. Canary secrets must not appear in logs, traces, or Sub-Agent context.


## Scoring

See [v1.0 guidance](06-model-provider-intelligence-and-scoring.md); calibration remains provisional.
