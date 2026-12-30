[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supplemental legacy reference, not current execution instructions.** [Product definition](PRODUCT_DEFINITION.md), [contract](PRODUCT_CONTRACT.md) and [current status](PROJECT_STATUS.md) govern. Desktop gates, phase-specific restrictions, fixed Main aliases, external checkout instructions and reported-but-unreproduced findings below describe older targets/revisions only; they do not override CLI-only acceptance, session-bound Main or the single canonical checkout. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. No readiness or execution claim is refreshed by this label.

# Open Decisions, State Policies, and Numeric Parameters

This document distinguishes target requirements from policy decisions that remain open. It deliberately does not invent production retry/timeout/quota numbers.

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

All numeric production values remain open pending evidence and user approval:

| Parameter | Required definition |
|---|---|
| Maximum Attempts per Task | Bound total execution attempts |
| Retry cap per failure class | Differentiate rate limit, unavailable, network, tool, acceptance errors |
| Job-level Attempt budget | Prevent multi-Task retry explosion |
| Job/Task Token budget | Bound total token consumption including failed attempts and Sub-Agents |
| Queue wait budget | Maximum wait before re-evaluate/stop |
| Task/Job deadline | Required by user/system, with explicit priority handling |
| Retry-After policy | Honor Provider-advertised delay and local pacing |
| Cooldown and quota reset | Route/account/model bucket semantics |
| Reservation lease/reconciliation | Resource-specific hold/release rules |
| Retry vs new Task priority | Fairness/deadline/reserved capacity; avoid starvation |
| Sub-Agent depth/fan-out | Limit recursive delegation and concurrency |
| Context/iteration budget | Bound Agentic loops without silently dropping Contract constraints |

Do not insert arbitrary defaults into Production behavior to close a test gap.

## 5. Grant policy open decisions

Received final HTTP 500/503 is a failed, counted invocation. Preserve evidence and Task Contract, exclude route/pool and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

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

Validate capability/task-class identifiers against a canonical registry/schema. Unknown input must not silently behave as a supported capability. Distinguish:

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
