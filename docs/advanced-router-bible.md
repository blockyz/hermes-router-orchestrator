# Hermes Router & Orchestrator — Canonical Bible

**Canonical count: exactly 15 principles.**  
Additional execution policies below are supporting policies, not new principles. Do not silently add, remove, merge, or rename the 15 principles.

## 1. The 15 canonical principles

| # | Principle | Canonical meaning |
|---:|---|---|
| 1 | **Quality First** | Preserve the best practical task-appropriate output quality. Do not interpret this as always selecting the globally strongest model. |
| 2 | **Capability Independence** | Capability belongs to demonstrated Model/Route behavior, not Provider name or execution-mode label. |
| 3 | **Execution Compatibility** | Task requirements, Model capability, tools, Adapter, context, and execution method must be compatible. |
| 4 | **Quota Is a Constraint** | RPM, TPM, concurrency, and quota constrain decisions; they are not the objective by themselves. |
| 5 | **Quality Before Economy** | Saving tokens/resources cannot compensate for failure to meet required quality or correctness. |
| 6 | **Maximum Practical Performance** | Jointly pursue quality, speed to accepted result, and resource efficiency under real constraints. |
| 7 | **Reserved Capacity** | Protect and allocate limited resources deliberately; internal reservation does not prove Provider execution/consumption. |
| 8 | **Evidence-Based Routing** | Route eligibility/preferences must use evidence appropriate to the identity and decision being evaluated. |
| 9 | **Contract-Preserving Fallback** | Fallback must preserve Task objective, required capabilities, authorized scope, and acceptance criteria. |
| 10 | **No Unnecessary Calls** | Avoid unnecessary decomposition, calls, retries, duplicated context, planning, aggregation, and reporting overhead. |
| 11 | **Honest Accounting** | Keep ACTUAL, ESTIMATED, and UNKNOWN distinct; unknown is neither zero nor unlimited. |
| 12 | **No Blind Retry** | Retry/redispatch requires failure classification, dispatch evidence, idempotency consideration, and bounded policy. |
| 13 | **Controlled Evolution** | Architecture/policy changes require evidence, review, authorization, and regression protection. |
| 14 | **Preserve Working State** | Do not damage stable models, routes, credentials, services, workspaces, or protected Core without justified approval. |
| 15 | **Minimum Sufficient Evidence** | Collect enough evidence for correctness/accountability/future improvement without unnecessary telemetry, payload retention, or cost. |

## 2. Supporting execution policies (not additional Bible principles)

### Single-Task Default

A request initially remains one Task. Decompose only when distinct deliverables, real dependencies, different capability/execution needs, independent acceptance, or lifecycle boundaries justify it. Prompt length, file count, or a desire for parallelism is insufficient.

### Dependency-Aware Execution

Do not run a Task until its logical, data, output, state, and required resource dependencies are satisfied.

### Safe Parallelism and Isolation

Parallel execution requires established dependency safety, no unresolved conflicting access, adequate enforced isolation, safe aggregation, and capacity admission. Read/read on an immutable snapshot is generally safe; shared writes usually require serialization or enforced isolation.

### Logical versus Physical Parallelism

A Task Graph may contain independent parallel branches while Provider RPM/concurrency limits serialize physical dispatch. Capacity constraints do not change logical dependency.

### Conservative Action Under Uncertainty

Unknown parallel safety means no parallel dispatch. Unknown dispatch outcome means no blind redispatch. Unknown capacity is not unlimited. If no valid safe sequential order exists, isolate, reconcile, or block.

### One-shot Alternative Policy

One-shot can replace Agentic execution only when it can meet the same Task Contract, tool/context needs, side-effect requirements, and acceptance criteria. It is not a general quota bypass. Do not artificially decompose work to evade Provider policy.

### Task-Specific Route Selection

Choose a suitable eligible Route for each Task. Do not globally assign the strongest model, first available model, or cheapest route to all work.

### Lean On-Demand Reporting

Persist minimum sufficient structured evidence. Detailed operational reports are generated on user/admin request or through an approved mechanism, not by an extra LLM on every request.

## 3. Principle lifecycle

Track each principle independently:

- **Defined:** present in the canonical Bible/architecture.
- **Enforced:** all relevant runtime paths apply it.
- **Verified:** tests and evidence demonstrate enforcement under required conditions.

A document, class, test definition, or old report does not prove enforcement or verification. Use `UNKNOWN` if evidence is missing.

| Principle | Defined | Enforced | Verified | Evidence needed |
|---|---|---|---|---|
| Quality First | Yes | UNKNOWN | No | Task-specific route/acceptance evidence; later Scoring evidence |
| Capability Independence | Yes | Reported gap | No | Invalid/missing capability and route compatibility tests |
| Execution Compatibility | Yes | UNKNOWN | No | Tool/mode/context compatibility tests |
| Quota Is a Constraint | Yes | Reported gaps | No | RPM/TPM/shared bucket/capacity tests |
| Quality Before Economy | Yes | UNKNOWN | No | Counterexamples where cheaper route fails quality floor |
| Maximum Practical Performance | Yes | Not fully established | No | time-to-accepted-result and total resource evaluation |
| Reserved Capacity | Yes | Reported UNKNOWN/capacity issue | No | concurrency and UNKNOWN/reconciliation tests |
| Evidence-Based Routing | Yes | Reported ranking/shadow gaps | No | verified task-specific evidence and selection tests |
| Contract-Preserving Fallback | Yes | UNKNOWN | No | semantic Contract equality E2E |
| No Unnecessary Calls | Yes | UNKNOWN | No | calls/decomposition/retry/reporting count tests |
| Honest Accounting | Yes | Reported limitations | No | actual/estimated/unknown end-to-end accounting |
| No Blind Retry | Yes | UNKNOWN | No | ambiguous dispatch and restart tests |
| Controlled Evolution | Yes | Partially by process | No | authorization/diff/protected-file evidence |
| Preserve Working State | Yes | Process controls reported | No | isolation/hash/credential/service non-mutation evidence |
| Minimum Sufficient Evidence | Yes | Partial/UNKNOWN | No | storage, retention, trace sufficiency and redaction tests |

## 4. Non-canonical policy decisions

Single-Task Default, Safe Parallelism, State Transition Integrity, Fail-Closed-on-Uncertainty, and Explicit Ownership are important policies/requirements. They do not change the 15-principle count unless a separate controlled revision is explicitly approved.
