# Hermes Router & Orchestrator — Product Definition

**Status:** Normative product target
**Primary user interface:** Native Windows Hermes CLI (CMD / PowerShell) only. Not Hermes Desktop; Docker and WSL are not required or acceptance prerequisites.
**Canonical source checkout:** `X:\hermes-router-orchestrator`
**Publication branch:** `master`

## Permanent owner vision and technical responsibility

The owner supplies a natural-language request in the normal Hermes session. They do not author Task contracts/JSON plans, choose individual models or adapters, manage retries/fallbacks/subagents/dependencies, aggregate intermediate results or inspect internals. Existing Main intelligence and Skills own intent/planning; deterministic existing Scheduler qualification/scoring owns route assignment. The explicit Skill remains the opt-in boundary; this does not authorize global interception or normal-profile changes. Interface flags or fixture schemas are implementation details, not owner obligations.

The assistant is the continuing autonomous technical lead across sessions, context/model changes and interruptions. The owner owns the destination and fundamental requirements; the lead chooses and validates reversible internal approaches, keeps concise repository continuity, and resumes the highest-value unfinished outcome. `AGENTS.md` defines startup/handoff and approval boundaries, `note.md` the next safe action, and `PRODUCT_COMPLETION_BACKLOG.md` the E2E-01–E2E-12 acceptance matrix. No management framework, recurring background work or personality/profile changes are implied. Controlled experiments and source-only adapters are routine engineering; installed Hermes core/profile changes, live/cost expansion, destructive effects, weakened safety and changed scoring/requirements need explicit permission.

**Current Main-last requirement:** after eligible specialists are exhausted, safely return responsibility and unfinished work to the **actual original Main session** when permitted. Spawning a child with the same model is not this handback. This supersedes historical descriptions that present final `main_worker` child execution as the complete public requirement. Preserve those component APIs for compatibility until the public handback path is verified; do not silently grant execution/replay permission.

Acceptance covers genuine ONE_SHOT, native AGENTIC with required tools, HYBRID accepted dependencies, safe specialist recovery, attributable history, capacity-respecting parallel/queue behavior, installation, development continuity and an ordinary real-world request without manual orchestration. Missing telemetry is not permission to fabricate data and is not by itself a reason to block otherwise safe execution. MVP is an intermediate milestone, not removal of remaining capabilities.

## Governing owner flow — 2027-01-01

The product flow and objective govern architecture and supporting policies, not the reverse:

1. The current session Main executes simple requests directly, without a Worker or extra classification call.
2. For genuinely complex work, Main decomposes only where justified and selects ONE_SHOT, AGENTIC or HYBRID per Task/stage. Main is a session assignment, never an execution mode.
3. The shared Scheduler assigns the best task-qualified available Route from the prepared inventory, under applicable evidence, preference and real Provider/Model/account limits.
4. Hermes owns native retries, timeouts, recovery, tools and permissions. Router adds no execution timeout, token ceiling, iteration cap or competing retry engine. ONE_SHOT means no autonomous agent loop, not one physical attempt: native retries and qualified cross-route fallback do not change its mode.
5. After definitive native failure/exhaustion, or independently verified content rejection with safe settled effects, Scheduler considers the next qualified Route for that same Task. Content rejection does not require transport retry exhaustion or establish pool exhaustion. After Specialist exhaustion, the pinned session Main is the final compatible candidate, once, with trusted authorization and fresh admission. Never replay uncertain sends/effects.
6. SQLite retains attributable Tasks, modes, routes, attempts, retries, fallback lineage, work/acceptance, durations and input/output usage (ACTUAL/ESTIMATED/UNKNOWN), including failures and unresolved outcomes. Reports do not require extra model calls.
7. Initial inventory assessment uses sourced Provider/Model documentation and the existing scoring contract; missing evidence remains explicit, not fabricated. Later, execution reports support an explicit on-demand improvement of that list. Shadow mode, continuous rescoring, automatic promotion and complete empirical calibration are not initial prerequisites.

Optimize accepted quality first, then the highest practical speed and most efficient resource use within real limits. Architecture, plugins, delegation and supporting principles are reviewable when they obstruct this flow; preserve scoring mathematics unless an explicit, evidenced revision is necessary. The advisory report is a list of claims to test against current source, not proof of defects or authority to weaken replay safety. A 98% target requires evidence; it is not inferred from test totals.

## Current owner clarification — 2026-12-31

