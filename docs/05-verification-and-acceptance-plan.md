[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> [Product definition](PRODUCT_DEFINITION.md), [contract](PRODUCT_CONTRACT.md) and [current status](PROJECT_STATUS.md) govern. This plan defines required verification, not a claim that the gates passed. Historical Phase 3/Desktop gates are preserved in Git at `3e112550873fe840bf3b88d550a7f165a9c8749f:docs/05-verification-and-acceptance-plan.md` and the [migration record](DOCUMENTATION_MIGRATION.md); they are not current acceptance instructions.

# Verification and Acceptance Plan

**Purpose:** prove integrated system behavior, not merely existence of classes, documents, or isolated passing tests.

## 1. Verification layers

### Unit tests

Validate functions and state transitions: capability validation, route-state filtering, contract validation/conversion, failure classification, Grant conditions/counters, Reservation transitions/capacity, Attempt identity, Acceptance, aggregation, and accounting.

### Integration tests

Validate actual component boundaries: Hook/Grant, Scheduler/route registry, Scheduler/Reservation, TaskRunner/Lifecycle/Adapter, Attempt/Trace, Acceptance/Aggregation, and Reporting/Accounting. Use Fake Adapters and isolated temporary DB/log paths.

### Execution-path E2E

Start from the closest actual application entry path established by source and operational evidence. Traverse real internal code through request intake, Task/Contract, Scheduler, resource admission, lifecycle, Adapter interface, acceptance, aggregation, trace, and final result. Replace only the Provider boundary with deterministic Fake Adapters. The fake must not bypass internal permissions, eligibility, reservation, Task lifecycle, or reporting.

### Production Adapter verification

Separately establish concrete Production Adapter implementations and verify request construction, authentication integration (without exposing credentials), response parsing, error/status mapping, timeout, streaming/tool support, quota/rate-limit mapping, and usage evidence. Any real Provider call requires separate explicit authorization and a bounded budget. No Provider probe is authorized by this document.

### Installed public CLI acceptance

Exercise the public native Windows Hermes CLI in CMD/PowerShell and its installed Host path. Observe actual explicit Skill/tool invocation, native child activation when justified, session-bound Main, route/contract binding, permission propagation, accepted result return and caller delivery. A pasted prompt, help/version check or direct Python harness is not proof. Desktop, Docker and WSL are not required.

## 2. Mandatory verification categories

1. TLA+ / Formal verification.
2. Property-Based testing.
3. End-to-End testing.
4. Integration testing.
5. Unit testing.
6. Type checking.
7. Linting.
8. Build verification.
9. Performance evaluation as an additional required dimension.

These categories complement each other. TLA+ does not prove SQLite transaction behavior; Unit tests do not prove app wiring; Fake E2E does not prove the Production Adapter; public CLI testing does not replace deterministic automation.

## 3. Formal verification requirements

For each TLA+ model:

- classify state invariants, action properties, temporal properties, and assumptions separately;
- do not label an Action as a State Invariant;
- execute TLC for each property intended to be checked, including type correctness where applicable;
- report bounds, constants, fairness/symmetry assumptions and limitations;
- map each formal property to implementation tests or explain the gap;
- preserve raw TLC output, version, command line and hashes;
- never overstate a model result as proof of unmodeled SQLite, cross-process, network, or Provider behavior.

Previously reported weaknesses include unconditional capability/mode predicates, limited capacity bounds, missing explicit no-fallback terminal outcome, and UNKNOWN capacity semantics. Recheck current models; do not assume they are resolved.

## 4. Property-based properties

At minimum, derive properties for:

- ineligible Routes are never dispatched;
- invalid capability/task-class identifiers are rejected or explicitly handled;
- fallback preserves Task Contract and acceptance criteria;
- candidate order cannot change hard eligibility;
- Attempt IDs are unique and correctly trace-linked;
- invalid Job/Task/Attempt/Reservation transitions are rejected;
- Reservation/Grant capacity is never oversubscribed under concurrency;
- UNKNOWN is not converted to SUCCESS/FAILED or zero without evidence;
- ambiguous Attempts are not blindly redispatched;
- Hermes owns retries/timeouts/backoff; explicit user limits and real Provider/Model/protocol limits apply without invented Router execution, token or iteration defaults;
- each terminal/paused Task has coherent Attempt history;
- aggregation does not fabricate required output;
- safe parallel admission respects dependency, conflict, isolation and capacity;
- simple requests execute directly on session Main with no Worker or extra classifier;
- shared quota buckets are not double-counted as independent capacity.

## 5. Critical concurrency and persistence tests

Use synchronization barriers, multiple processes where appropriate, isolated temporary SQLite DBs, and deterministic state fixtures to test:

- two requests competing for the final Reservation slot;
- concurrent Grant consumption for the final invocation;
- Grant checks on the actual Hook path, not just helper function;
- idempotent Reservation creation;
- invalid/concurrent state transitions;
- UNKNOWN Reservation after nominal TTL expiry;
- capacity across RESERVED/UNKNOWN/CONSUMED/RELEASED and reconciliation states;
- simultaneous reconciliation attempts;
- DB lock and process crash/restart at each dispatch/persistence boundary;
- shared Provider/account RPM/TPM/concurrency across different Models;
- parallel dispatch under capacity=1 and RPM=1.

Assert both return decisions and persisted final state. A successful `UPDATE` alone does not prove the whole operation is atomic. A helper concurrency test does not prove a Hook calls that helper.

## 6. Failure and Contract matrix

Every failure class must define Task/Attempt state, retry/fallback decision, Grant/Reservation effect, evidence, and final report:

- 429 / RPM and Retry-After;
- TPM/Provider quota exhausted;
- daily/monthly quota exhausted and reset;
- Provider unavailable / cooldown / quarantine;
- network failure before send;
- timeout before possible send;
- timeout after possible send (UNKNOWN);
- malformed response / empty stream / interrupted stream;
- tool failure;
- context overflow;
- acceptance rejection;
- invalid or unknown capability;
- no eligible fallback;
- all eligible routes exhausted;
- cancellation during planning, queueing, dispatch, and Agentic work;
- crash before send, after send, after response, and before persistence.

Transport failure, tool failure, execution failure, and acceptance rejection are distinct.

## 7. Decomposition, parallel, and resource verification

Prove:

- simple request stays one Task and executes directly on session Main, without a Worker or extra classifier;
- one Task can run Agentic without decomposition;
- multiple Tasks exist only for substantive independent/dependency/lifecycle reasons;
- DAG cycles are rejected;
- dependencies are honored;
- shared read-only immutable snapshots are safe where other conditions permit;
- live read/write and write/write conflicts block parallel unless isolation is enforced;
- declared scopes are not treated as enforced isolation;
- unknown safety does not result in parallel dispatch;
- logical parallel plan is distinct from physical dispatch concurrency;
- Provider/account RPM, TPM, quota and concurrency are enforced at correct scope;
- if no safe sequential order exists, isolate/reconcile/block rather than invent an order.

## 8. Trace and accounting verification

Trace-link Job, Task, Attempt, invocation, coordinator, Model, Provider, Route, Reservation, Grant and parent/child delegation identities where available. Validate:

- every dispatch attempt has a traceable identity;
- failed and ambiguous attempts remain visible;
- fallback links to prior Attempts and the original Task;
- late response from a superseded Attempt cannot overwrite accepted output, but valid late usage evidence can update accounting;
- Provider usage is never inferred from a Reservation;
- estimated usage remains ESTIMATED and missing usage remains UNKNOWN;
- parallel elapsed time follows critical path;
- total tokens include all model calls/repeated context/Sub-Agent/retry/fallback/coordination/aggregation without double counting.

## 9. Test quality, false positives, and inventory

A high test count does not demonstrate correctness. Each critical test must:

1. use a valid registered Model/Route and all unrelated prerequisites;
2. reach the code path under test;
3. assert the expected decision **and its reason**;
4. verify persisted state/counters and side effects;
5. fail if the target enforcement is removed.

A blocked result caused by a missing Model/Registry fixture is not evidence that Grant blocked a call. A test that passes after the target guard is removed is a false positive and must be repaired.

Maintain a canonical Test Inventory with stable ID, scenario ID, file/function, category, principles, component, fixtures, expected state/reason, evidence and latest run. Reconcile unique functions, parametrized cases and subtests arithmetically. Map every confirmed P0/P1 finding to a regression test.

Use statuses `PASS`, `FAIL`, `BLOCKED`, and `NOT RUN`; do not mark unimplemented functionality as a failing executable test.

## 10. Performance evaluation

Measure under equivalent conditions:

- time to accepted result;
- request intake/decomposition overhead;
- queue and reservation wait;
- route/provider latency;
- Agentic tool-loop and Sub-Agent time;
- retries/fallback/reconciliation overhead;
- parent coordination/aggregation overhead;
- total tokens and model calls across all attempts;
- acceptance/success rate per scenario;
- resource occupancy and Provider quota use where actual evidence exists.

For parallel work, elapsed time follows the critical path while total resource consumption sums work across branches. Do not optimize speed by selecting an ineligible route or weakening acceptance.

## 11. Test environments and safety

- Use the canonical checkout `X:/hermes-router-orchestrator` only. Keep isolated test DB/log/staging artifacts beneath it; do not create or resume external checkouts or worktrees.
- Never test Hook against live `E:\hermes`, original `router.db`, production Shadow Log, credentials, or services.
- The test Hook may accept explicitly configured test paths; production defaults must remain unchanged.
- Use Fake Adapters for deterministic Provider errors and resource behavior.
- Never call CLIProxyAPI Management API or inspect Usage Queue.
- No live Provider calls, quota probes, or restarts without explicit authorization and a defined budget.
- Canary secrets in security tests must be synthetic and must not appear in logs/traces.

## 12. Current release acceptance and evidence limits

Required acceptance covers direct simple Main, justified decomposition, shared task-qualified Scheduler selection across ONE_SHOT/AGENTIC/HYBRID, 1-RPM compatible ONE_SHOT, >=5 effective-RPM AGENTIC capability/admission, safe dependencies/parallelism, capacity queue/wait, continuations, native retries, qualified fallback, authorized Main-last once, UNKNOWN no-replay, SQLite history/restart reporting and permissions. Preserve the exact Task Contract and previous costs across Attempts.

Test transport recovery separately from semantic rejection. Transport fallback requires definitive native failure/exhaustion and independently safe whole-attempt settlement. Independently verified Task/Attempt-bound content rejection with safely settled effects may fall back without transport exhaustion; exclude only the producing Route, retain healthy pool siblings and preserve prior exclusions. UNVERIFIED acceptance, native terminal status alone or UNKNOWN settlement must not authorize another launch. A received final 500/503 counts as failed exposure, not proof that native recovery is exhausted.

Router observation timeout, elapsed time, cancellation and TTL are not failure, termination, settlement, capacity release or replay certificates. Admit launches/exposed invocations and document hidden-send coverage honestly; Routes with known hard physical-send limits require an enforcing native/provider/transport path. Do not demand reconstruction of native transcripts or forced-crash native conversation resumption.

Initial sourced documentary assessment and existing evidence are valid inputs; shadow mode, continuous rescoring and full empirical calibration are not initial gates. Preserve the frozen scoring mathematics and exact 15 principles. Test runtime evidence collection separately from explicit on-demand assessment; no automatic promotion or extra reporting-model calls.

The connected public native implementation remains a single AGENTIC Task, without an established authoritative production settlement/exhaustion producer. Component recovery tests do not establish public qualified fallback or ONE_SHOT/HYBRID acceptance. Complete required deterministic/formal/property/integration/type/lint/build/performance gates and the installed public CLI workflow before claiming Product Complete. Missing implementation is not a Provider limitation. Live-provider availability/qualification and production activation are separate verdicts; unavailable live access cannot become a fabricated PASS. **Product Complete remains NO; 98% is NOT_ESTABLISHED**, not inferred from test totals.
