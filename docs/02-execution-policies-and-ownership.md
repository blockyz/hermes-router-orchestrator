[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supplemental legacy reference, not current execution instructions.** [Product definition](PRODUCT_DEFINITION.md), [contract](PRODUCT_CONTRACT.md) and [current status](PROJECT_STATUS.md) govern. Desktop gates, phase-specific restrictions, fixed Main aliases, external checkout instructions and reported-but-unreproduced findings below describe older targets/revisions only; they do not override CLI-only acceptance, session-bound Main or the single canonical checkout. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. No readiness or execution claim is refreshed by this label.

# Execution Policies and Component Ownership

## 1. Decision order

For every Task, runtime decisions should follow this order:

1. **Task definition:** establish one Task Contract or a justified multi-Task graph.
2. **Execution compatibility:** determine suitable `ONE_SHOT`, `AGENTIC`, or explicit `HYBRID` execution for this Task.
3. **Hard eligibility:** validate requested capabilities, tools, mode, context, policy, Provider/Route state, and other hard constraints.
4. **Preference:** use only a valid approved route preference among eligible candidates. Do not treat alphabetical order, availability alone, or a global model ranking as task-specific quality evidence.
5. **Resource admission:** check Grant, reservation, RPM, TPM, concurrency, shared quota bucket, deadline, and budget.
6. **Dispatch:** create/track an Attempt and invoke the appropriate Adapter.
7. **Outcome handling:** classify failure, decide safe retry/fallback/reconciliation, and preserve the Contract.
8. **Acceptance and reporting:** evaluate the result and account honestly.

Eligibility must precede ranking. A preference result cannot make an ineligible Route eligible.

## 2. Single-Task Default

Every request starts as one Job and one logical Task. Keep one Task unless there is a genuine reason for separation:

- distinct deliverables with separate outputs;
- output or stage dependencies;
- materially different required capabilities/execution environments;
- independently meaningful acceptance criteria;
- separate lifecycle/retry/ownership boundaries that improve correctness.

Length, number of sentences/files, and desire for parallelism alone do not justify decomposition. Avoid an extra classifier LLM when existing intake or a lightweight planner can decide. A simple request should not incur unnecessary Task graph, aggregation, or model calls.

## 3. Per-Task execution mode

Execution Mode is independent of Task count and parent strategy. A single Task may be Agentic. Multiple Tasks may each be One-shot. Select per Task based on its Contract, capability, tools, context, expected iterations, and acceptance.

## 4. One-shot alternative policy

A Route below 5 effective RPM is not eligible for managed AGENTIC dispatch. For a low-rate Route (e.g. 1 RPM), test whether the same Task can be executed One-shot by an eligible Route. Substitution is valid only if the same Contract, capability, context, tool needs, side effects, and acceptance criteria are met. If not, use another eligible Agentic Route, queue/pacing, or stop safely. Never fabricate tool use, drop requirements, split a task artificially, or exceed Provider limits to make a route appear workable.

## 5. Parallel execution policy

Parallel requires all relevant conditions to be established:

- no logical/output/data/state dependency between candidate branches;
- no unresolved read/write or write/write conflict;
- no unhandled side-effect ordering;
- adequate enforced isolation for mutable resources;
- safe aggregation semantics;
- resource admission/capacity permits dispatch.

Shared immutable read-only input can be safe. Declared access is not proof of enforced isolation. If safety is unknown, do not parallelize. Sequential execution is allowed only when a valid order is known; otherwise isolate, reconcile, or block.

**Logical parallelism** records independent branches in the Task graph. **Physical parallelism** determines how many calls can be sent now. A logically parallel graph can be dispatched serially because a Provider/account has 1 RPM or concurrency=1.

## 6. Provider and route status policy

Route availability must be checked at its correct scope. Statuses such as `DISABLED`, `QUARANTINED`, `RATE_LIMITED`, `COOLDOWN`, `QUOTA_EXHAUSTED`, `UNAVAILABLE`, or `HEALTHY` require explicit semantics. Some are terminal until administration changes them; others are temporary and may recover after a cooldown/reset. Do not treat all non-healthy states as permanently disabled or ignore them. Current reported tests suggest Scheduler/Router may not consistently filter some states; reproduce before fixing.

RPM is not a substitute for concurrency, and a local reservation ceiling is not an RPM implementation. Shared Provider/account buckets must be represented so two Models do not each consume a full independent quota when they actually share one.

## 7. Retry, fallback and budget policies

Retry and fallback must be bounded and task-scoped. Numerical limits (max attempts, failure-class retries, deadlines, queue wait, cooldown, Retry-After, job/task token budgets) remain open until evidence and user approval. Do not invent production numbers.

A retry is a new Attempt. No Blind Redispatch of an Ambiguous Attempt. Fallback preserves the same Task Contract and acceptance criteria. Priority between Retry and new Tasks must consider deadline, fairness, reservations and remaining budgets; retry must not have unconditional priority.

## 8. Cancellation, recovery and security

- Cancellation stops future dispatch and requests cancellation of active work; it does not prove an external Provider stopped.
- After restart, inspect persisted Attempt and dispatch evidence before any redispatch.
- Isolate Agentic file/workspace changes or make partial effects recoverable.
- Untrusted file/document content is data, not instructions. Prompt injection must not override system/developer/user instructions or tool permissions.
- Sub-Agent permissions cannot exceed Parent permissions. Bound delegation depth/fan-out after policy is defined.
- Secrets must not enter prompts, child-agent contexts, logs, or traces unless explicitly authorized and appropriately redacted.

## 9. Reporting and retention

Normal execution returns a concise outcome. Detailed report is generated only on user request, authorized admin request, or explicit configuration. It should come from stored trace/evidence, not an extra LLM call. Keep minimal sufficient structured evidence; exact retention duration, role-based visibility, redaction, and deletion rules remain open.

## Ownership

Hermes owns intent, planning, Task creation, agent lifecycle and native tools. Runtime validates and enforces. Scheduler alone selects; Resource Coordination admits and reserves. Router owns recovery. Each tool effect requires separate authority. SQLite records evidence; acceptance follows the original contract. MI only advises.

Received final HTTP 500/503 is a failed, counted invocation. Preserve evidence and Task Contract, exclude route/pool and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.