Hermes owns native retries as well as its agent lifecycle, tools, workspace and permission decisions. Router records attributable attempts and applies Scheduler-selected qualified fallback after definitive native failure/exhaustion; it must not implement a competing retry loop. Native retry behavior must not depend on Router fallback consent. UNKNOWN sends/effects remain fenced against unsafe replay.

Router must not impose its own request-type whitelist, workspace/permission system, generation-token ceiling or agent-iteration/deadline defaults. Actual native Hermes safety, explicit user settings and real Provider/Model/protocol limits still apply. Optional exact-output, CSV and project-check fixture adapters are not universal request prerequisites. Admission estimates are not generation limits.

The puzzle-brick example exists only to test the explicit Skill path. Direct or substitute implementation is not acceptance. The owner's 98% readiness target requires evidence, not an invented confidence claim. Exercise ONE_SHOT, AGENTIC and HYBRID with qualified available routes. Initial documentation/evidence assessment and descriptive history must be visible without fabricating empirical quality scores or changing access automatically. The frozen 15 principles and scoring mathematics are unchanged.

Implementation gap: the current direct-HTTP Worker, Router-executed retry schedule and constrained fixture tools do not yet implement this native execution ownership. Earlier retry-policy tests verify their stated mechanism, not native lifecycle ownership. Current initial-scope historical release conclusions do not close this gap.

## Simplified native integration decision — latest owner authority

The owner delegates architectural decisions to realize User Request → Skill → Successful Delivery without extra controls. Integrate the existing plugin with public native lifecycle; do not build a second retry, permission or workspace engine. Router admits launches/exposed invocations and records available telemetry; Hermes owns retries/tools/recovery. Document hidden-send coverage as UNKNOWN rather than claiming enforcement from observation. A route with a known hard physical-send rate/TPM limit is usable only when its native/provider/transport path enforces that limit; this is route-specific, not a universal blocker to native integration. Preserve >=5 effective RPM for AGENTIC, qualified Scheduler-only cross-route fallback, original acceptance and UNKNOWN no-replay. Native terminal success is execution evidence, not semantic acceptance. The prior universal every-backend interception acceptance requirement is superseded for integration, not falsely certified. Frozen scoring mathematics and exactly 15 principles are unchanged.

## Initial release boundary

Only explicit `/advanced-router-orc` Skill use checks the external `advanced-router-orc` plugin through availability of `advanced_router_run` (including deferred tool discovery). If unavailable, name the plugin, offer installation on request and stop managed work. No global interception, cold Host gate, replacement plugin or installation certification. Ordinary inference is unchanged.

Hermes owns conversations, native Tools and recovery. Persist Router Task/Attempt/invocation, admission, usage, outcomes, acceptance and recovery lineage, not native transcripts or a journal of every Tool effect. Fence ambiguous sends and uncertain effects without replay. Neither native conversation reconstruction nor forced-crash conversation resumption is a release test.

Initial assessment accepts sourced Provider/Model documentation and existing accepted evidence. Preserve uncertainty and conflicts; documentation alone neither proves live capability nor grants capacity. Complete documentation, credentials, live qualification, independent adjudication and empirical calibration are not initial gates. Retain attributable Task/Model/Provider observations for explicit on-demand review only. No automatic scoring, preference changes, activation or dispatch authority.

## 1. Product purpose and North Star

Hermes Router & Orchestrator is an optional, policy-driven execution system integrated with Hermes. A user opts in through the Hermes CLI Skill. The model selected by that Hermes session is the Main Model for the request. The Main understands the intent, decides how much work is necessary, and either completes a simple request directly or uses Hermes-native Agent lifecycle and tools to coordinate a justified Task graph. The managed runtime validates and enforces execution contracts, route eligibility, resource admission, side-effect permissions, recovery, durable evidence, and acceptance.

**North Star:** deliver the best practical task-appropriate accepted output quality, at the highest practical speed, with the most efficient use of tokens and other resources, while respecting real Provider, account, Model, Route, shared-pool, concurrency, and access constraints.

This is a constrained multi-objective product, not “always use the strongest model,” “always use the cheapest model,” or “maximize RPM.” Quality is a mandatory gate and is not sacrificed to save resources. Speed and resource efficiency optimize among candidates that satisfy the required quality and reliability conditions. Unnecessary model calls, context duplication, decomposition, retries, planning, aggregation, and reporting are waste and should be avoided.

## 2. User-facing behavior

The user should not need to name a Worker model, build a Task graph, choose an execution mode, or know Provider-specific quota semantics for each request. They supply their objective with the Skill invocation. The system should make the execution decisions from pre-prepared policy and the current session Main model.

### 2.1 Main Model is session-bound

