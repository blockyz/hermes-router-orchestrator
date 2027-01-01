[Product Definition](PRODUCT_DEFINITION.md) · [Contract](PRODUCT_CONTRACT.md) · [Current status](PROJECT_STATUS.md)

# Hermes Router & Orchestrator — Project Overview

## Purpose and priority

Deliver the best practical task-appropriate accepted quality, then the highest practical speed and most efficient resource use within real Provider, Model, account and Route limits. Quality is not traded away to reduce tokens. Unnecessary planning, decomposition, Workers, retries, context duplication and reporting calls are overhead, not product features.

A Route is the actual provider mapping, endpoint/deployment, adapter, protocol and serving configuration. Two Routes for the same Model need not have the same capabilities or capacity. Keep exact Model, Provider and Route identities separate.

## User flow

1. The current session Main handles simple requests directly: no Worker or extra classification call. Main is a session assignment, not an execution mode or fixed model alias.
2. For genuinely complex work, Main decomposes only for distinct deliverables, real dependencies, different capability needs, independent acceptance or lifecycle boundaries that improve correctness. File count and prompt length alone do not justify a graph.
3. Choose ONE_SHOT, AGENTIC or HYBRID per Task/stage. The shared task-qualified Scheduler selects among the prepared inventory across modes; there is no independent mode-specific ranking engine.
4. Hermes owns native agent lifecycle, tools, workspace/permissions, retries, timeouts, backoff and recovery. Router records attributable work, validates managed contracts and applies Scheduler-selected qualified fallback; it adds no competing retry engine, execution deadline, token ceiling or iteration default.
5. Preserve the Task Contract through all Attempts. After definitive native failure/exhaustion with safe settlement, or independently verified content rejection with safe settled effects, consider the next qualified Route. Content rejection needs no transport exhaustion and excludes only the producing Route, not healthy shared-pool siblings. Preserve earlier exclusions. After Specialist exhaustion, evaluate the pinned session Main once as the final compatible candidate with trusted authorization and fresh admission.
6. Keep failed and unresolved Attempts in SQLite. UNKNOWN sends/effects remain fenced: elapsed time, native terminal status, local cancellation or TTL alone does not authorize replay, release or fallback.

ONE_SHOT means no autonomous iterative model-driven loop, not exactly one physical send. Native retries and qualified cross-route fallback do not change that mode. A single Task can be AGENTIC; several justified Tasks may each be ONE_SHOT; HYBRID composes bounded and iterative stages without dropping acceptance or dependencies.

## Eligibility, capacity and safety

- Hard task/role/mode capability, tools/protocol, context/output, permissions and acceptance requirements precede preference and live admission.
- AGENTIC requires at least 5 effective available RPM at the strictest applicable Provider/account/Model/Route/shared-pool/local limit, plus separate evidence of Agentic capability. About 1 RPM may serve compatible ONE_SHOT work; do not split work or weaken acceptance to evade limits.
- RPM, TPM, concurrency, quotas/reset, protected capacity and UNKNOWN exposure are distinct. A reservation is not proof of upstream receipt, usage or billing. Published maximum capacity is not current account headroom.
- Logical parallelism depends on dependencies, conflict safety, isolation and aggregation. Physical concurrency depends on admission. Queue/wait rather than rewriting the graph or bypassing capacity. Revalidate exposed invocations and continuations; hidden-send coverage remains UNKNOWN unless demonstrated. Known hard physical-send limits require an enforcing native/provider/transport path for that Route.
- Missing evidence stays UNKNOWN/CONFLICTING, never zero or unlimited. Continue deterministic implementation despite documentation gaps without claiming live qualification.

## Evidence and intelligence

SQLite retains minimum sufficient redacted Job/Task/Attempt/invocation attribution, modes, routes, admission, retry/fallback lineage, timings, acceptance and settlement. Separate input/output usage as ACTUAL, ESTIMATED or UNKNOWN; include failed work without double counting. Reports come from stored evidence, not an extra model call.

Initial inventory assessment uses sourced documentation and applicable existing evidence under the [frozen scoring contract](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md) and [adoption guide](06-model-provider-intelligence-and-scoring.md). Documentation coverage is not model quality or live capacity. Later improvement is explicit/on-demand; no automatic rescoring, promotion or dispatch. Shadow mode and full empirical calibration are not initial prerequisites. The exact [15 principles](advanced-router-bible.md) and scoring mathematics remain unchanged.

## Acceptance and present limitation

Only explicit `/advanced-router-orc` use checks the external plugin through `advanced_router_run`, including deferred discovery. If absent, name `advanced-router-orc`, offer installation on request and stop managed work. Ordinary inference is unchanged; no replacement plugin or global Host gate is required.

Required user-facing acceptance is public native Windows Hermes CLI in CMD/PowerShell and the installed Host path, not Desktop, Docker, WSL or a direct Python harness. Prove direct Main, justified decomposition, all modes, capacity/queue/dependencies, qualified fallback, Main-last, UNKNOWN no-replay, durable reports and permissions separately.

The connected public native path remains a single AGENTIC Task. Authoritative whole-attempt settlement/exhaustion production, public ONE_SHOT/HYBRID and qualified native fallback are not established. Component tests and historical fixture successes do not close those gaps. **Product Complete: NO; 98% readiness NOT_ESTABLISHED.** See current status for exact evidence.

## Historical provenance

The previous overview's phase-specific Pre-4 restrictions and Desktop target are historical, not operative instructions. Original prose is retained in Git: `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:docs/00-project-overview.md`. No historical execution result is refreshed by this guide.
