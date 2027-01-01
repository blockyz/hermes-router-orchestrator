# Hermes Router & Orchestrator — system map

[Product target](PRODUCT_DEFINITION.md) · [Contract](PRODUCT_CONTRACT.md) · [Current status](PROJECT_STATUS.md) · [Detailed supporting architecture](01-target-architecture.md)

The product flow governs architecture. Do not add an agent manager, retry engine, workspace/permission system or universal fixture schema alongside Hermes.

```mermaid
flowchart TD
    U[User request] --> H[Current session Main: understand intent]
    H -->|Simple| D[Main executes directly]
    H -->|Justified complex work| T[Task contracts and dependencies]
    T --> M[Per-Task ONE_SHOT / AGENTIC / HYBRID stages]
    M --> S[Scheduler: exact-task qualified Route]
    S --> R[Resource Coordination: actual limits and admission]
    R --> N[Native Hermes execution, tools and retries]
    N --> A[Original acceptance criteria]
    A -->|Accepted| O[Main integrates and delivers]
    N -->|Definitive native exhaustion, settled| F[Qualified fallback decision]
    A -->|Rejected, safely settled| F
    F -->|Specialist remains| S
    F -->|Specialists exhausted| L[Authorized compatible session Main last, once]
    N --> E[(SQLite attributable history)]
    A --> E
    F --> E
    E -. explicit on-demand review .-> I[Model Intelligence]
    I -. advisory versioned assessment .-> S
```

## Authority boundaries

- **Hermes / Main:** intent, planning, justified decomposition, native lifecycle, tools, workspace permissions, timeouts, retry/backoff and recovery. Simple requests need no Worker or extra classifier call.
- **Scheduler:** sole final choice of a currently eligible exact Route for the same Task. Mode is independent of Main assignment and Task count. Native retries or fallback do not change ONE_SHOT into AGENTIC.
- **Resource Coordination:** grants/reservations and actual Provider/account/model/Route/shared-pool limits. Logical parallelism does not grant physical capacity; queue without changing dependencies.
- **Router / managed runtime:** validate contracts, record admission and attributable attempts, apply task-preserving qualified fallback after definitive native failure/exhaustion or trusted content rejection with safe settlement. Main is last, compatible and freshly admitted, never recursive.
- **SQLite:** minimum sufficient durable Task/Attempt/invocation history, failure/retry/fallback lineage, time, work/acceptance and usage. ACTUAL, ESTIMATED and UNKNOWN stay distinct; retain failed costs. No transcript reconstruction or exhaustive tool-effect journal.
- **Model Intelligence:** initial sourced documentary/evidence assessment under the existing frozen formulas; later explicit on-demand evidence review. Advisory, no dispatch/admission or automatic rescoring/promotion. Shadow mode and complete empirical calibration are not initial prerequisites.

## Safety and status

Router has no execution deadline, token/iteration default or competing retry engine. Native safety, explicit user settings and real limits still apply. A received final 500/503 is counted failure, not proof that the native lifecycle is exhausted. Observation timeout, terminal FAILED, disconnect and elapsed time alone cannot justify release, replay or fallback. UNKNOWN sends/effects require reconciliation. Content rejection does not establish a shared-pool failure.

Only explicit `/advanced-router-orc` checks its plugin dependency. Ordinary inference is unaffected. Acceptance is the native Windows Hermes CLI in CMD/PowerShell, not Desktop; Docker/WSL are not prerequisites.

This map is a target, not an implementation completion claim. The connected native lane currently supports a single AGENTIC Task; see current status for missing modes and authoritative recovery integration. Frozen numerical calculations exist, but do not manufacture empirical qualification from documentation.

## Historical architecture

The former two-system/RequestRuntime diagram, Desktop guard, custom retry ownership and universal shared Worker path are superseded. Original engineering text remains reproducible with `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:docs/SYSTEM-ARCHITECTURE.md`; its observations belong to that revision, not current acceptance.
