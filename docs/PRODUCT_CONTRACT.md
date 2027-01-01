# Hermes managed execution contract

This document defines runtime enforcement obligations for the product described in [PRODUCT_DEFINITION.md](PRODUCT_DEFINITION.md). It is normative for the managed execution boundary. It does not replace Hermes' native planner or Agent lifecycle.

## Latest permanent ownership clarification

The Product Owner supplies natural language, not internal contracts, plans, models, adapters or orchestration steps. Main/Skill planning and the existing Scheduler fill those responsibilities. Reversible source-only implementation decisions belong to the technical lead; modifying installed Hermes core/normal profile, live/cost expansion, destructive effects, weakened safety and fundamental scoring/requirement changes still require owner authorization. Startup/handoff authority is `AGENTS.md`; current recoverable state is `note.md`; E2E acceptance is in `PRODUCT_COMPLETION_BACKLOG.md`. No automatic global interception or background activity is authorized.

Main-last now explicitly means a safe return of responsibility to the actual **original Main session**, not merely a child agent using its model. Historical `main_worker` fallback and references below describe retained component behavior, not complete acceptance of the clarified public handback. Exhaust specialists first; retain the original Task, accepted outputs, all unresolved exposures and authorization/admission boundaries. UNKNOWN still forbids duplicate execution. A return to Main is not evidence of settlement or permission to replay. Numerical/usage telemetry gaps alone do not block otherwise safe work; missing settlement/authorization is a different safety boundary.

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

## Execution lifecycle ownership — 2027-01-01 (latest owner correction)

Hermes alone owns execution timeouts, native retries and limits, Retry-After, backoff, connection/stream recovery, worker lifecycle and native termination. Router owns scheduling, model selection, reservation, dispatch, observation, durable history and qualified fallback decisions; it must impose no independent Hermes execution deadline or retry engine.

Router wait/poll/observation timeout, transport disconnect, monitoring interruption and elapsed execution time do not independently imply task failure, termination, retry exhaustion, worker exit, capacity release, replay or fallback eligibility. Observation intervals may not modify, interrupt, cancel, restart or duplicate execution. Preserve unresolved reservations until authoritative settlement. Reported terminal state, retry exhaustion, settlement and replay safety are independently validated facts. No forced worker termination, shadow execution, extra observability model calls or time-based fallback. Pre-dispatch authorization/freshness clocks remain separate from execution ownership.

[Source audit and controlled tests](EXECUTION_OWNERSHIP_TIMEOUT_AUDIT.md) distinguish the deadline-free registered native lane, legacy ownership defects and native public completion visibility. Audit first; do not assume the earlier upstream blocker is unchanged.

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

## 1. Authority and source precedence

Current explicit user decisions govern. The active authority set is:

1. Current user decisions and session-scoped Main model assignment.
2. [Product Definition](PRODUCT_DEFINITION.md) for user-visible target behavior.
3. This contract for runtime invariants and execution authority.
4. [Canonical 15-principle Bible](advanced-router-bible.md).
5. [Model Intelligence Scoring Contract v1.0](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md) for scoring mathematics only, as adopted in [the implementation guide](06-model-provider-intelligence-and-scoring.md).
6. Detailed architecture and verification references.
7. Current dated status and historical evidence.

A historical path, hard-coded provider name, implementation shortcut, old mission report, or provider coverage number must not override the current user decision or this active contract.

## 2. Execution ownership

| Concern | Authority |
|---|---|
| User intent, planning proposal, task decomposition, native DAG and Agent lifecycle | Hermes |
| Task Contract validation and managed enforcement | Managed Runtime |
| Final eligible Route selection | Scheduler only |
| Capacity, shared pools, reservations and grants | Resource Coordination |
| Native retries | Hermes native execution lifecycle |
| Qualified fallback after definitive native failure/exhaustion | Existing Router recovery authority + Scheduler |
| Per-Task lifecycle and acceptance | Orchestrator + validated Task Contract |
| Durable execution history and settlement | SQLite ledger |
| Scoring/evidence review | Independent on-demand Model Intelligence (advisory only) |

No component may acquire another component's authority by implication. Planner output cannot grant capacity, permissions, tools, route eligibility, workspace roots, fallback consent, or shell/network rights.

## 3. Main and Task Contract

The Main model is pinned from the current Hermes session for the request. Preserve it for the request lifecycle; never replace it with a static provider default. Main may answer simple work directly and may coordinate a complex graph through Hermes' native Agent lifecycle.

Every managed Task must have one validated contract containing stable Job/Task identity, objective, original input/references, scope, task class/subtype, required capabilities, role, execution mode, constraints, dependencies, tool and side-effect permissions, workspace/resource access, expected outputs, acceptance criteria, and applicable context/output/time/resource bounds.

The initial plan remains one Task. Split only for distinct deliverables, actual dependencies, materially different capability/mode needs, independent acceptance criteria, or lifecycle boundaries improving correctness. No hidden classifier, Worker, judge, or aggregation call without a defined requirement.

## 4. Modes and prepared inventory

Execution mode belongs to each Task:

- `ONE_SHOT`: bounded single invocation; only valid when the same full Task Contract can be met without iterative observations.
- `AGENTIC`: iterative model/tool/observation/continuation lifecycle; requires verified execution capability and admission for every invocation.
- `HYBRID`: explicitly linked bounded and iterative stages with preserved dependency and acceptance semantics.

The versioned inventory must distinguish Model, Provider and exact Route; record per-task/role/mode evidence; record tool and adapter compatibility; and keep capability, provider access policy, current availability, and current capacity separate.

