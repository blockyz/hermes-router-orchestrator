# Hermes Router & Orchestrator — Canonical Project Reference

[Native setup and offline proof](../desktop_router/README.md) · [Runtime](request-runtime.md) · [Route inventory](PROVIDER_INVENTORY.md) · [Product value](PRODUCT_VALUE_AND_DIFFERENTIATION.md) · [Validation](PRODUCT_VALIDATION_PROTOCOL.md) · [Completion evidence](mission-completion/FINAL_REPORT.md)

The authorization and phase record below is historical; this branch does not imply owner acceptance or enable production routing.

**Documentation baseline:** 2026-12-22  
**Reference set:** Replacement candidate v2  
**Project status:** Phase 3 — `IN PROGRESS — NOT ACCEPTED`  
**Current execution authorization:** Stage 0 and Stage 1 only, within the exact bounds in `07-roadmap-status-and-authorizations.md`  
**Pre-4 / Phase 4:** `NOT STARTED`

## Start here

This is the consolidated reference set for engineers, reviewers, and AI agents encountering Hermes Router & Orchestrator for the first time. It explains the user problem, intended value, architecture, operational policies, use cases, verification strategy, Model/Provider scoring plan, canonical principles, current findings, and authorization boundaries.

**The documents describe a target architecture and current reported evidence separately. A design requirement is not proof that current code implements it. A reported test result is not independent verification by this documentation set.**

## Document map

| File | Purpose |
|---|---|
| `00-project-overview.md` | Problem, value, goals, users, scope, and success criteria |
| `SYSTEM-ARCHITECTURE.md` | End-to-end architecture, system boundaries, Task flow, and component diagram |
| `01-target-architecture.md` | Detailed Task/Job/Attempt model, route selection, execution, orchestration, failure and reporting semantics |
| `02-execution-policies-and-ownership.md` | Single-task policy, One-shot/Agentic decisions, Provider limits, parallel safety, ownership and runtime decision rules |
| `03-use-cases-and-scenario-catalog.md` | Use-case map and coverage index for the full test catalog |
| `04-cloud-test-scenarios-132-fa.md` | Original 132-scenario Cloud test catalog, preserved in Persian and unchanged |
| `05-verification-and-acceptance-plan.md` | Unit, integration, E2E, formal, property, static/build, performance, and Hermes Desktop verification |
| `06-model-provider-intelligence-and-scoring.md` | Inventory, evidence qualification, formula candidates F1–F6, Pre-4 and future Scoring boundary |
| `advanced-router-bible.md` | Exactly 15 canonical principles plus related policies and evidence status |
| `07-roadmap-status-and-authorizations.md` | Phase status, staged execution plan, and current permissions |
| `08-reported-audit-findings-and-evidence.md` | Reported Cloud test findings, earlier audit claims, confidence boundaries and reproduction requirements |
| `09-open-decisions-and-state-policy.md` | Unresolved policies, provisional state model, budgets, UNKNOWN and acceptance decisions |
| `10-hermes-reference-replacement-mission.md` | Documentation-only migration instructions for Hermes Desktop |
| `MIGRATION-MANIFEST.md` | Safe replacement/archive mapping for the existing Project Reference folder |
| `CHANGELOG.md` | What changed in this consolidated reference set |
| `PACKAGE-SHA256.md` | SHA-256 hashes for package integrity checks |

## Canonical rules

1. The Canonical Bible contains **exactly 15 principles**. Additional execution rules are policies, not new Bible principles.
2. System 1 (Routing & Orchestration) and System 2 (Model Intelligence & Scoring) remain separate.
3. **Scoring recommends preferences; Scheduler determines runtime eligibility and route selection; Orchestrator manages execution.**
4. A simple request defaults to one Task. Decomposition requires a real execution reason.
5. Execution Mode and Parent Orchestration Strategy are independent dimensions.
6. Route choice is task-specific and evidence-based, not “globally strongest” or “first available.”
7. One-shot can replace Agentic execution only if it satisfies the same Task Contract and acceptance requirements. It is not a quota bypass.
8. Parallelism requires established logical/data/state dependency safety, conflict control, sufficient isolation, safe aggregation, and capacity admission.
9. Logical parallelism and physical dispatch concurrency are distinct.
10. Ambiguous dispatch must not be blindly redispatched. External at-most-once execution must not be claimed without a supporting Provider guarantee or another reliable mechanism.
11. `ACTUAL`, `ESTIMATED`, and `UNKNOWN` remain distinct. Reservation does not prove Provider dispatch or consumption.
12. Simulation data must never be represented as verified Model/Provider evidence or production accounting.
13. No automatic extra LLM judge on the normal request path is authorized.
14. No production implementation fix is authorized by this documentation package. Current explicit authorization covers Stage 0 and Stage 1 only.
15. Phase 3 remains open until its integrated acceptance evidence is reviewed and explicitly accepted.

## Evidence labels used throughout

- **Target requirement:** intended behavior; not a claim about current implementation.
- **User-authorized:** explicitly authorized scope.
- **Reported finding:** supplied by an agent/user report; not independently re-run here.
- **Source-verified:** directly verified against the current source tree by a named audit with file/symbol/line evidence.
- **UNKNOWN / NOT VERIFIED:** available material cannot establish the claim.
- **Blocked:** the capability or test path is not available in the inspected environment; do not misreport as a failing implementation test.

## Current snapshot

- Phase 3-A report: reportedly created; review/acceptance is still pending because the report itself has not been supplied here for line-by-line review.
- Cloud reports a separate-copy run of 78 tests (74 pass, 4 fail), plus targeted reproductions. These results are **reported evidence**, not independently reproduced in this package. The copied tree reportedly lacked `orchestrator/`, so the run is incomplete for integrated coverage.
- Stage 0 (test isolation) and Stage 1 (independent reproduction) are authorized within strict limits.
- Stage 2 source fixes are **not authorized**; approval is pending review of Stage 0/1 results.
- Pre-4 and Phase 4 remain not started.

## Workspace convention

Canonical English agent-reference Markdown files belong directly under:

`E:\hermes\docs\project-reference\`

`E:\hermes` is the shared Hermes workspace root, not a Git repository. Do not create language subfolders for canonical English references. The preserved Persian Cloud catalog is included as a source artifact, not as a reason to create a Persian language subfolder. Its exact original text is preserved; policy interpretations/corrections are recorded in the English verification documents rather than silently editing the source artifact.