- Whatever model is selected in the user's current Hermes session is the Main Model for that request/session.
- Main is not a globally hard-coded model. Historical assignments such as `sealion coding` or a currently observed alias such as `sol xi` are not universal defaults.
- Preserve the current session assignment. Do not silently switch the user's Main model, and do not make Model Intelligence a mechanism for replacing it.
- The Main model is the Coordinator candidate for that request, but `MAIN_MODEL` is an operational assignment, not a third scoring role. Coordinator qualification is assessed separately under the scoring contract.

### 2.2 Simple request

A request that is bounded, self-contained, and can meet its requirements in one response is completed directly by the Main model. No Worker, additional classifier model, unnecessary graph, or extra summarizer is launched. The direct path still preserves ordinary Hermes safety and response behavior.

### 2.3 Complex request

When a request contains genuinely distinct outcomes, dependencies, different capability needs, independent acceptance criteria, or lifecycle boundaries that improve correctness, the Main plans a Task graph and Hermes manages the native Agent lifecycle. A request is not decomposed merely because it is long or mentions many files.

A Task may be ONE_SHOT even when its parent request is Agentic; a single Task may itself be AGENTIC; a workflow may combine modes (`HYBRID`). Choose mode for each Task independently.

## 3. Task graph and execution modes

Each Task has a stable identity and a validated Task Contract containing at least: objective, original input and references, required capabilities, task category/subtype, role, execution mode, complexity/risk where applicable, dependencies, tools, permissions, workspace/resource access, output requirements, acceptance criteria, context/output constraints, and bounded budgets/deadlines when defined.

Default to one Task. Split only where there is a real reason:

- distinct outputs or deliverables;
- a true dependency between outputs/stages;
- materially different capabilities, tools, route or execution modes;
- independent acceptance criteria; or
- separate ownership/recovery boundaries that improve correctness.

`ONE_SHOT` is a bounded model invocation without an autonomous iterative model-driven loop. It is appropriate only when one request can meet the same contract with sufficient context/output, capabilities, tools, side-effect controls and acceptance.

`AGENTIC` is iterative work using observations, tools, state, decisions and/or continuations. It requires verified capability and protocol compatibility as well as operational capacity.

`HYBRID` is an explicitly composed workflow whose stages include both bounded and iterative work. It must preserve dependencies, acceptance and transitions between stages.

## 4. Pre-prepared Model / Provider / Route intelligence

The system maintains a versioned, prepared inventory and suitability view before a user request is routed. At minimum it distinguishes:

- **Model:** the underlying model identity/revision where known;
- **Provider:** the service/account supplying it and the provider-side restrictions;
- **Route:** the actual model-to-provider mapping, endpoint/deployment, serving/quantization configuration, adapter, protocol and runtime limits.

The Route is the operational candidate. Same Model through different providers/routes does not imply equivalent behavior or capacity.

Each candidate record should include exact identity and alias mapping status; provider/account and shared-pool scope; normal/reserved/disabled/retired policy; task categories/subtypes and roles; execution-mode qualification; tool-call and tool-result compatibility; context and output bounds; RPM, TPM, concurrency and quota/reset semantics; evidence source/provenance; observed reliability and accepted task evidence; and current availability. Every field is versioned and retains `UNKNOWN`/`CONFLICTING` when facts cannot be established.

The inventory must distinguish technical suitability from current operational availability and capacity. A disabled, reserved, retired, quarantined, or unavailable route does not become suitable because its score is high. A provider's marketing/model documentation does not prove a route's runtime behavior.

## 5. RPM, capacity, and mode policy

### 5.1 Agentic floor

A route may be considered for managed AGENTIC dispatch only when its **effective available rate is at least 5 RPM** at the strictest applicable limit. Effective RPM is bounded by provider, account, model, route, shared-pool, local policy, and any other applicable scope; do not add rates for aliases or models that may share a pool.

`>=5 RPM` is an operational minimum, not sufficient proof of Agentic suitability. The route must also have the required task/role evidence, tool protocol compatibility, correct tool execution and result interpretation, state continuity, context/output fit, adapter support, reliability and current admission.

### 5.2 One-shot candidates

A route around `1 RPM` is unsuitable for iterative Agentic loops under the current floor. It can remain useful for ONE_SHOT tasks if it can satisfy the exact same Task Contract. This is a real mode-specific assignment, not a quota bypass. Do not strip tools, verification, or acceptance criteria to make a route fit.

Routes between the one-shot and Agentic operational thresholds must be classified according to actual mode support and the >=5 effective-RPM floor. Do not promote a route with 2–4 RPM into AGENTIC.