A managed AGENTIC Route must have at least 5 effective RPM after all applicable account/provider/model/route/shared-pool/local restrictions. This floor is necessary, not sufficient. A route below the floor, including approximately 1 RPM, may be selected for ONE_SHOT if all contract requirements and capability evidence are satisfied. Unknown effective RPM must not be treated as >=5. Missing Provider documentation must not block implementation or synthetic verification, but it cannot be fabricated into live qualification.

## 5. Eligibility, preference, capacity, dispatch

For each Task, the Scheduler applies hard eligibility before preference: task class/capability evidence, role and mode evidence, tools/protocol, context/output, adapter, permissions, Provider/Route status, protected/retired policy, and other contract constraints. It excludes ineligible candidates first.

Only then may approved, scoped Model Intelligence preference influence selection among eligible candidates. The scoring contract is advisory and does not itself grant capacity or dispatch authority.

Resource Coordination then revalidates live RPM, TPM, concurrency, shared pool, daily/monthly quota, cooldown/reset, local reservations, protected capacity, deadline and budget immediately before physical dispatch. A parallel-safe task may wait in a queue; do not bypass capacity or rewrite logical dependencies. Every continuation requires a new invocation identity and fresh admission.

SQLite must commit the pre-dispatch intent/reservation/claim before sending. If the required ledger write fails, dispatch is blocked. After a provider response, receipt-write failure must not cause provider replay.

## 6. Parallel safety and queueing

Parallel scheduling requires established independent dependencies, compatible shared state, no unsafe write/write or read/write conflict, no unhandled side-effect ordering, enforceable isolation, safe aggregation and capacity. A planner declaration alone is not proof of isolation.

Keep logical parallelism in the Task graph even when physical dispatch is serialized by Provider RPM or concurrency. Queue/wait only where a valid admission may later become available. If the dependency/resource ordering is unknown or no safe order exists, isolate, reconcile, or block.

## 7. Retry, fallback and UNKNOWN

Observe Hermes native retries and explicit failure classification without duplicating the native loop. Each physical retry needs attributable invocation evidence and admission. After definitive native retry exhaustion, or trusted content rejection of a settled result:

1. Preserve prior failure and exposure records.
2. Exclude the failed Route/shared pool as required.
3. Ask Scheduler for the next qualified eligible candidate for the same Task profile.
4. Preserve the exact Task Contract, permissions and acceptance criteria.
5. Re-admit and re-grant before dispatch.

Only after qualified Specialist alternatives are exhausted may the same request's session Main be used as final Main worker. Require explicit trusted permission, compatibility and fresh admission; never recurse. If none is available, report the reason instead of hidden ordinary inference.

A definitive received HTTP 500/503 is a failed counted physical invocation and normally excludes the failed route/pool from the next fallback decision. A timeout/lost response after possible send is `UNKNOWN_OUTCOME`; hold/reconcile the exposure and do not replay. A pre-send persistence failure prevents the send. No TTL, local cancellation, missing receipt, or process restart alone proves that a provider did not receive the request.

## 8. Accounting, persistence and acceptance

SQLite is execution truth and must preserve Job → Task → Attempt → Invocation, route/model/provider, mode, grants/reservations, dispatch receipts, managed effect evidence, timing, failure, fallback lineage, acceptance and settlement. Persist sufficiently at each state transition to reconstruct managed execution after restart.

Token/resource usage is separated into input/output and labeled `ACTUAL`, `ESTIMATED`, or `UNKNOWN` with provenance. Failed calls, continuations, retries, fallback and repeated context remain attributable. Never substitute zero for UNKNOWN or double count inclusive usage.

A Task is accepted only against its original acceptance criteria. HTTP 200 or non-empty output is not acceptance. Parent success requires all required dependencies and outputs accepted. Preserve partial results honestly. No fallback may relax acceptance.

Normal responses are concise. Detailed reports are generated from the ledger on demand, not by an extra per-request LLM invocation. Retain minimum sufficient, redacted evidence.

## 9. Model Intelligence boundary

Model Intelligence assesses exact Route/task/role/mode profiles using the frozen v1.0 methodology. It remains advisory and on demand. It cannot schedule, dispatch, admit, retry, settle, change the session Main, or automatically promote/demote a candidate. Ordinary execution appends attributable evidence only.

Do not claim numerical model quality scores until the v1.0 formulas are actually implemented and the applicable evidence gates pass. Documentation coverage, route access, provider RPM and capability flags are not model quality scores.

## 10. External plugin prerequisite

The compatible Hermes managed plugin is an accepted external dependency required for managed functionality. It must be installed and enabled in the selected CLI home. This project does not recreate that dependency, implement an alternate plugin, or require a Host-owned replacement gate. An explicitly requested managed operation with a missing, disabled or incompatible dependency must produce a clear prerequisite diagnostic, with no unintended managed dispatch or ordinary inference misrepresented as managed execution. Ordinary non-managed CLI behavior remains unaffected. Dependency verification and installed integration evidence must be reported separately; absence of external source does not block other deterministic implementation.

## 11. Acceptance surface

The required acceptance interface is native Windows Hermes CLI under CMD/PowerShell only, not Hermes Desktop. Docker and WSL are neither required nor acceptance prerequisites. Public Hermes CLI end-to-end proof is distinct from a direct Python harness. Provider-unavailable live checks are recorded as external limitations; they do not block model-independent implementation, offline fault tests, CLI tests, or publication. Production activation remains separate from product implementation/publication.
