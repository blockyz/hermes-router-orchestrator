# Hermes Router & Orchestrator — Project Overview

**Audience:** A new engineer, architect, reviewer, or AI agent.  
**Documentation baseline:** 2026-12-22

## 1. What problem does the project solve?

Hermes can access multiple AI Models and Providers, but selecting a model is only one part of completing a user request. Providers impose different operational limits and behaviors: requests per minute (RPM), tokens per minute (TPM), daily/monthly quotas, concurrency, context/output limits, queueing, cooldowns, timeouts, transient outages, and inconsistent error reporting. Models differ in task capability, tool support, context handling, response quality, speed, and token efficiency. The same model exposed through different Providers can behave like different execution routes.

Without a disciplined routing and orchestration layer, the system can:

- choose a model because it is available rather than suitable;
- use a multi-call Agentic loop on a route that can only sustain very low RPM;
- force an unsuitable One-shot execution just to avoid a rate limit;
- retry a request that may already have executed remotely;
- consume tokens repeatedly through failed attempts, repeated context, or unnecessary planning;
- run tasks in parallel while they conflict over files, databases, workspaces, or Provider capacity;
- fail to enforce Grants or route eligibility consistently across dispatch paths;
- misrepresent token usage, Provider consumption, or final task acceptance;
- pass isolated tests while the real Hermes Desktop / Sub-Agent path remains disconnected.

The project is intended to turn a user request into an accepted result with the best practical use of the Models and Providers actually available.

## 2. The three simultaneous goals

1. **Best Practical Quality** — achieve the best task-appropriate result supported by the Task Contract and reliable evidence.
2. **Maximum Practical Performance** — minimize wall-clock time to a correct, accepted result, including queueing, retries, tool loops, coordination, and aggregation.
3. **Optimal Resource Consumption** — minimize total token, request, and resource consumption without sacrificing required quality or correctness.

These goals must be optimized jointly under real constraints. The objective is not to minimize the token count of one call; it is to minimize expected total resources per accepted result. Total consumption includes failed attempts, repeated context, Agentic steps, Sub-Agent calls, retries, fallback, planning, coordination, and aggregation, without double counting Provider-reported totals.

“Best use of Provider inventory” does **not** mean forcing every Provider to receive traffic or exhausting available quota. Use a Provider only when its route is eligible and appropriate. Preserve scarce capacity for Tasks where it adds value; idle quota is preferable to an unnecessary or unsuitable call.

## 3. The central user value

The system should make the following practical outcomes possible:

- A simple request remains one Task and is routed to an appropriate model, potentially the preserved main model when it is the best eligible choice.
- A complex request is decomposed only when there are genuinely distinct deliverables, dependencies, capability needs, acceptance boundaries, or lifecycle boundaries.
- Every Task receives its own suitable Model/Provider Route and execution method.
- A multi-Task request can combine One-shot, Agentic, and Hybrid Task execution.
- A model/Provider with a strict limit such as 1 RPM is not blindly used for an Agentic loop that requires many calls.
- One-shot is used as an alternative only when the same Task Contract can be completed in one call with the required quality and acceptance conditions.
- Independent work is parallelized only when safe; Provider capacity controls actual dispatch concurrency separately.
- Failure handling preserves the Task Contract and does not blindly repeat ambiguous execution.
- The final report accurately describes completion and distinguishes actual, estimated, and unknown resource evidence.
- A later offline Scoring system can use qualified evidence to improve task-specific route preferences without taking authority from Scheduler.

## 4. What is being built: two systems and an offline bridge

### System 1 — Routing & Orchestration

The runtime system. It owns request intake, Task creation, Contracts, decomposition when justified, dependency/resource planning, route eligibility/selection, resource admission, Grant and Reservation enforcement, execution, Attempt lifecycle, failure/retry/fallback, Acceptance, aggregation, and lean trace/accounting.

### System 2 — Model Intelligence & Scoring

A future evidence and preference system. It will qualify model/provider/route evidence, compare task-specific quality and operational performance, evaluate formula candidates, and produce a preference ranking or explicit abstention. It must not authorize execution, change Task Contracts, determine final eligibility, reserve resources, handle UNKNOWN, decide retries/fallbacks, or accept Task results.

### Pre-4 — Offline design and evaluation

A separate stage, only after Phase 3 is accepted and additional authorization is given. It designs and evaluates the scoring decision architecture offline using a versioned current inventory snapshot, qualified public/operational evidence, controlled simulation, and reproducible scenario suites. It must not consume real Provider quotas or introduce an automatic LLM judge into the ordinary runtime path.