### 5.3 Capacity dimensions

RPM, TPM, daily/monthly quota, concurrency, shared-pool capacity, local reservations, cooldown, reset windows, and protected capacity are separate. Admission must account for every applicable dimension before every physical model request and continuation. Internal reservations do not prove provider receipt, execution, or billing.

Unknown documentation is not an implementation blocker. Record unknown facts, adopt conservative operational assumptions, and keep tests moving. Do not invent provider facts or assume an undocumented limit is unlimited. Do not send traffic that violates known limits.

## 6. Scheduling and resource-aware execution

First determine logical dependencies and safe parallelism. Independent Tasks may become parallel sub-agents when there are no unhandled read/write conflicts, side effects, unsafe shared mutable state, missing isolation, or ambiguous aggregation rules. Dependent Tasks must wait for their required inputs and accepted predecessor outputs.

Then apply physical admission separately. A Task graph can be logically parallel while a 1-RPM shared pool serializes actual requests. When capacity is temporarily unavailable, keep the graph intact and queue/wait for valid capacity; do not change task dependencies, exceed rate limits, or dispatch without a grant. Use fair bounded queue behavior and recheck capacity when work wakes.

Each Agentic continuation is a new physical model invocation and requires fresh admission/reservation/accounting. A grant or reservation for one call does not authorize an unlimited loop.

## 7. Retry and qualified fallback

Hermes executes its native retry/failure classification behavior; Router observes each attempt rather than implementing another retry loop. When native retries are definitively exhausted (or trusted content acceptance definitively rejects a settled result):

1. Preserve the failure record and original Task Contract.
2. Exclude the failed route and any failed/exhausted pool as required by the failure class.
3. Select the next qualified, eligible candidate for the exact Task—not merely the next model in a list.
4. Re-evaluate mode, task capability, role, tools/protocol, context/output, permission, quota, shared pool, and current capacity.
5. Issue a fresh Task-scoped Attempt and admission only when safe.

Fallback must preserve objective, inputs, outputs, allowed effects, permissions, and acceptance. No fallback may silently downgrade quality requirements or drop required tools.

Only after all qualified Specialist alternatives have been exhausted may the current request's pinned Main model be considered as the last-resort Main worker. It requires explicit trusted permission, compatibility and a fresh grant/admission. It is bounded and non-recursive. If it also fails or is unavailable, return an honest blocked/failed result with diagnostics.

A definitive received HTTP 500/503 is a failed counted invocation. A timeout or lost response after possible send is `UNKNOWN_OUTCOME`, not permission to retry or replay. Reconcile first; preserve uncertain exposure and potential side effects. A pre-send persistence failure blocks dispatch.

## 8. Durable SQLite ledger and per-Task report

SQLite is the durable source of execution truth. After each state transition, preserve the minimum sufficient evidence needed to reconstruct what happened and independently improve the prepared Model/Route list later.

Required trace relationships include Job → Task → Attempt → physical Invocation/continuation, with the selected model/provider/route, mode, task class, decision reason, planner/contract version, dependencies, reservation/grant, dispatch receipt, managed effect evidence, timestamps/durations, result/acceptance, failure classification, retries/fallbacks, and settlement.

Track token/resource use separately for input/output and label every value `ACTUAL`, `ESTIMATED`, or `UNKNOWN`. Record the source and scope. Include costs from failed calls, retries, fallback, coordination and repeated context where attribution permits. Never convert missing usage to zero, and do not double count provider-inclusive totals.

A Task report must be recoverable after process restart and support questions such as: what task was attempted; which exact route/mode ran it; what it returned; whether acceptance passed; how long it took; how many calls/tokens were spent; what failed; why it retried/fell back/queued; and what remains unknown.

Detailed reports are generated from the ledger on demand or under an approved operator policy. Do not spend an extra LLM call on every request for telemetry. Redact credentials and avoid retaining unnecessary private payloads.

## 9. Model scoring and efficiency policy

The sole numerical scoring authority is [`Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md`](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md). The model score is not a universal leaderboard. Assessment is specific to exact Route, task category/subtype, role, complexity, risk, candidate mode and evidence applicability.

The score contract's hierarchy is mandatory:

1. Identify task and role profile.
2. Check evidence applicability and mandatory capabilities.
3. Check evidence sufficiency.
4. Apply content/E2E acceptance, graded-quality, critical-failure, reliability, role and mode gates.
5. Establish quality superiority/equivalence through separate paired endpoints: content acceptance, end-to-end task acceptance, and graded quality.
6. Only if candidates are qualified and quality-equivalent may reliability, end-to-end latency and resource use influence operational preference.

