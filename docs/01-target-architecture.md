[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supporting design reference, not implementation acceptance.** [Product definition](PRODUCT_DEFINITION.md) and [contract](PRODUCT_CONTRACT.md) govern; [current status](PROJECT_STATUS.md) records verified implementation. Historical findings below remain explicitly historical. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. Acceptance is native Windows Hermes CLI in CMD/PowerShell, not Desktop.

## Settled flow and ownership

The current session Main completes simple requests directly, without a Worker or extra classification/aggregation call. Complex work is decomposed only for justified deliverables, dependencies, capabilities or acceptance boundaries. Select ONE_SHOT/AGENTIC/HYBRID per Task from the prepared exact Model/Provider/Route inventory; Scheduler applies task-qualified eligibility before approved scoped preference. AGENTIC needs >=5 effective RPM plus capability evidence; roughly 1 RPM may serve compatible ONE_SHOT work. Logical parallelism remains separate from physical capacity and queueing.

Hermes alone owns execution timeouts, native retries, Retry-After/backoff, connection/stream recovery, tools, workspace/permission decisions and termination; native retries do not depend on Router fallback consent. Router has no independent retry engine, request-type whitelist, generation-token ceiling, iteration/deadline defaults or workspace/permission system. Native safety, explicit user settings and real Provider/Model/protocol limits still apply. Admission estimates are not generation limits.

Definitively failed/exhausted native execution, or trusted content rejection of a settled result, may enter qualified Scheduler fallback under the unchanged Task Contract. Content rejection does not require transport retry exhaustion and excludes its producing Route, not a healthy shared pool. Exclude failed routes/pools as required; session Main is last, explicitly authorized, freshly admitted and non-recursive. Observation timeout, disconnect, elapsed time or native terminal status alone cannot establish exhaustion, settlement, release or replay safety. UNKNOWN sends/effects remain fenced. Admit launches/exposed invocations and label hidden-send coverage UNKNOWN; known hard physical-send limits require route-specific native/provider/transport enforcement.

SQLite retains attributable Job/Task/Attempt/invocation, exact Model/Provider/Route, admission/grant, usage, timing, failures, recovery lineage, settlement and acceptance. Keep input/output ACTUAL/ESTIMATED/UNKNOWN separate; never erase failed costs. Do not reconstruct native transcripts or journal every Tool effect. Initial sourced documentary assessment and existing accepted evidence are valid inputs under unchanged v1.0 formulas; missing empirical evidence stays UNKNOWN/INDETERMINATE. Later review is explicit/on-demand, with no automatic scoring, promotion or activation; shadow mode is not a prerequisite.

Only explicit `/advanced-router-orc` checks the external plugin/tool dependency; absence is a clear prerequisite diagnostic, not a substitute implementation or global Host gate. Ordinary inference is unchanged.

# Hermes Router & Orchestrator — Detailed Target Architecture

## 1. Core domain entities

- **Job:** the user's overall request and its final outcome.
- **Task:** one bounded unit of work with a canonical Task Contract and its own acceptance outcome.
- **Attempt:** one execution attempt for a Task. A Task may have several Attempts; each has its own identity, Route, timing, state, and evidence.
- **Route:** a specific Model + Provider + serving/configuration + adapter realization.
- **Reservation:** an internal claim on a controlled resource. It is not evidence of external dispatch or Provider consumption.
- **Grant:** an authorization/capacity entitlement for a defined scope; it must be enforced on the actual protected dispatch path.
- **Execution Mode:** `ONE_SHOT`, `AGENTIC`, or `HYBRID` for an individual Task.
- **Parent Strategy:** `SINGLE`, `SEQUENTIAL`, `PARALLEL`, or `HYBRID` for coordinating Tasks.

## 2. Request assessment and task decomposition

Every incoming request starts as one Job and is initially treated as one logical Task. Decomposition is not the default. Decompose only when a real reason exists, such as distinct deliverables, output dependencies, materially different capabilities or execution environments, independent acceptance criteria, or separate retry/ownership boundaries that improve correctness.

Not sufficient by itself: prompt length, number of sentences, number of files, a desire to parallelize, or a desire to evade Provider limits.

Request assessment should avoid an extra LLM classification call when a lightweight decision can be made from the existing intake/plan. If the request is ambiguous and an incorrect decomposition would materially change execution, clarify or use the smallest safe plan. A single Task may still be Agentic.

## 3. Canonical Task Contract

The runtime must converge on one canonical validated Contract across Planner, Scheduler, TaskRunner, Adapter, and Acceptance boundaries. Candidate fields include:

- Job ID and Task ID;
- objective, scope, and immutable requirements;
- task class and required capabilities;
- acceptance criteria and required quality level;
- inputs/context references and expected outputs;
- allowed tools, side effects, and permission scope;
- compatible Execution Modes;
- dependencies and resource-access profile;
- deadline/latency constraints when supplied;
- token/resource constraints only when explicitly supplied or required by actual native/provider limits;
- cancellation and reconciliation semantics where applicable.

These are target-contract fields, not proof that all currently exist. Conversion code must not silently drop critical requirements. Contract equality across fallback should be tested at the semantic level, including acceptance criteria and allowed side effects.

## 4. Task-specific route selection

A simple self-contained request stays with the session Main directly. Each delegated Task gets a route appropriate to its own Contract. Do not simply choose the globally strongest model, first available model, cheapest route, largest quota, or previously selected route.

The decision sequence is:

1. Derive required capability, task class, context, tools, execution mode, constraints, and acceptance requirements from the Task Contract.
2. Validate capability/profile metadata for route matching; retain unknown evidence explicitly. A registry taxonomy is not a whitelist of permitted user requests.
3. Apply hard eligibility: capability evidence, tool/mode support, context/output fit, policy/permission, current Provider/Route state, and other hard constraints.
4. Exclude ineligible candidates before any preference/ranking step.
5. Apply only an approved preference policy among eligible candidates under the frozen v1.0 scoring authority linked from PRODUCT_DEFINITION.md. Historical phase labels do not authorize new formulas. If reliable preference evidence is absent, preserve that uncertainty and use only an explicitly approved baseline.
6. Apply live resource admission at the correct Provider/Model/Route/Account/shared-bucket scope.
7. Dispatch only after permission, Grant, reservation, and lifecycle preconditions pass.

Model capability, Provider behavior, Route realization, Model quality, Route reliability, and Adapter/execution reliability are distinct. A Model through two Providers can have different operational performance.

## 5. Execution Mode selection

### ONE_SHOT

Appropriate when the bounded Task can satisfy the same Contract in one model request with enough context/output capacity, required capabilities, and no missing tools or intermediate observations.

### AGENTIC

Appropriate when the Task needs repository exploration, tools, multi-step edits, execution feedback, debugging, iteration, or intermediate observations that affect the next step.

### HYBRID

A deliberately specified composition of one-shot and agentic stages. It is not a synonym for “complex.” The plan must identify each stage and its acceptance/dependency relationship.

Execution Mode is selected per Task, not once for the entire Job.

## 6. Provider limits and 1-RPM routes

A Route with 1 RPM is ineligible for managed AGENTIC dispatch under the current >=5 effective-RPM floor. It may qualify for ONE_SHOT only if the unchanged Task Contract can be met. The system must understand the required call pattern before dispatch and compare valid alternatives.

One-shot substitution is valid only if:

- the same Task Contract can be met;
- capability, context, and output limits are adequate;
- the Task does not require tools/iteration that One-shot lacks;
- the same acceptance requirements remain;
- no mandatory verification or side effect is skipped;
- expected completion time and total cost are acceptable.

Otherwise choose another eligible Agentic Route, queue/pace within actual provider limits, or stop safely. Do not violate rate limits. Do not artificially decompose a task to evade RPM. Decomposition is permitted only when the semantics genuinely contain separate work units and the overall acceptance contract remains intact.

## 7. Parent orchestration and dependency graph

- `SINGLE`: one Task; no multi-Task orchestration overhead.
- `SEQUENTIAL`: multiple Tasks with a known required order.
- `PARALLEL`: independent Tasks are eligible for concurrent execution after safety assessment.
- `HYBRID`: a graph containing ordered stages and safe parallel branches.

Dependencies include logical, data, output, state, resource, and side-effect ordering. A shared immutable read-only snapshot is not automatically a conflict. Two writes to the same mutable file/schema/database usually conflict unless enforceable isolation or transactional semantics make the execution safe.

## 8. Parallel safety versus execution admission

These are different decisions:

**Parallel Safety:** Are Tasks independent and adequately isolated?

**Execution Admission:** Can available Provider, account, token, tool, workspace, and other capacity admit the work now?

A DAG may remain logically parallel while a shared 1-RPM Provider serializes physical dispatch. Do not rewrite logical dependencies just because resources are currently constrained.

A TaskExecutionProfile may declare `reads`, `writes`, `produces`, `consumes`, `shared_resources`, `exclusive_resources`, `side_effect_level`, and `isolation_level`. However:

- Declared access is only a claim by the planner/Task.
- Verified access is supported by inspection/runtime evidence.
- Enforced isolation is a technical control that restricts actual access.

A declaration alone does not prove isolation. Unknown parallel safety means no parallel dispatch. Use sequential execution only if a valid ordering is known; otherwise isolate, reconcile, or block.

## 9. Capacity and quota scopes

Limits can exist at multiple scopes and may be shared:

- Provider/account-level RPM, TPM, daily/monthly quota;
- Model-level limits;
- Route/endpoint-level limits;
- shared quota buckets across several models;
- per-route or per-account concurrency;
- local internal reservation ceilings;
- tool/workspace/database exclusive capacity.

Do not assume each Model has an independent quota if multiple Models share one Provider/account bucket. Do not confuse a local fixed active-reservation ceiling with RPM enforcement. An earlier historical audit said RPM was not implemented and that a fixed reservation ceiling was observed; this remains a reported finding requiring reproduction, not a source-verified fact in this reference.

## 10. Grant and Reservation enforcement

Every protected dispatch path must use the authoritative Grant policy and valid Reservation/resource admission. Grant checks should cover the intended run, execution mode, expiry, task class, and invocation capacity. The actual call path must enforce consumption; merely defining `consume_grant()` is insufficient.

The reported helper `consume_grant()` passed a 100-round test with 8 concurrent processes competing for one final slot (exactly one accepted per round). This supports atomic capacity counting in that tested scenario, but its current scope, Task Class handling, transaction details, and actual Hook invocation still need verification. The Hook's alternate direct-update path was separately reported as uncommitted/non-atomic and bypassing the helper.

A Reservation is an internal claim. It does not prove Provider receipt, execution, or token consumption. Reservation state, dispatch evidence, Provider usage, and accounting must remain separate.

## 11. Task/Attempt lifecycle, failure, retry and fallback

Received final HTTP 500/503 is a failed, counted invocation, not proof that native retries are exhausted. Hermes completes its native retry policy first. Only after definitive native failure/exhaustion and independent settlement does Router preserve the Contract, exclude route/pool as required and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

Failure classes include rate limit, quota exhausted, Provider unavailable, network before send, timeout before dispatch, timeout after possible dispatch, malformed response, tool failure, acceptance rejection, capability mismatch, context overflow, and no eligible fallback.

Retry/fallback decisions must consider:

- failure classification and whether it is transient;
- whether dispatch may have occurred;
- idempotency and duplicate side effects;
- Task Contract compatibility;
- remaining eligible routes;
- route/provider/account cooldown and quota reset;
- reservation/grant status and current capacity;
- Task/Job deadline and budget;
- retry policy and fairness.

Each observed native retry retains its own attributable invocation/event identity within its Task/Attempt lineage; it does not authorize a Router resend. A cross-route fallback creates a new Attempt. An ambiguous Attempt must not be blindly redispatched. External at-most-once behavior can only be claimed when Provider idempotency or another reliable external mechanism supports it.

If no safe fallback exists, report an explicit blocked/reconciliation state. Monitoring interruption must not force native termination or release unresolved reservations.

## 12. UNKNOWN and reconciliation

Separate Task lifecycle from resource lifecycle. A Task can move to `NEEDS_RECONCILIATION` or another approved terminal-operational state while the associated Attempt/Reservation remains `UNKNOWN_OUTCOME` and still holds or conservatively accounts for resources as required.

No local TTL alone proves that a Provider did not receive or execute a request. However, retaining unknown resources forever also creates a liveness problem. Reconciliation must distinguish concurrency, RPM windows, TPM, and daily quota because their safe release rules differ. Use authoritative Provider evidence when available; otherwise preserve uncertainty, apply an approved bounded conservative resource policy, or require administrative resolution. Do not turn a resource release decision into a claim of zero Provider consumption.

## 13. Acceptance and aggregation

Acceptance is Contract-driven, not “HTTP 200” or non-empty output. Candidate result labels for policy design:

- `ACCEPTED` — required criteria were demonstrated.
- `REJECTED` — required criteria failed.
- `DELIVERED_UNVERIFIED` — output exists but available evidence cannot verify all required quality criteria.
- `NEEDS_USER_REVIEW` — explicit human review is needed.
- `BLOCKED` — execution could not complete safely.

These labels are proposed and require approval before implementation. For a Job, define required/optional Task semantics, dependency failure propagation, partial success, conflict resolution, aggregation failure, and final status. Do not invent missing required outputs or claim overall success when required work remains unresolved.

## 14. Cancellation and recovery

Cancellation is a request to stop future work; it does not prove in-flight Provider execution stopped. A cancelled Job must stop new dispatch, signal active Agents/Tasks where possible, reconcile in-flight Attempts, and preserve evidence. Crash/restart recovery must distinguish pre-send, post-send ambiguous, and post-result/pre-persist states. Do not automatically redispatch an ambiguous Attempt after restart.

Agentic changes should be isolated or otherwise recoverable. A fallback must know whether the prior Attempt made partial file/workspace changes. Use native Hermes authorization and approved recoverability controls where justified; Router must not create a parallel workspace/permission system or require a new worktree. Do not assume a new Agent starts from a clean state.

## 15. Trace, accounting and reporting

Keep traceable identifiers where available: Job, Task, Attempt, invocation, coordinator, Route/Model/Provider, Reservation, Grant, and Parent/Child delegation. Capture decision reason, status transitions, failure classification, retry/fallback links, Acceptance, duration, and token evidence.

Accounting categories:

- `ACTUAL`: supported by authoritative usage evidence.
- `ESTIMATED`: calculated/estimated and explicitly labeled.
- `UNKNOWN`: unavailable or ambiguous; never converted to zero.

Parallel Job wall-clock duration follows the critical path, not the sum of each Task duration. Total tokens include all calls and repeated context across all branches, without double counting. Keep detailed reports on-demand/admin-configured; no extra model call just to produce reports. Retain minimum sufficient metadata and follow approved access/redaction/retention policies.