## 5. Why route selection is Task-specific

A single Job may contain:

- a bounded code edit that a capable One-shot model can perform;
- repository exploration requiring tools and iterative observations;
- documentation needing writing capability but no code-edit tools;
- debugging requiring stronger diagnostic capability;
- result synthesis requiring sufficient context and reliable reasoning.

The system must not assign every Task to the strongest general-purpose model or the first available Provider. It must select a route for the specific Task based on required capability, task class, execution compatibility, evidence, current Provider state, constraints, and resource policy.

A Task can have multiple Attempts without becoming multiple Tasks. A single Task can be Agentic. Several distinct Tasks can each be One-shot. Task count and Execution Mode are independent.

## 6. Why the One-shot path matters for restricted Providers

A 1-RPM route may be unsuitable for an Agentic loop requiring repeated model calls. If a different eligible route can complete the same Contract in one One-shot request, that may reduce elapsed time and total requests. But One-shot is valid only if the Task does not require unavailable tools, iteration, intermediate observations, or side effects that cannot be safely handled in one call.

If One-shot cannot meet the same Contract, the system must select another eligible Agentic route, queue/pacing within the Provider's actual limit, or stop safely. It must not split work artificially merely to evade RPM or pretend a non-tool model can do tool-dependent work.

## 7. What makes this project different

This is not merely:

- a model selector or provider leaderboard;
- a quota-saving mechanism that sacrifices quality;
- a forced utilization engine that must use every Provider;
- an unrestricted parallel task runner;
- a large observability platform;
- a runtime LLM-judge pipeline.

It is a task-aware execution system that preserves correctness and quality, uses suitable routes and modes, manages constrained resources, handles ambiguous outcomes conservatively, and keeps only the evidence needed for accountability and future improvement.

## 8. Success criteria

A complete system should demonstrate all of the following:

1. A simple request is one Job/Task/Contract by default, without unnecessary decomposition calls.
2. Complex requests are decomposed only for substantive reasons and represented as a dependency/resource graph.
3. The Scheduler filters ineligible routes before any preference ordering.
4. Different Tasks within one Job can receive different suitable routes and execution modes.
5. One-shot is selected only when it can satisfy the same Contract and acceptance criteria.
6. Agentic execution handles tools, loops, context, Sub-Agents, budgets, and failures safely.
7. Provider and shared-account limits (RPM, TPM, concurrency, quota) are enforced at the right scope.
8. Retry/fallback produces traceable Attempts and preserves the original Contract.
9. UNKNOWN results do not become fabricated success/failure or zero usage; unresolved Tasks can leave the active lifecycle through an explicit reconciliation state while unresolved resource holds remain separately represented.
10. Parallel execution is safe and capacity-aware; if safety is unknown, it is not parallelized.
11. Acceptance, aggregation, trace, and accounting agree with the actual execution history.
12. Hermes Desktop really invokes the intended application path and Sub-Agent delegation, proven operationally—not merely by a pasted prompt or mock test.
13. A separate, reproducible offline assessment compares candidate scoring formulas against a real, versioned inventory and qualified evidence.

## 9. Non-goals and boundaries

- Do not rewrite stable Routing Core without source-backed justification.
- Do not preserve a defective Core merely to avoid necessary architectural change.
- Do not implement Scoring Runtime before Phase 4 approval.
- Do not use an automatic extra LLM judge in the normal request path without a separate approved design.
- Do not perform real Provider probes, quota discovery, or quota-consuming evaluation during Pre-4 offline work.
- Do not place mock/simulation values into production Registry or verified evidence.
- Do not infer Provider execution or usage from an internal reservation.
- Do not blindly redispatch an ambiguous Attempt.
- Do not parallelize merely because no direct logical dependency was noticed.
- Do not weaken a Task Contract to make fallback succeed.
- Do not write detailed reports or persist full prompts/responses by default without a retention/access policy.

## 10. First-time reader: current project state

The project has a substantial architecture/design baseline and multiple reported implementation foundations from Phases 2.5–2.9. However, integrated Production Readiness is not accepted. The Phase 3-A source reconciliation report has reportedly been created but is still pending review. Recent Cloud-run findings identify potentially serious Grant, route filtering, capability, and reservation gaps, but these remain reported results until independently reproduced against a complete isolated source copy.

The only current execution permissions are Stage 0 (test isolation) and Stage 1 (independent reproduction), within the exact scope in `07-roadmap-status-and-authorizations.md`. Stage 2 code fixes are not authorized yet.