Do not combine content acceptance, E2E acceptance, quality, critical-failure incidence, reliability, latency and tokens into one universal weighted score. A speed/token advantage cannot compensate for inferior/unacceptable output quality.

Rubric weights, quality/acceptance floors, confidence methods, practical-equivalence margins, normalization anchors and operational profiles must remain exactly as v1.0 defines them. Parameters marked PROVISIONAL are not validated facts. Model Intelligence is advisory and on demand; it does not dispatch, admit, retry, settle or activate routes. Ordinary execution only appends attributable evidence; scores and candidate classifications do not automatically change after each request.

The 2026-12-30 provider-documentation coverage score (20 points each for RPM, quota statement, context bound, model list and tool documentation) is a documentation completeness score only. It is not model quality, reliability, acceptance, or Agentic qualification.

## 10. Ownership and execution boundaries

- **Hermes:** user intent, task understanding, planning/proposal, native DAG and Agent lifecycle, tool semantics, context and final communication.
- **Managed Runtime:** validation/enforcement of Task Contract, admission boundary, grant/reservation checks, per-invocation control, durable receipts, recovery permission checks, acceptance and evidence integrity.
- **Scheduler:** sole final authority selecting an eligible Route from the prepared candidate set.
- **Resource Coordination:** capacity, shared-pool accounting, admission, grants and reservations.
- **Hermes native recovery:** native retries, without a competing Router retry loop.
- **Router/Recovery:** classified qualified fallback after definitive native exhaustion under the unchanged Task Contract.
- **SQLite Ledger:** execution history and settlement source of truth.
- **Model Intelligence:** independent, on-demand, versioned evidence assessment and preference advice only.

The managed runtime must be the minimum sufficient enforcement layer. It must not replace Hermes' native agent lifecycle with an independent orchestration framework or duplicate Scheduler/MI authority.

## External managed plugin prerequisite

Managed functionality requires the compatible external Hermes plugin installed and enabled in the selected CLI home. The plugin is an accepted dependency, not something this project must recreate. Do not implement an alternate plugin or Host-owned replacement gate. Missing, disabled or incompatible dependencies must yield a clear prerequisite diagnostic for explicitly requested managed work, never a silent ordinary-inference substitute presented as managed execution. Ordinary CLI requests remain unaffected. External dependency availability and synthetic installation verification are distinct from live-provider qualification.

## 11. CLI-only product acceptance

The product is accepted through Hermes CLI in Windows CMD/PowerShell. Desktop UI is explicitly not a required acceptance surface. A final end-to-end proof must use the public Hermes CLI command and the installed Hermes Host path, not only direct calls to Python internals or a synthetic harness.

The acceptance suite must demonstrate:

- direct simple Main completion with no unnecessary Worker;
- complex task planning and justified decomposition;
- mixed ONE_SHOT/AGENTIC/HYBRID stages;
- correct ONE_SHOT eligibility for low-RPM routes and strict >=5 effective-RPM Agentic admission;
- task-specific capability/mode filtering;
- safe parallel branches plus serialization/queue/wait under capacity constraints;
- dependency-aware execution and accepted aggregation;
- classified retry then next eligible Specialist fallback;
- authorized final session-Main fallback without recursion;
- no replay of UNKNOWN_OUTCOME;
- complete per-Task SQLite history, ACTUAL/ESTIMATED/UNKNOWN accounting and restart-safe reports;
- installed operator and permission workflows;
- negative tests for quota bypass, wrong-mode routing, unauthorized fallback, duplicate side effects, invalid tool/workspace access, and ledger failure.

Live Provider tests are performed only when safe, available and authorized. Missing provider access must not block deterministic product implementation, offline fault testing or publication. Report the live qualification gap separately. Product Complete, live-provider qualification, and production activation are three distinct decisions.

## 12. Product completion definition

The product is **Product Complete** only when the user's explicit Hermes CLI Skill request follows the above behavior as a coherent, installed workflow; the Main/simple/complex paths work; model/route eligibility and resource admission are enforced; safe parallelism and queueing work; fallback preserves contracts; the ledger reconstructs accepted/failed/unknown Tasks; reports are accurate; and all deterministic CLI/install/fault/regression gates pass.

A passing unit suite, documentation update, controlled transport test, single live success, or publication to `master` alone is not Product Complete. Unavailable external providers may remain explicitly documented as external verification limitations, but they do not justify skipping implementation, deterministic tests, or honest acceptance reporting.
