# Hermes — Initial Model Intelligence & Scoring Contract v1.0

**Document type:** Architecture, decision policy, and mathematical specification  
**Status:** Architectural and methodological freeze  
**Freeze date:** 2026-12-25  
**Assessment model:** Initial, static, versioned assessment  
**Implementation status:** Not started  
**Provider / Model / Route inventory:** Pending  
**Numerical calibration:** Provisional / pending evidence and service objectives  
**Continuous reassessment:** Explicitly excluded (Phase 4)

---

## 0. Contract status and reading rules

This document consolidates the agreed architecture, role/task taxonomy, qualification logic, scoring formulas, operational formulas, preference semantics, matrix schema, and the two final technical amendments supplied by Astra.

Normative language:

- **MUST / MUST NOT** — mandatory contract requirement.
- **SHOULD / SHOULD NOT** — recommended requirement; any deviation needs a documented reason.
- **MAY** — permitted but optional.

Status vocabulary:

| Status | Meaning |
|---|---|
| **FROZEN** | Architectural or methodological decision is settled for v1.0. |
| **PROVISIONAL** | A numerical policy hypothesis, not empirically validated or calibrated. |
| **PENDING** | Requires actual inventory, authoritative documentation, existing evidence, or owner/service objectives. |
| **OUT OF SCOPE** | Explicitly excluded from this initial contract. |

A frozen method may contain provisional numerical values. A provisional number MUST NOT be described as a validated performance fact.

### 0.1 What is frozen

The architecture, responsibility boundaries, taxonomy, hierarchical decision sequence, evidence semantics, non-compensatory gates, comparison semantics, and four matrix views are frozen.

### 0.2 What is not frozen empirically

Rubric weights, quality floors, acceptance floors, confidence parameters, equivalence margins, reliability floors, latency/resource anchors, and actual candidate classifications remain provisional or pending as explicitly indicated below.

### 0.3 Current project state

This contract documents a design. It does not mean Model Intelligence has been implemented, actual providers have been researched, provider limits have been verified, or model scores have been populated.

---

# 1. Executive decision and scope

## 1.1 Objective

Hermes SHALL establish a task-specific, role-specific, evidence-qualified Model Intelligence system. It shall determine:

1. The exact Model, Provider, and Route identities being assessed.
2. Capabilities demonstrably supported by each applicable Route.
3. Responsibilities for which a Route has evidence-backed suitability.
4. Task categories, subtypes, and execution modes covered by that evidence.
5. Complexity, risk, context, output, and workflow conditions under which suitability applies.
6. Whether evidence is applicable and sufficient to establish qualification.
7. Whether meaningful quality superiority or practical equivalence exists between qualified alternatives.
8. Whether operational efficiency may legitimately influence preference.
9. The resulting scoped role/task suitability and relative preference classifications.

The system MUST NOT create a universal model leaderboard.

## 1.2 Governing decision hierarchy

```text
Task and Role Profile
        ↓
Evidence Applicability
        ↓
Mandatory Capability Assessment
        ↓
Evidence Sufficiency
        ↓
Acceptance / Graded Quality / Critical Failure / Reliability Gates
        ↓
Role and Execution-Mode Qualification
        ↓
Quality Superiority or Practical Equivalence
        ↓
Operational Optimization (only when permitted)
        ↓
Scoped Suitability and Preference Classification
        ↓
Advisory result to the existing Scheduler
```

A lower stage MUST NOT compensate for failure of a higher mandatory stage. In particular, speed, resource efficiency, or availability cannot compensate for unacceptable quality or a missing mandatory capability.

## 1.3 Included scope

- Initial, static, versioned scoring policy.
- Initial Model / Provider / Route inventory assessment.
- Existing evidence applicability and provenance.
- Capability requirements and qualification.
- Task-specific quality evaluation.
- Coordinator and Specialist qualification.
- ONE_SHOT, AGENTIC, and HYBRID suitability.
- Independent complexity and risk applicability.
- Statistical acceptance, quality, critical failure, and reliability methods.
- Quality comparison, practical equivalence, and operational preference.
- Initial Model/Route Role & Suitability Matrix with four views.
- Initial limitations and evidence-gap reporting.

## 1.4 Explicit exclusions

This contract does not design or authorize:

- Periodic evidence refresh or recurring reassessment.
- Observation Ledgers or continuous evidence collection.
- Automatic promotion, demotion, or model replacement.
- Runtime learning, feedback loops, adaptive ranking, or reinforcement learning.
- Runtime LLM judges or extra evaluator invocations.
- Provider probing, quota-consuming tests, or new live benchmarks.
- A new Scheduler, Router, retry, fallback, dispatch, reservation, or admission mechanism.
- Implementation of Model Intelligence in the current design task.

Periodic updates, learning, and recurring evidence-driven scoring belong to **Phase 4**.

---

# 2. Architecture and authority boundaries

**Status: FROZEN**

## 2.1 Existing authority ownership

| Responsibility | Existing authority |
|---|---|
| Mandatory task behavior and acceptance | Task Contract |
| Main Model assignment | Existing session / execution architecture |
| Capability and evidence assessment | Model Intelligence |
| Performance and role qualification | Model Intelligence |
| Scoped preference assessment | Model Intelligence |
| Operational candidate eligibility | Existing Scheduler |
| Final route selection | Existing Scheduler |
| Resource admission and reservations | Resource Coordination |
| Protected capacity | Existing resource authority |
| Execution lifecycle | Orchestrator |
| Automatic retry and fallback | Existing Router |
| Execution permissions | Existing authorization architecture |

Model Intelligence is **advisory only**. It cannot independently authorize execution, dispatch, resource admission, reservation, retries, fallback, or permission changes.

## 2.2 MAIN_MODEL is not a role

| Concept | Meaning | Type |
|---|---|---|
| `MAIN_MODEL` | Existing operational/session assignment | Execution state |
| `COORDINATOR` | Planning, synthesis, integration, oversight, and continuity responsibility | Assessable role |
| `SPECIALIST` | Direct performance of a bounded task | Assessable role |

`MAIN_MODEL` MUST NOT be introduced as a third responsibility role.

The existing **`sealion coding` Main Model assignment MUST remain unchanged**. Model Intelligence may assess its Coordinator and Specialist suitability once the relevant evidence exists, but cannot replace, reassign, promote, demote, or disable that Main Model assignment.

A model's Coordinator qualification does not confer Scheduler or Orchestrator authority.

## 2.3 Mandatory invariants

1. The Scheduler remains the sole authority for current operational eligibility and final route selection.
2. Resource Coordination retains admission, reservation, and protected-capacity authority.
3. The Orchestrator retains execution lifecycle authority.
4. The existing Router retains retry and fallback authority and behavior.
5. Fallback MUST preserve the original Task Contract and mandatory acceptance criteria.
6. Model Intelligence MUST NOT become a second Scheduler or Router.
7. `PRIMARY`, `SECONDARY`, or `CO-PRIMARY` MUST NOT prescribe dispatch or fallback order.
8. Qualification MUST NOT grant additional tools, permissions, or execution authority.
9. Provider availability or quota MUST NOT alter intrinsic quality or technical suitability.
10. Unknown values MUST NOT be interpreted as zero, unlimited, success, or favorable defaults.
11. Missing evidence MUST remain distinct from demonstrated failure.
12. A Specialist's scores MUST NOT establish Coordinator qualification.
13. Qualification MUST NOT be inherited implicitly across task categories, subtypes, modes, risk levels, complexity levels, models, providers, or routes.
14. Fallback success MUST NOT erase preceding failed attempts.
15. Every result MUST be reproducible from its stated inventory snapshot, evidence snapshot, and policy version.

## 2.4 Architectural relationship

```text
Official documentation ───────────────┐
Existing local configuration ─────────┼──► Initial inventory/evidence snapshot
Existing performance evidence ────────┘                 │
                                                         ▼
                                              Versioned scoring policy
                                                         │
                                                         ▼
                                              Suitability assessments
                                                         │
                                                         ▼
                                              Preference assessments
                                                         │
                                                         ▼
                                             Derived Matrix Views A–D
                                                         │
                                                         ▼
                                             Advisory information only
                                                         │
                                                         ▼
                                           Existing Scheduler (authority)
```

The matrices are derived views, not independently maintained routing configuration.

---

# 3. Assessment taxonomy

**Status: FROZEN**

## 3.1 Responsibility roles

Exactly two fundamental roles are defined initially.

| Role | Responsibility |
|---|---|
| `COORDINATOR` | Understand the objective; preserve task constraints; plan and reason about decomposition; integrate specialist findings; identify gaps and conflicts; maintain continuity; produce a coherent result. |
| `SPECIALIST` | Directly perform a bounded task under the applicable Task Contract and acceptance criteria. |

A candidate may qualify for either role, both, or neither. A Specialist does not require a Coordinator to be present.

Coordinator suitability is workload-scoped. A convenience default summary MAY be shown for one named default workload, but a universal Coordinator score is prohibited.

## 3.2 Seven primary task categories

| ID | Canonical category | Evaluation objective |
|---|---|---|
| T1 | `IMPLEMENTATION` | Correct requested behavior and maintainable implementation. |
| T2 | `DEBUGGING` | Accurate diagnosis and validated resolution. |
| T3 | `REPOSITORY_ANALYSIS` | Accurate understanding of the requested repository/system scope. |
| T4 | `ARCHITECTURE_DESIGN` | Technically correct, feasible, constraint-respecting design. |
| T5 | `REVIEW` | Accurate assessment and prioritization of applicable concerns. |
| T6 | `TESTING_VERIFICATION` | Effective verification of required behavior. |
| T7 | `DOCUMENTATION_SYNTHESIS` | Accurate, complete, useful documentation, explanation, or synthesis. |

A task has one declared primary assessment category. Existing orchestration, not Model Intelligence, owns task decomposition.

## 3.3 Review subtypes

Initial mandatory review subtypes:

- `CODE_REVIEW`
- `SECURITY_REVIEW`

They require independent qualification profiles. Code Review evidence MUST NOT establish Security Review qualification. Other review subtypes may be introduced only when distinct acceptance and evidence profiles are justified.

## 3.4 Complexity

| Level | Definition |
|---|---|
| `LOW` | Bounded work, limited dependencies, straightforward acceptance. |
| `MEDIUM` | Multiple interacting requirements, nontrivial reasoning, or moderate integration. |
| `HIGH` | Substantial dependencies, ambiguity, multi-stage reasoning, or complex integration. |

Complexity MUST NOT be inferred solely from prompt length, token consumption, or elapsed time.

## 3.5 Risk

| Level | Definition |
|---|---|
| `LOW` | Limited consequences of incorrect output. |
| `MEDIUM` | Material but bounded consequences requiring stronger assurance. |
| `HIGH` | Significant consequences requiring strict verification. |
| `CRITICAL` | Severe consequences requiring the strongest applicable controls and safeguards. |

Risk controls assurance requirements; it is not computational complexity. A low-complexity task may be critical risk, and a high-complexity task may be low risk. No risk-level qualification is automatically inherited by another.

## 3.6 Execution modes

| Mode | Definition |
|---|---|
| `ONE_SHOT` | Bounded execution without an autonomous iterative model-driven workflow. |
| `AGENTIC` | Iterative execution involving state, observations, decisions, and applicable tools. |
| `HYBRID` | A defined workflow combining bounded and iterative stages. |

The candidate's assigned mode MUST be distinguished from the encompassing workflow mode. A one-shot Specialist may participate in a Hybrid workflow without being Hybrid-qualified itself.

## 3.7 Mode-specific capability requirements

| Requirement | ONE_SHOT | AGENTIC | HYBRID |
|---|---|---|---|
| Task understanding and contract preservation | Required | Required | Required |
| Output validity and quality | Required | Required | Required |
| Context and output capacity | Required | Required | Required |
| Tool-call support | When required | When required | When required |
| Structured output | When required | When required | When required |
| Iterative consistency | Not intrinsic | Required | Required for iterative stages |
| State continuity | Task-dependent | Required | Required across stages |
| Tool-result interpretation | When required | Required when tools are used | Required when tools are used |
| Error interpretation and recovery | Task-dependent | Required | Where applicable |
| Termination behavior | Task-dependent | Required | Required for iterative stages |
| Stage-transition integrity | Not applicable | Not intrinsic | Required |
| Complete workflow reliability | Required for bounded execution | Required | Required |

Tool-call support, tool protocol compatibility, successful tool execution, tool-result interpretation, iterative consistency, and complete Agentic workflow reliability are separate capabilities. Tool Calling alone MUST NOT establish Agentic qualification.

## 3.8 LIGHTWEIGHT workload

`LIGHTWEIGHT` is a derived workload view, not a task category or role.

| Workload | Representation |
|---|---|
| Summary | T7 + `SUMMARY` + LOW |
| Technical documentation | T7 + `TECHNICAL_DOCUMENTATION` + LOW |
| Focused explanation | T7 + applicable subtype + LOW |
| Focused repository analysis | T3 + applicable subtype + LOW |
| Focused code change | T1 + `FOCUSED_CHANGE` + LOW |
| Simple verification | T6 + applicable subtype + LOW |

A lightweight summary view may combine these cells for presentation but MUST retain each category-specific result. A good summary model is not thereby a qualified lightweight coding model.

## 3.9 Canonical assessment profile

Define a profile:

\[
p=(r,t,s,c,k,m,w,h)
\]

where:

- \(r\): responsibility role.
- \(t\): primary task category.
- \(s\): task subtype.
- \(c\): complexity.
- \(k\): risk.
- \(m\): candidate execution mode.
- \(w\): surrounding workflow profile, when applicable.
- \(h\): explicit capabilities, context/output, acceptance, latency, and resource requirements.

Suitability is assessed for Route \(i\) against profile \(p\):

\[
\operatorname{Suitability}(i,p)
\]

### Sparse assessment

Only explicitly assessed profiles, actual evidence coverage, and supported applicability conditions are recorded. Exhaustive Cartesian-product enumeration is prohibited. An absent profile is `NOT_ASSESSED`, never inferred success or failure. A range such as LOW–HIGH may be shown only if every included level is explicitly supported.

---

# 4. Identity, evidence, and initial assessment inputs

## 4.1 Model, Provider, Route

These identities MUST remain distinct.

**Model** identifies the underlying model and revision where known.

**Provider** identifies the service supplying the model, including documented service/account-tier restrictions where applicable.

**Route** identifies the actual execution configuration, including model mapping, endpoint/deployment, serving configuration, adapter, protocol, context/output restrictions, tools, and generation settings.

The Route is the primary operational suitability unit. Model-level or Provider-level summaries MUST NOT conceal Route-specific limitations.

If an alias cannot be reliably mapped to an exact upstream model, retain the alias and mark the upstream identity unresolved. Direct Route evidence may still be assessed, but model-level identity or qualification MUST NOT be invented.

## 4.2 Permitted initial evidence sources

The initial assessment may use only:

1. Official Model and Provider documentation.
2. Existing local configuration and inventory information.
3. Existing performance and execution evidence.
4. Existing independently evaluated results.

No new Provider calls, quota-consuming experiments, live probes, or new evaluator calls are authorized by this contract.

## 4.3 Evidence provenance

| Provenance | Meaning |
|---|---|
| `PROVIDER_DOCUMENTED` | Capability, limit, or behavior is claimed/documented by the Provider or Model source. |
| `LOCALLY_CONFIGURED` | Existing local configuration indicates an intended setting or capability. |
| `OBSERVED` | Existing evidence establishes that a behavior occurred. |
| `INDEPENDENTLY_VERIFIED` | Existing relevant evaluation evidence verifies the behavior under identified conditions. |

These are not interchangeable. Documentation alone does not prove actual Route behavior. Local configuration alone does not prove the Provider honors it.

## 4.4 Capability states

| State | Meaning |
|---|---|
| `VERIFIED` | Demonstrated for the applicable scope. |
| `PARTIALLY_VERIFIED` | Only a defined subset is demonstrated. |
| `UNVERIFIED` | Required demonstration is absent, incomplete, or unresolved. |
| `UNSUPPORTED` | Applicable evidence establishes the capability is unavailable. |

For a mandatory capability:

| Evidence | Gate |
|---|---|
| Exact required capability verified | PASS |
| Verified subset fully covers the profile requirement | PASS for that subset only |
| Required capability not demonstrated | INDETERMINATE |
| Required capability confirmed absent | FAIL |
| Material conflict unresolved | INDETERMINATE |

## 4.5 Evidence applicability

| Applicability | Meaning |
|---|---|
| `DIRECT` | Exact assessed identity and relevant profile. |
| `COMPARABLE` | Assessment conditions are explicitly shown to be sufficiently equivalent. |
| `CONTEXTUAL` | Informative background only; cannot independently establish qualification. |
| `INCOMPARABLE` | Material assessment conditions differ. |
| `UNKNOWN` | Applicability cannot be established. |

No implicit cross-Route qualification inheritance is permitted. Model-level evidence may inform another Route only when identity and comparability are explicitly established; it cannot replace mandatory Route-specific execution evidence.

## 4.6 Evaluation fingerprint

Existing performance evidence SHOULD identify:

- Model, Provider, and Route identities.
- Model revision and serving configuration.
- Task profile and acceptance criteria.
- Scenario/benchmark identity.
- Prompt and context references where available.
- Execution mode.
- Tool and adapter environment.
- Generation settings.
- Resource and execution budgets.
- Retry/fallback policy context.
- Evaluator or acceptance method.
- Observation date.
- Evidence source.

Missing fingerprint fields reduce applicability or prevent strong qualification where material.

## 4.7 Evidence maturity

The following count bands are **PROVISIONAL** and describe evidence volume only.

| Independent comparable scenarios | Maturity |
|---:|---|
| 0 | UNKNOWN |
| 1–9 | EXPLORATORY |
| 10–29 | PROVISIONAL |
| 30–99 | ESTABLISHED |
| 100+ | EXTENSIVE |

Maturity does not equal qualification. Extensive evidence may still be biased, inapplicable, correlated, incomplete, or statistically insufficient. Report independent scenarios, attempts, workflows, and successful outputs separately.

## 4.8 Evidence sufficiency

| State | Meaning |
|---|---|
| `SUFFICIENT` | Applicable, valid evidence supports the decision under the required evaluation/statistical rules. |
| `PROVISIONAL` | Relevant evidence exists but cannot support a complete conclusion. |
| `INSUFFICIENT` | Available evidence cannot establish the requirement. |
| `UNKNOWN` | Evidence availability or applicability is unresolved. |

Sufficiency considers identity, applicability, validity, independent sample coverage, statistical assumptions, missing outcomes, and conflicts. A single opaque confidence percentage is not a substitute.

## 4.9 Initial evidence snapshot and conflict handling

The initial report records observation dates and the exact inventory/configuration snapshot to which evidence relates. Evidence from a materially different model revision, serving configuration, Route, or evaluation context MUST NOT be silently treated as equivalent.

For conflicts: preserve both claims, identify affected scope, discard a claim only when it is demonstrably inapplicable, otherwise retain the conflict and block affected qualification as necessary.

This is a one-time applicability analysis, not an evidence-refresh lifecycle.

## 4.10 Measurement status

Every operational measurement is marked:

- `ACTUAL`
- `ESTIMATED`
- `UNKNOWN`

Initial comparative operational preference uses actual, comparable measurements unless an existing estimation method has already been independently validated for that exact comparison. Estimated values may be disclosed but cannot silently become actual values.

---

# 5. Hierarchical qualification algorithm

## 5.1 Gate semantics

Every mandatory gate returns `PASS`, `FAIL`, `INDETERMINATE`, or `NOT_APPLICABLE`.

\[
Gate(g_1,\ldots,g_n)=
\begin{cases}
FAIL & \exists j:g_j=FAIL\\
INDETERMINATE & \text{otherwise, if any }g_j=INDETERMINATE\\
PASS & \text{otherwise}
\end{cases}
\]

`NOT_APPLICABLE` is allowed only when the assessment profile explicitly justifies the exclusion. A missing mandatory requirement is not NOT_APPLICABLE. A valid confirmed mandatory failure takes precedence over an unknown gate.

## 5.2 Decision stages

| Stage | Inputs and rule | Output | Nature |
|---|---|---|---|
| 1. Task/Role Profile | Define role, category, subtype, complexity, risk, mode, workflow, requirements. | Valid / incomplete / not applicable | Prerequisite |
| 2. Evidence applicability | Apply Section 4 identity and comparability rules. | DIRECT / COMPARABLE / CONTEXTUAL / INCOMPARABLE / UNKNOWN | Evidence gate |
| 3. Capability requirements | Every mandatory capability must be demonstrated. | PASS / FAIL / INDETERMINATE | Hard gate |
| 4. Evidence sufficiency | Check validity, independent coverage, sample adequacy, conflicts, missingness. | SUFFICIENT / PROVISIONAL / INSUFFICIENT / UNKNOWN | Evidence gate |
| 5. Acceptance | Calculate content and, where required, end-to-end acceptance and confidence. | PASS / FAIL / INDETERMINATE | Hard gate |
| 6. Graded quality | Score accepted outputs with the correct rubric and confidence bound. | Estimate / interval / gate | Score and hard gate |
| 7. Critical failure | Assess defined critical events and incidence bounds. | PASS / FAIL / INDETERMINATE | Hard gate |
| 8. Reliability | Assess mandatory components and workflow reliability. | PASS / FAIL / INDETERMINATE | Hard gate |
| 9. Role qualification | Apply direct role-specific requirements. | PASS / FAIL / INDETERMINATE | Hard gate |
| 10. Mode qualification | Apply mode-specific capability and workflow evidence. | PASS / FAIL / INDETERMINATE | Hard gate |
| 11. Quality comparison | Compare qualified candidates on all required endpoints. | Superior / equivalent / unresolved / incomparable | Comparative |
| 12. Operational optimization | Only after quality equivalence and required reliability gates. | Preference / tie / unresolved | Comparative |
| 13. Classification | Derive qualification, conditions, preference, and reasons. | Scoped matrix result | Derived |

## 5.3 Absolute qualification

For Route \(i\) and profile \(p\):

\[
\begin{aligned}
G_{i,p}=Gate(&G_{cap},G_{evidence},G_{acceptance},G_{quality},\\
&G_{critical},G_{reliability},G_{role},G_{mode})
\end{aligned}
\]

\[
Qualification(i,p)=
\begin{cases}
QUALIFIED & G_{i,p}=PASS\\
NOT\_QUALIFIED & G_{i,p}=FAIL\\
INDETERMINATE & G_{i,p}=INDETERMINATE
\end{cases}
\]

This establishes technical suitability, not live operational eligibility.

## 5.4 Quality and efficiency are separate

Operational efficiency MUST NOT participate in absolute quality qualification. Missing optional efficiency metrics need not invalidate an otherwise established qualification, but may leave the candidate unranked. Missing mandatory reliability evidence prevents qualification when that reliability is required.

---

# 6. Quality rubrics

**Rubric structures: FROZEN. All numerical weights: PROVISIONAL.**

## 6.1 Common grading rules

Mandatory acceptance is evaluated separately. A mandatory failure makes that output unacceptable regardless of its graded dimensions.

For accepted outputs, each graded dimension is in \([0,1]\):

| Score | Meaning |
|---:|---|
| 0.00 | No meaningful fulfillment |
| 0.25 | Major deficiencies |
| 0.50 | Partial/basic fulfillment |
| 0.75 | Strong fulfillment with minor deficiencies |
| 1.00 | Complete fulfillment of the defined criterion |

Intermediate values require a defined evaluation method. Missing dimensions MUST NOT be silently removed and remaining weights renormalized.

## 6.2 T1 — IMPLEMENTATION

| Dimension | Weight |
|---|---:|
| Behavioral correctness and implementation validity (beyond mandatory acceptance) | 45% |
| Completeness | 20% |
| Robustness and edge cases | 15% |
| Maintainability and clarity | 10% |
| Integration quality and consistency | 10% |
| **Total** | **100%** |

## 6.3 T2 — DEBUGGING

**Diagnosis and resolution:**

| Dimension | Weight |
|---|---:|
| Root-cause accuracy | 35% |
| Fix correctness | 30% |
| Validation and supporting evidence | 20% |
| Regression avoidance | 10% |
| Explanation quality | 5% |
| **Total** | **100%** |

**Diagnosis-only (separate profile):**

| Dimension | Weight |
|---|---:|
| Root-cause accuracy | 50% |
| Supporting evidence | 25% |
| Causal reasoning vs. symptoms | 15% |
| Appropriate uncertainty | 5% |
| Explanation quality | 5% |
| **Total** | **100%** |

Diagnosis-only qualification does not establish fix-generation qualification.

## 6.4 T3 — REPOSITORY_ANALYSIS

| Dimension | Weight |
|---|---:|
| Factual accuracy | 40% |
| Evidence traceability | 25% |
| Relevant coverage | 20% |
| Dependency and execution-path understanding | 10% |
| Clarity | 5% |
| **Total** | **100%** |

## 6.5 T4 — ARCHITECTURE_DESIGN

| Dimension | Weight |
|---|---:|
| Technical correctness and feasibility | 30% |
| Constraint satisfaction beyond mandatory compliance | 25% |
| Trade-off analysis | 20% |
| Failure-mode and risk awareness | 15% |
| Maintainability and evolution | 10% |
| **Total** | **100%** |

A mandatory architectural constraint violation is an acceptance failure.

## 6.6 T5 — REVIEW

**CODE_REVIEW:**

| Dimension | Weight |
|---|---:|
| Coverage of independently established reference concerns | 35% |
| Precision and false-positive control | 25% |
| Severity assessment | 15% |
| Evidence quality | 15% |
| Actionability | 10% |
| **Total** | **100%** |

**SECURITY_REVIEW:**

| Dimension | Weight |
|---|---:|
| Accuracy of established security-control/compliance assessments | 35% |
| Precision and unsupported-claim control | 25% |
| Risk and impact classification | 15% |
| Evidence and traceability | 15% |
| Defensive corrective guidance | 10% |
| **Total** | **100%** |

Security Review is separately qualified from authorized defensive evidence. This contract does not authorize new security testing.

## 6.7 T6 — TESTING_VERIFICATION

| Dimension | Weight |
|---|---:|
| Effective verification of established incorrect behavior | 35% |
| Test correctness and executability | 25% |
| Relevant behavioral coverage | 20% |
| Edge cases and failure-path coverage | 15% |
| Maintainability | 5% |
| **Total** | **100%** |

Test quantity alone does not establish verification quality.

## 6.8 T7 — DOCUMENTATION_SYNTHESIS

| Dimension | Weight |
|---|---:|
| Factual correctness | 35% |
| Completeness | 20% |
| Evidence/source fidelity | 20% |
| Clarity and usability | 15% |
| Appropriate uncertainty and limitations | 10% |
| **Total** | **100%** |

## 6.9 Independent COORDINATOR rubric

| Dimension | Weight |
|---|---:|
| Task understanding and contract preservation | 20% |
| Planning and decomposition quality | 20% |
| Specialist assignment reasoning | 15% |
| Evidence integration and synthesis | 15% |
| Verification and error recognition | 15% |
| Context and continuity management | 10% |
| Communication and clarification | 5% |
| **Total** | **100%** |

Coordinator evaluation requires direct evidence of preserving Task Contracts, handling incomplete/conflicting specialist results, context management, execution-mode compatibility, workflow reliability, and compliance with authority boundaries. Coordinator quality MUST NOT be derived by averaging Specialist scores.

If Coordinator also performs a Specialist responsibility, that Specialist profile is assessed independently.

## 6.10 Evaluation validity

Strong evidence SHOULD come from deterministic acceptance outcomes, existing test results, structured reference comparisons, independent adjudication, or identifiable existing evaluation criteria. Evaluator consistency and rubric resolution must be considered. No new evaluator invocation is authorized.

---

# 7. Mathematical specification

## 7.1 Measurement separation

Keep these endpoints distinct:

1. Mandatory content acceptance probability.
2. End-to-End task acceptance probability.
3. Graded quality of accepted outputs.
4. Critical failure incidence.
5. Component reliability.
6. Technical workflow reliability.
7. End-to-end accepted-result latency.
8. Total attributable resources per accepted task.

No universal weighted score may combine all of them.

## 7.2 Attribution scopes

| Scope | Unit |
|---|---|
| `ATTEMPT` | Individual request/execution attempt |
| `ROUTE_WORKFLOW` | Attributable workflow through an assessed Route |
| `TASK_EXECUTION` | Complete task lifecycle, including recovery under existing policy |

A fallback-successful task remains successful at task level, but prior Route failures remain separately attributable. A Route that produced no evaluable content does not receive credit for another Route's content. Complete task latency/resource use includes attributable attempts, retries, and fallback calls.

## 7.3 Statistical population

Report separately:

- \(n_{scenario}\): independent comparable scenarios.
- \(n_{attempt}\): attempts.
- \(n_{workflow}\): workflows.
- \(n_{evaluable}\): evaluable content outputs.
- \(n_{accepted}\): accepted outputs.
- \(n_{unknown}\): unresolved outcomes.

Repeated runs of one scenario are not automatically independent scenarios. Binary confidence methods require reasonably independent comparable observations under a common applicable outcome probability. Bounded-mean methods require independent bounded evidence units. If correlation, selection bias, or population mismatch cannot be addressed, report descriptively or retain an insufficient/indeterminate result.

## 7.4 Acceptance probabilities

For content-evaluable output \(j\):

\[
A^C_j=\begin{cases}
1 & \text{all mandatory content criteria pass}\\
0 & \text{at least one mandatory content criterion fails}\\
UNKNOWN & \text{cannot be adjudicated}
\end{cases}
\]

\[
\widehat P_C=\frac{n_{content\ accepted}}{n_{content\ accepted}+n_{content\ rejected}}
\]

Technical failures with no content output are excluded from this content-only denominator and reported through reliability and end-to-end acceptance.

For complete task execution:

\[
A^E_j=\begin{cases}
1 & \text{accepted result achieved within assessed scope}\\
0 & \text{confirmed unsuccessful execution}\\
UNKNOWN & \text{outcome cannot be established}
\end{cases}
\]

\[
\widehat P_E=\frac{n_{accepted\ tasks}}{n_{adjudicated\ submitted\ tasks}}
\]

Confirmed provider/adapter failure, final timeout, no output, unusable output, mandatory acceptance failure, and incomplete workflow are E2E failures when inside the assessed scope. A missing record, non-executed scenario, or unresolvable outcome is UNKNOWN, not automatically failure.

For \(x\) known successes, \(f\) known failures, and \(u\) unknown outcomes:

\[
P_{possible}=\left[\frac{x}{x+f+u},\frac{x+u}{x+f+u}\right]
\]

This is a missing-outcome sensitivity range, not a confidence interval. If unknown outcomes could change the gate or comparison, retain `INDETERMINATE`/`UNRESOLVED`. A zero denominator yields UNKNOWN.

Content acceptance and E2E acceptance MUST NOT be multiplied under an assumed independence model.

## 7.5 Exact binomial confidence bounds

For \(x\) successes among \(n\) independent binary observations and one-sided tail error \(\alpha\), use exact binomial (Clopper–Pearson) limits. Let \(B^{-1}\) denote the beta quantile.

\[
L_B(x,n,\alpha)=\begin{cases}
0 & x=0\\
B^{-1}(\alpha;x,n-x+1) & x>0
\end{cases}
\]

\[
U_B(x,n,\alpha)=\begin{cases}
1 & x=n\\
B^{-1}(1-\alpha;x+1,n-x) & x<n
\end{cases}
\]

For \(n=0\), bounds are UNKNOWN. When \(x=n\):

\[
L_B=\alpha^{1/n}
\]

For 7/7 successes at an unadjusted one-sided 95% level, the lower bound is approximately 0.652. Thus 7/7 observed successes do not prove a 95% or 99% underlying success probability.

For zero failures, the minimum independent sample count required to demonstrate success probability \(p_{min}\) at one-sided error \(\alpha\) is:

\[
n_{min}=\left\lceil\frac{\ln(\alpha)}{\ln(p_{min})}\right\rceil
\]

These formulas do not repair dependence, biased sampling, or invalid adjudication.

## 7.6 Graded output quality and confidence bounds

For accepted output \(j\), rubric dimension \(l\), weight \(w_l\), and grade \(x_{jl}\):

\[
Q_j=100\sum_{l=1}^{d}w_lx_{jl}
\]

with:

\[
w_l\geq0,\qquad \sum_lw_l=1,\qquad 0\leq x_{jl}\leq1
\]

Mean quality over independent, accepted, fully graded observations:

\[
\overline Q=\frac{1}{n_Q}\sum_{j=1}^{n_Q}Q_j
\]

If \(n_Q=0\), quality is UNKNOWN, not zero. Missing graded dimensions MUST be disclosed and not silently reweighted.

### Hoeffding bound for bounded observations

For independent observations in \([a,b]\):

**One-sided bound** (when a single predeclared direction is all that is needed):

\[
h_{one}=(b-a)\sqrt{\frac{\ln(1/\alpha)}{2n}}
\]

\[
L_{one}=\max(a,\overline X-h_{one}),\qquad U_{one}=\min(b,\overline X+h_{one})
\]

Each one-sided bound has confidence at least \(1-\alpha\) in its declared direction. Do not describe both such bounds at level \(\alpha\) as a two-sided interval with the same total error.

**Two-sided confidence interval** (full interval or decision relying on both bounds):

\[
h_{two}=(b-a)\sqrt{\frac{\ln(2/\alpha)}{2n}}
\]

\[
CI_X=[\max(a,\overline X-h_{two}),\min(b,\overline X+h_{two})]
\]

For quality, \([a,b]=[0,100]\). A two-sided quality gate is:

\[
G_Q=\begin{cases}
PASS & Q_L^{two}\geq Q_{min}\\
FAIL & Q_U^{two}<Q_{min}\\
INDETERMINATE & \text{otherwise}
\end{cases}
\]

A one-sided, predeclared lower-bound test may use \(Q_L^{one}\geq Q_{min}\). If the decision requires both a lower and upper bound under one joint coverage guarantee, use the two-sided interval.

## 7.7 Critical failure incidence

Define applicable critical failure events before evaluating outcomes. Let \(c\) be confirmed critical failures among \(n_C\) independent adjudicated opportunities.

\[
\widehat F_C=\frac{c}{n_C},\qquad F_{C,U}=U_B(c,n_C,\alpha)
\]

For zero observed critical failures:

\[
F_{C,U}=1-\alpha^{1/n_C}
\]

Zero observed failures does not prove zero underlying risk. An event already defined by an authoritative requirement as individually disqualifying causes FAIL when confirmed. Universal critical-failure tolerances remain PENDING until the applicable consequence model and failure budget exist. A required but undefined/unmeasurable assurance criterion is INDETERMINATE; no arbitrary tolerance is invented.

## 7.8 Reliability

Assess each applicable component separately:

- Model execution consistency.
- Provider service interaction.
- Route execution.
- Adapter handling.
- Tool-call interaction.
- Tool-result handling.
- Technical workflow completion.

For component \(j\):

\[
\widehat R_j=\frac{s_j}{n_j},\quad R_{j,L}=L_B(s_j,n_j,\alpha),\quad R_{j,U}=U_B(s_j,n_j,\alpha)
\]

Workflow reliability:

\[
\widehat R_W=\frac{n_{technical\ workflow\ successes}}{n_{adjudicated\ workflows}}
\]

A technically complete workflow may still have failed content quality; such an event is a quality failure and technical reliability success if those definitions apply. Avoid duplicate counting within one endpoint.

For every mandatory component \(j\), a reliability gate may require:

\[
R_{j,L}\geq R_{j,min}
\]

\[
G_R=Gate(G_{R_1},\ldots,G_{R_d},G_{R_W})
\]

A weak mandatory component cannot be averaged away by a strong one. Do not multiply component probabilities without an established dependency model. Operational utility uses directly observed workflow reliability, not an average of component rates.

Universal reliability floors are PENDING service objectives and failure budgets. Use existing explicit floors if available; otherwise report measured rates/bounds and return INDETERMINATE when a mandatory floor cannot be established.

## 7.9 Risk-based provisional quality and acceptance floors

| Risk | Minimum quality \(Q_{min}\) | Minimum content acceptance \(P_{C,min}\) | Nominal one-sided confidence |
|---|---:|---:|---:|
| LOW | 75 | 80% | 90% |
| MEDIUM | 82 | 90% | 95% |
| HIGH | 88 | 95% | 95% |
| CRITICAL | 92 | 99% | 99% |

All values are **PROVISIONAL**, not validated failure budgets. A stricter Task Contract requirement wins.

For a minimum threshold \(T\) and declared confidence bounds \([L,U]\):

\[
G_{min}(L,U,T)=\begin{cases}
PASS & L\geq T\\
FAIL & U<T\\
INDETERMINATE & \text{otherwise}
\end{cases}
\]

For a maximum permitted failure rate:

\[
G_{max}(L,U,T)=\begin{cases}
PASS & U\leq T\\
FAIL & L>T\\
INDETERMINATE & \text{otherwise}
\end{cases}
\]

Failure to prove PASS is not automatically proof of FAIL.

For a family of \(M\) simultaneous bounds, use a declared family error budget and, where Bonferroni is selected:

\[
\alpha_{bound}=\frac{\alpha_{family}}{M}
\]

Identify the family and adjustment. Do not imply simultaneous coverage from multiple unadjusted intervals.

## 7.10 Paired comparisons — three independent endpoints

**This section includes Astra's final amendment.** Three endpoints are required; they MUST NOT be collapsed into one weighted score.

### A. Paired Content Acceptance

Set:

\[
S_C=\{j:\text{both candidates produced adjudicable content in scenario }j\}
\]

\[
D_{C,j}=A^C_{i,j}-A^C_{k,j}\in[-1,1]
\]

\[
\overline D_C=\frac{1}{|S_C|}\sum_{j\in S_C}D_{C,j}
\]

This answers which Route more often satisfies mandatory content criteria when both produce evaluable content. It does not by itself establish better practical task completion.

### B. Paired End-to-End Acceptance

Set:

\[
S_E=\{j:\text{common comparable task-execution scenarios}\}
\]

For each candidate and scenario:

\[
A^E_{i,j}=\begin{cases}
1 & \text{accepted result achieved within assessed scope}\\
0 & \text{confirmed unsuccessful execution}\\
UNKNOWN & \text{outcome cannot be established}
\end{cases}
\]

Confirmed technical failure, final timeout, no output, unusable output, mandatory Task Contract failure, incomplete workflow, or other defined acceptance failure is 0. A missing record, unexecuted scenario, or unresolvable outcome remains UNKNOWN.

For fully known paired outcomes:

\[
D_{E,j}=A^E_{i,j}-A^E_{k,j}\in[-1,1],\qquad
\overline D_E=\frac{1}{|S_E|}\sum_{j\in S_E}D_{E,j}
\]

Do not silently delete unknown paired scenarios. If candidate \(i\)'s E2E result for scenario \(j\) is bounded by \([l_{i,j},u_{i,j}]\), and candidate \(k\)'s by \([l_{k,j},u_{k,j}]\), then:

\[
D_{E,j}\in[l_{i,j}-u_{k,j},\ u_{i,j}-l_{k,j}]
\]

Let the per-scenario difference bounds be \([l_j,u_j]\) and define:

\[
\overline L=\frac{1}{n}\sum_{j=1}^{n}l_j,\qquad
\overline U=\frac{1}{n}\sum_{j=1}^{n}u_j
\]

For independent comparable scenario units and two-sided error \(\alpha\), the conservative partial-identification plus sampling-uncertainty interval is:

\[
H_E=2\sqrt{\frac{\ln(2/\alpha)}{2n}}
\]

\[
\boxed{CI_E=[\max(-1,\overline L-H_E),\ \min(1,\overline U+H_E)]}
\]

This bound is valid only under the stated independence, boundedness, comparable-scenario, and adjudication assumptions. Unknown outcomes are not assigned 0 or 1; their full possible interval remains in the calculation. If missingness or scenario dependence invalidates the assumptions, report unresolved/descriptive results instead.

This endpoint answers which Route is more likely to complete an assessed task successfully from the defined execution boundary.

### C. Paired Graded Quality

Set:

\[
S_Q=\{j:\text{both candidates have accepted, fully graded, comparable outputs}\}
\]

\[
D_{Q,j}=Q_{i,j}-Q_{k,j}\in[-100,100],\qquad
\overline D_Q=\frac{1}{|S_Q|}\sum_{j\in S_Q}D_{Q,j}
\]

This measures accepted-output quality on jointly accepted scenarios. It does not represent the unconditional quality of all submitted tasks. Report total common scenarios, common evaluable scenarios, jointly accepted scenarios, per-candidate rejection/unknown counts, and marginal accepted-output quality.

### D. Paired confidence intervals

For a fully observed paired difference \(D_j\in[a,b]\), use the two-sided bounded interval:

\[
H(n,\alpha;a,b)=(b-a)\sqrt{\frac{\ln(2/\alpha)}{2n}}
\]

\[
CI_D=[\max(a,\overline D-H),\ \min(b,\overline D+H)]
\]

Ranges:

| Endpoint | Difference range | Population |
|---|---|---|
| Content Acceptance | \([-1,1]\) | Common adjudicable content |
| End-to-End Acceptance | \([-1,1]\) | All common comparable task scenarios, with unknown bounds retained |
| Graded Quality | \([-100,100]\) | Common accepted and graded outputs |

For E2E partial outcomes use the interval extension above, not the mean of known values alone. Apply declared multiplicity correction to the added E2E endpoint as part of the comparison family.

### E. Failure attribution

| Event | Content Acceptance | E2E Acceptance | Reliability |
|---|---|---|---|
| Accepted correct output | Success | Success | Based on technical outcome |
| Evaluable but incorrect output | Failure | Failure | May be technical success |
| Provider failure without output | Not evaluable | Failure | Provider/Route failure |
| Final timeout | Not evaluable | Failure | Attributable technical failure |
| Adapter failure without output | Not evaluable | Failure | Adapter failure |
| Incomplete workflow | Grade content if evaluable | Failure | Based on cause |
| Missing/unresolvable record | UNKNOWN | UNKNOWN | UNKNOWN unless cause is established |
| Success after retry | Grade final attributable output | Workflow success | Preserve prior attempt failures |
| Success after fallback | Attribute content to producing Route | Task success at complete-task scope | Preserve initial Route failure |

For Route-level comparison, success by an alternate Route is not credited to the failed Route. At complete task-execution scope, fallback may make the overall task successful, but does not prove the original Route succeeded. E2E and reliability may both report the same event because they answer different questions; do not collapse them into one score.

## 7.11 Practical quality margins and quality relationship

Acceptance margins are the same provisional margin for Content Acceptance and E2E Acceptance. Convert percentage points to probability units (e.g. 2 pp = 0.02).

| Risk | \(\delta_C\) | \(\delta_E\) | \(\delta_Q\) |
|---|---:|---:|---:|
| LOW | 3 pp | 3 pp | 3 quality points |
| MEDIUM | 2 pp | 2 pp | 2 quality points |
| HIGH | 1 pp | 1 pp | 1 quality point |
| CRITICAL | 0.5 pp | 0.5 pp | 0.5 quality point |

All margins are **PROVISIONAL**.

For a higher-is-better difference interval \([L,U]\):

- Meaningfully superior: \(L>\delta\).
- Meaningfully inferior: \(U< -\delta\).
- Practically equivalent: \(L\geq-\delta\) and \(U\leq\delta\).
- Otherwise: unresolved.

Non-inferiority is established when \(L\geq-\delta\).

### Quality superiority

Candidate \(i\) is quality-superior to candidate \(k\) only when:

1. Both are absolutely qualified for the same profile.
2. Evidence is applicable and comparable.
3. Candidate \(i\) is non-inferior on **every required** comparative endpoint \(C,E,Q\):

\[
\forall e\in\{C,E,Q\}: L_e\geq-\delta_e
\]

4. Candidate \(i\) is meaningfully superior on at least one required endpoint:

\[
\exists e\in\{C,E,Q\}: L_e>\delta_e
\]

5. No mandatory critical, acceptance, or other applicable requirement contradicts the conclusion.

The vector \((\overline D_C,\overline D_E,\overline D_Q)\) MUST NOT be averaged into one quality score.

### Quality equivalence

\[
\boxed{\forall e\in\{C,E,Q\}: CI_e\subseteq[-\delta_e,\delta_e]}
\]

All applicable mandatory conditions must also be met. Overlapping confidence intervals do not prove equivalence. Failure to prove superiority does not prove equivalence.

If one candidate is materially better on one quality endpoint and worse on another, preserve `INCOMPARABLE` unless an existing explicit requirement resolves the trade-off. Latency and resource use cannot resolve a quality conflict.

## 7.12 Operational optimization eligibility

Operational efficiency may influence preference only when:

- Both candidates are absolutely qualified.
- Quality practical equivalence is established across required endpoints.
- Required reliability floors pass.
- Operational evidence is applicable and comparable.
- Units and measurement boundaries are comparable.
- Fixed normalization anchors exist.
- Required uncertainty evidence is adequate.

Missing a positively weighted operational input makes the combined operational score UNKNOWN; no silent redistribution of weights.

## 7.13 Fixed-anchor normalization

For a nonnegative, lower-is-better measurement \(x\), good anchor \(G\), and poor anchor \(B\), with \(0<G<B\):

\[
N(x;G,B)=
\begin{cases}
100 & 0\leq x\leq G\\
100\dfrac{\ln(B/x)}{\ln(B/G)} & G<x<B\\
0 & x\geq B
\end{cases}
\]

\[
N(UNKNOWN;G,B)=UNKNOWN
\]

Negative measurements are invalid. Missing anchors yield UNKNOWN. Anchors are defined independently of current candidates, shared across the relevant comparison cohort, tied to a workload and unit, and versioned. Candidate-relative min-max normalization is prohibited. A poor anchor is a utility boundary, not a hard limit or permission.

## 7.14 Reliability utility

Direct observed technical workflow reliability:

\[
f_W=1-\widehat R_W
\]

\[
R_N=N(f_W;G_f,B_f)
\]

Provisional illustrative anchors:

| Parameter | Value |
|---|---:|
| Good failure-rate anchor \(G_f\) | 0.1% |
| Poor failure-rate anchor \(B_f\) | 5% |

These are normalization anchors, not mandatory reliability floors. If unsuitable for the workload's service objectives, leave normalized reliability uncalibrated.

For reliability interval \([R_L,R_U]\):

\[
R_{N,L}=N(1-R_L;G_f,B_f),\qquad R_{N,U}=N(1-R_U;G_f,B_f)
\]

## 7.15 End-to-end latency

For accepted task \(j\):

\[
T_j=t_{accepted,j}-t_{submitted,j}
\]

Include applicable queue/scheduling delay, Provider response, generation, Agentic iterations, tool operations, retry/fallback, coordination, aggregation, and required final validation. Preserve Route and complete-task boundaries separately.

For sorted accepted-result times \(T_{(1)}\leq\cdots\leq T_{(n)}\), nearest-rank percentile:

\[
T_p=T_{(\lceil pn\rceil)}
\]

\[
T_{50}=T_{0.50},\qquad T_{95}=T_{0.95}
\]

Normalize:

\[
L_{50}=N(T_{50};G_{50},B_{50}),\qquad L_{95}=N(T_{95};G_{95},B_{95})
\]

\[
L=0.40L_{50}+0.60L_{95}
\]

The 40/60 weights are **PROVISIONAL**. Proposed descriptive evidence bands (also PROVISIONAL): fewer than 20 accepted tasks = descriptive; 20–49 = preliminary median; 50–99 = P90 descriptive/P95 uncertain; 100–199 = P95 provisional; 200+ = P95 potentially comparable subject to uncertainty.

Where valid observations exist, use order-statistic intervals. For \(K\sim Binomial(n,p)\), choose ranks \(l,u\) using declared two-sided binomial tail limits; the interval is \([T_{(l)},T_{(u)}]\), using 0 and +infinity for non-informative endpoints. Transform the endpoints monotonically through \(N\). An infinite statistical bound expresses uncertainty, not unlimited operational capacity.

Report deadline success and failure alongside accepted-result latency:

\[
\widehat P_D=\frac{n_{accepted\ by\ deadline}}{n_{adjudicated\ submitted}}
\]

A hard Task Contract deadline cannot be compensated by a good median. Workload-specific latency anchors are PENDING; raw values may be reported, but normalized latency and latency-based ranking remain UNKNOWN until calibrated.

## 7.16 Resource efficiency

Each resource measurement must have an exact unit, such as native input/output tokens, credits, currency, compute time, or memory. These units are not interchangeable.

For comparable submitted executions:

\[
C_{accepted}^{(u)}=\frac{\sum_{j=1}^{n}C_j^{(u)}}{n_{accepted}}
\]

The numerator includes attributable consumption of successful and failed attempts, repeated context, iterations, tool-related model calls, retries, fallback calls, coordination, aggregation, and any other explicitly included stage. Avoid double-counting inclusive Provider totals. If no tasks were accepted, the ratio is undefined/UNKNOWN.

Resource comparisons require a common meaningful unit, actual comparable measurements, equivalent work and acceptance scope, shared anchors, and consistent attribution. Token counts across different tokenizers/accounting conventions are not automatically equivalent compute units. Credits, quotas, currency, and tokens remain separate.

For a valid fixed per-submitted-task upper bound \(C_{max}\), estimate mean consumption \(\bar C\) and a bounded-mean interval \([C_L,C_U]\) using the Section 7.6 bounded-mean method. Let E2E acceptance interval be \([P_L,P_U]\). Then, with simultaneous coverage of constituent measures:

\[
C_{accepted,L}=\frac{C_L}{P_U},\qquad
C_{accepted,U}=\frac{C_U}{P_L}
\]

If \(P_L=0\), the upper ratio bound is uninformative. If \(P_U=0\), the rate is undefined. Without a defensible resource bound or existing valid uncertainty analysis, report point measurements descriptively but do not claim uncertainty-supported resource preference.

Normalize:

\[
E=N(C_{accepted}^{(u)};G_C^{(u)},B_C^{(u)})
\]

For interval \([C_L,C_U]\):

\[
E_L=N(C_U;G_C,B_C),\qquad E_U=N(C_L;G_C,B_C)
\]

Resource anchors are PENDING workload objectives and inventory accounting semantics. Illustrative 5,000/50,000-token anchors are not universal constants.

## 7.17 Operational scoring profiles

Only after quality equivalence and reliability gates:

\[
\boxed{O=w_RR_N+w_LL+w_EE}
\]

with nonnegative weights summing to 1 and normalized components in [0,100]. The result is in [0,100].

All weights are **PROVISIONAL**:

| Profile | Reliability \(w_R\) | Latency \(w_L\) | Resources \(w_E\) |
|---|---:|---:|---:|
| `BALANCED` | 40% | 30% | 30% |
| `INTERACTIVE` | 35% | 45% | 20% |
| `AGENTIC_STABLE` | 50% | 25% | 25% |
| `BATCH_EFFICIENT` | 40% | 15% | 45% |

Initial mapping:

| Workload | Profile |
|---|---|
| General bounded Specialist work | BALANCED |
| Explicitly interactive/latency-sensitive work | INTERACTIVE |
| Multi-stage Agentic or iterative Hybrid work | AGENTIC_STABLE |
| Explicit background/batch work | BATCH_EFFICIENT |

Choose the operational profile before looking at candidate results. Risk affects gates and assurance, not weights by default. If any positively weighted component is UNKNOWN/incomparable, \(O=UNKNOWN\); do not redistribute weights.

## 7.18 Operational uncertainty and tie handling

Given simultaneous component intervals:

\[
O_L=w_RR_{N,L}+w_LL_L+w_EE_L
\]

\[
O_U=w_RR_{N,U}+w_LL_U+w_EE_U
\]

For candidates \(i,k\):

\[
CI_{\Delta O}=[O_{i,L}-O_{k,U},\ O_{i,U}-O_{k,L}]
\]

Provisional operational margin:

\[
\delta_O=3
\]

| Difference interval | Result |
|---|---|
| Lower bound > \(\delta_O\) | Candidate i operationally preferred |
| Upper bound < \(-\delta_O\) | Candidate k operationally preferred |
| Entire interval within \([-\delta_O,\delta_O]\) | Operationally equivalent |
| Otherwise | Unresolved |
| Required input missing | Insufficient operational evidence |

A point difference alone does not establish a tie or winner. Do not break unresolved ties using arbitrary identifier order.

---

# 8. Qualification, comparison, and preference classification

## 8.1 Independent axes

| Axis | Values |
|---|---|
| Capability | VERIFIED / PARTIALLY_VERIFIED / UNVERIFIED / UNSUPPORTED |
| Performance qualification | QUALIFIED / NOT_QUALIFIED / INDETERMINATE |
| Evidence maturity | UNKNOWN / EXPLORATORY / PROVISIONAL / ESTABLISHED / EXTENSIVE |
| Evidence sufficiency | SUFFICIENT / PROVISIONAL / INSUFFICIENT / UNKNOWN |
| Quality relationship | SUPERIOR / EQUIVALENT / INFERIOR / INCOMPARABLE / UNRESOLVED |
| Operational relationship | PREFERRED / EQUIVALENT / LESS_PREFERRED / UNRESOLVED / INSUFFICIENT_EVIDENCE / NOT_APPLICABLE |
| Preference tier | PRIMARY / CO-PRIMARY / SECONDARY / QUALIFIED_UNRANKED |
| Applicability | Explicit supported conditions |
| Operational designation | Existing ACTIVE/LIMITED/RESERVE/DISABLED/RETIRED etc. |

Do not overload these independent properties into one enum.

## 8.2 Absolute suitability

- `QUALIFIED`: all applicable mandatory gates pass.
- `NOT_QUALIFIED`: at least one applicable mandatory gate demonstrably fails.
- `INDETERMINATE`: no demonstrated mandatory failure, but at least one mandatory gate cannot be established.

## 8.3 Pairwise preference relation

For qualified candidates \(i,k\), define \(i\succ k\) if:

1. \(i\) is demonstrably quality-superior under Section 7.11; **or**
2. Their quality is demonstrably equivalent and \(i\) is demonstrably operationally preferred under Section 7.18.

Define \(i\sim k\) only if quality equivalence AND operational equivalence are both established. Quality-equivalent but operationally unresolved candidates remain qualified but operationally unranked; they are not automatically CO-PRIMARY.

## 8.4 Comparison cohort

Every preference result identifies the assessment profile, included qualified Routes, relevant exclusions and reasons, evidence snapshot, policy version, and comparison scope. Candidates must not be omitted merely to manufacture a preferred winner.

Let \(\mathcal C_p\) be the declared qualified comparison cohort for profile \(p\).

## 8.5 PRIMARY

\[
|\mathcal C_p|\geq2
\]

and candidate \(i\) is PRIMARY only if:

\[
\forall k\in\mathcal C_p,\ k\neq i:\quad i\succ k
\]

PRIMARY means the leading supported technical preference in the declared scope, not a dispatch instruction.

## 8.6 CO-PRIMARY

A set \(S\subseteq\mathcal C_p\), \(|S|\geq2\), is CO-PRIMARY only if:

\[
\forall i,k\in S, i\neq k:\quad i\sim k
\]

and every member is preferred over every qualified candidate outside the group:

\[
\forall i\in S,\ \forall j\in\mathcal C_p\setminus S:\quad i\succ j
\]

All pairwise relationships must be supported directly. Equivalence is not transitive by assumption: \(A\sim B\) and \(B\sim C\) do not establish \(A\sim C\).

## 8.7 SECONDARY

A candidate is SECONDARY only when it is qualified and a PRIMARY candidate or CO-PRIMARY group is established, with every member of that leading group demonstrably preferred over it. SECONDARY is not an automatic fallback/retry order.

## 8.8 QUALIFIED_UNRANKED

Use when qualification exists but no defensible comparative tier is established, including:

- Only one qualified candidate.
- No comparable alternative.
- Unresolved quality comparison.
- Incomparable quality trade-off.
- Missing operational measurements.
- Quality equivalence with unresolved operational preference.
- No uniquely supported leading group.

Pairwise relationships may still be disclosed. Do not force a complete ranking.

## 8.9 Other status and modifiers

| Label | Meaning |
|---|---|
| `CONDITIONAL` | Qualification applies only under explicit restrictions; modifier, not rank. |
| `CANDIDATE` | Relevant promising evidence exists but full qualification is not established. |
| `UNVERIFIED` | Required capability, mode, or role evidence is missing. |
| `UNSUPPORTED` | Applicable evidence confirms a required capability is unavailable. |
| `NOT_ASSESSED` | Assessment has not been performed. |
| `NOT_APPLICABLE` | Profile is explicitly outside the assessment scope. |

A condition must be specific. Examples: ONE_SHOT only, LOW/MEDIUM complexity, defined risk subset, no tools, bounded context, or a specific adapter/workflow. `NOT_ASSESSED` and `NOT_APPLICABLE` must remain distinct.

## 8.10 Operational designations

Existing designations such as ACTIVE, LIMITED, RESERVE/RESERVED, DISABLED, and RETIRED are separate from intrinsic technical suitability. RESERVE does not reduce quality. A valid result may be `PRIMARY — CONDITIONAL — RESERVE`.

## 8.11 No qualified candidate and result statuses

| Result | Meaning |
|---|---|
| `NO_CANDIDATES` | No candidates supplied/in scope. |
| `NO_QUALIFIED_CANDIDATE` | Candidates exist and all are demonstrated to fail. |
| `INSUFFICIENT_EVIDENCE` | No candidate is established qualified and at least one remains unresolved. |
| `QUALIFIED_UNRANKED` | At least one qualified candidate, no defensible tier. |
| `INCOMPARABLE` | Evidence does not support required relative ordering. |
| `PREFERRED` | Supported leading candidate exists. |
| `EQUIVALENT` | Supported co-primary group exists. |
| `NOT_APPLICABLE` | No applicable profile. |
| `UNAVAILABLE` | Required assessment material could not be accessed/interpreted. |

If no candidate qualifies, report the fact and do not weaken gates. Existing Scheduler/execution policy decides operational consequences.

---

# 9. Mandatory Role & Suitability Matrix — four views

The matrices are derived views over the same assessments and must share Model/Provider/Route references, profile, inventory version, evidence snapshot, policy version, and assessment date. These are schemas, not actual inventory findings.

## 9.1 Matrix A — Model/Route Role & Execution Mode Suitability

Required fields:

- Model identity and version (or explicitly unresolved).
- Provider identity.
- Exact Route identity.
- Current Main Model assignment as separate execution state.
- Coordinator ONE_SHOT / AGENTIC / HYBRID assessments.
- Specialist ONE_SHOT / AGENTIC / HYBRID assessments.
- Default Coordinator summary for one named workload profile, if defined.
- Restrictions, conditions, and evidence references.
- Existing operational designations.

Suggested display:

| Model | Provider | Route | Main assignment | Coord. OS | Coord. AG | Coord. HY | Spec. OS | Spec. AG | Spec. HY | Restrictions |
|---|---|---|---|---|---|---|---|---|---|---|

A mode cell may summarize qualified profiles only when its exact scope is reachable. Mixed profiles must not imply universal mode suitability.

## 9.2 Matrix B — Task-Specific Specialist Suitability

Every display identifies Specialist role, mode, risk, complexity/subtype, comparison cohort, and snapshot.

Minimum workload columns:

- Lightweight documentation.
- Lightweight summaries.
- Focused analysis.
- Coding/implementation.
- Debugging.
- Complex debugging.
- Architecture design.
- Repository exploration/analysis.
- Code Review.
- Security Review.
- Testing/verification.

Suggested display:

| Route | Docs | Summary | Focused analysis | Coding | Debugging | Complex debugging | Architecture | Repository | Code review | Security review | Testing |
|---|---|---|---|---|---|---|---|---|---|---|---|

Display codes: `P` PRIMARY, `CP` CO-PRIMARY, `S` SECONDARY, `Q` QUALIFIED_UNRANKED, `CAND` CANDIDATE, `UV` UNVERIFIED, `US` UNSUPPORTED, `NQ` NOT_QUALIFIED, `IND` INDETERMINATE, `NAS` NOT_ASSESSED, `NAP` NOT_APPLICABLE. A `*` must point to an explicit condition.

A ONE_SHOT matrix cannot be reused as an AGENTIC/HYBRID matrix; LOW risk cannot imply HIGH risk qualification.

## 9.3 Matrix C — Capabilities and Execution Limitations

Required capability facts, each with documented/configured/observed/independently-verified provenance where applicable:

- Exact model identity and version.
- Route serving configuration.
- Documented context window.
- Configured Route context limit.
- Independently established operational context capacity.
- Effective long-context reasoning performance.
- Task-usable context after overhead/reserved output.
- Maximum output capacity.
- Tool-call support and schema/protocol compatibility.
- Structured output.
- Streaming and protocol behavior.
- Tool-result handling.
- Agentic workflow reliability.
- Adapter compatibility.
- Serving/quantization limitations.
- Quota/service restrictions (as facts, not suitability score).
- Conflicts and unresolved values.

Unknown values are shown as UNKNOWN; the fields must not be fabricated.

Context distinctions:

1. Documented total context.
2. Configured Route limit.
3. Verified operational limit.
4. Demonstrated effective reasoning context.
5. Task-usable input after required overhead and output reservation.
6. Maximum permitted/demonstrated output.

For applicable known upper bounds in compatible units:

\[
C_{upper}=\min(C_1,\ldots,C_n)
\]

This is an upper bound, not necessarily verified usable capacity. If a shared input/output budget is established:

\[
C_{usable}=C_{verified}-C_{overhead}-C_{reserved\ output}
\]

Use only when accounting semantics and terms are established. Do not apply the shared-budget formula to independently separated input/output limits.

## 9.4 Matrix D — Qualification, Complexity, Risk, and Conditions

Required fields:

- Assessment ID.
- Model/version, Provider, Route.
- Role, task category, subtype.
- Assessed and qualified complexity set.
- Assessed and qualified risk set (not dispatch permission).
- Candidate execution mode and workflow profile.
- Mandatory capabilities and capability states.
- Content acceptance estimate/bounds.
- E2E acceptance estimate/bounds.
- Graded quality estimate/bounds.
- Critical failure incidence/bounds/events.
- Reliability by mandatory component and workflow.
- Evidence maturity/sufficiency.
- Qualification status.
- Quality relationship.
- Operational relationship.
- Preference tier.
- Explicit conditions and reason codes.
- Latency/resource measurements with units and actual/estimated/unknown status.
- Operational designation.
- Evidence, policy, and inventory snapshot references.

The view must distinguish:

| Field | Allowed values |
|---|---|
| `quality_relationship` | SUPERIOR / EQUIVALENT / INFERIOR / INCOMPARABLE / UNRESOLVED |
| `operational_relationship` | PREFERRED / EQUIVALENT / LESS_PREFERRED / UNRESOLVED / INSUFFICIENT_EVIDENCE / NOT_APPLICABLE |
| `preference_tier` | PRIMARY / CO-PRIMARY / SECONDARY / QUALIFIED_UNRANKED |

This avoids hiding proven quality equivalence when operational data is insufficient. Example: two candidates may both be QUALIFIED, quality EQUIVALENT, operational INSUFFICIENT_EVIDENCE, and therefore each QUALIFIED_UNRANKED.

No range, complexity, risk, context, or performance claim may be inferred beyond the explicitly assessed scope.

---

# 10. Initial assessment data and reporting

## 10.1 Minimal logical data groupings

Four logical groupings are sufficient; they do not require four services or databases.

**A. Versioned Assessment Policy** — taxonomy, role profiles, rubrics, capability requirements, gates, statistical methods, margins, operational profiles, normalization definitions, missing-data rules, classification rules.

**B. Initial Inventory and Evidence Snapshot** — identities, existing configuration, documentation facts, existing evidence, provenance, units, fingerprints, scope, conflicts, and missing facts. This is a fixed snapshot, not an Observation Ledger.

**C. Suitability Assessment** — Route/profile, gate results, capability evidence, performance and confidence measurements, conditions, limitations, evidence and policy references.

**D. Comparative Preference Assessment** — cohort, profile, pairwise quality relationships, equivalence/superiority, operational comparison, tier, unresolved relationships, reasons.

All four matrices are derived from these groupings.

## 10.2 One-time initial assessment workflow

1. Identify supplied inventory.
2. Resolve Model/Provider/Route identities where possible.
3. Record official documented and existing configured facts.
4. Identify existing performance/execution evidence.
5. Record evidence applicability/fingerprints.
6. Identify profiles actually supportable by evidence.
7. Assess mandatory capabilities.
8. Calculate available quality and operational measures.
9. Apply sufficiency and qualification gates.
10. Establish supported pairwise preferences.
11. Derive Matrices A–D.
12. Report gaps, conflicts, restrictions, and unassessed profiles.

This is a single initial assessment, not a recurring process.

## 10.3 Required report metadata

Every initial report identifies:

- Contract and policy version.
- Inventory version.
- Evidence snapshot reference.
- Assessment date.
- Candidate comparison cohort.
- Task/role profiles.
- Provisional parameters.
- Gates that could not be evaluated.
- Evidence limitations.

## 10.4 Evidence reporting per result

Every score/qualification states source, provenance, applicable Route/profile, method, scenario count, attempts/workflows, denominator, missing outcomes, estimate, confidence bounds, units, measurement status, limitations, and reason.

## 10.5 Minimum reason codes

| Code | Meaning |
|---|---|
| `IDENTITY_UNRESOLVED` | Exact identity cannot be established. |
| `EVIDENCE_NOT_APPLICABLE` | Evidence does not cover the profile. |
| `EVIDENCE_INSUFFICIENT` | Evidence cannot establish the requirement. |
| `EVIDENCE_CONFLICT` | Material evidence conflicts. |
| `CAPABILITY_UNVERIFIED` | Mandatory capability lacks verification. |
| `CAPABILITY_UNSUPPORTED` | Mandatory capability is demonstrably absent. |
| `CONTEXT_LIMIT_UNKNOWN` | Effective context cannot be established. |
| `OUTPUT_LIMIT_INSUFFICIENT` | Applicable output capacity is insufficient. |
| `ACCEPTANCE_BELOW_THRESHOLD` | Acceptance failure established. |
| `QUALITY_BELOW_THRESHOLD` | Quality failure established. |
| `CRITICAL_FAILURE` | Critical requirement violated. |
| `RELIABILITY_BELOW_THRESHOLD` | Mandatory reliability failure established. |
| `ROLE_EVIDENCE_MISSING` | Responsibility evidence absent. |
| `MODE_EVIDENCE_MISSING` | Mode evidence absent. |
| `QUALITY_COMPARISON_UNRESOLVED` | Quality relationship unresolved. |
| `OPERATIONAL_DATA_MISSING` | Required operational measurement absent. |
| `RESOURCE_UNITS_INCOMPARABLE` | Resource units not comparable. |
| `NORMALIZATION_UNCALIBRATED` | Required anchors unavailable. |
| `NO_COMPARABLE_ALTERNATIVE` | No suitable comparison candidate. |
| `CONDITIONAL_SCOPE` | Explicit restrictions apply. |

Reason codes are explanatory, not execution instructions.

---

# 11. Explicit exclusions and phase boundary

**Status: FROZEN**

The following belong to Phase 4 or a separately authorized scope and are not part of this v1.0 design or initial assessment:

- Observation Ledger.
- Recurring evidence collection and refresh.
- Scheduled reassessment or score refresh.
- Evidence expiration workflows.
- Automatic promotion/demotion.
- Historical execution-report feedback loops.
- Runtime learning or adaptive ranking.
- Autonomous model exploration/probing.
- New Provider calls, quota tests, or live benchmark experiments.
- Runtime/offline LLM evaluator calls.
- Changes to Router retry/fallback, Scheduler, Resource Coordination, Orchestrator, permissions, Main Model assignment, or external Hermes configuration.

The initial assessment uses only permitted existing information and must not initiate unapproved execution or consume Provider quota.

---

# 12. Resolved owner decisions and pending dependencies

## 12.1 Resolved decisions

| Decision | Contract treatment |
|---|---|
| Main Model vs Coordinator | Distinct: operational assignment vs assessable role |
| Existing `sealion coding` | Assignment preserved unchanged |
| Fundamental roles | COORDINATOR and SPECIALIST |
| Coordinator score | Workload-scoped; no universal score |
| Reserve semantics | Existing operational semantics only |
| No qualified candidate | Report explicitly; never weaken gates |
| Security Review | Independently qualified subtype |
| Automatic replacement/promotion | Prohibited |
| Implicit qualification inheritance | Prohibited |
| Retry/fallback | Existing Router unchanged |
| Periodic assessment | Phase 4, excluded |

## 12.2 Pending factual dependencies

| Dependency | Why needed | Treatment while absent |
|---|---|---|
| Actual Model/Provider/Route inventory | Candidate identity and scope | No fabricated candidates |
| Existing local configuration | Configured behavior and limits | UNKNOWN |
| Official documentation | Documented characteristics and restrictions | UNKNOWN |
| Existing performance evidence | Statistical qualification | INDETERMINATE / NOT_ASSESSED |
| Coordinator evidence | Direct role qualification | Unresolved |
| Agentic/Hybrid evidence | Mode qualification | UNVERIFIED / INDETERMINATE |
| Service reliability objectives | Mandatory reliability floors | PENDING |
| Critical failure budgets | Critical thresholds | PENDING |
| Latency objectives | Latency normalization anchors | PENDING |
| Resource accounting/units | Comparable efficiency | PENDING |
| Context/output limits | Capability compatibility | UNKNOWN |
| Named default Coordinator workload | Default summary view | No default summary |
| Actual task-specific findings | Matrix population | PENDING |
| Exact authoritative 15 principles | Traceability | PENDING |

## 12.3 Project's exact 15 principles

The authoritative wording of the project's exact 15 principles has not been included in the source material used for this contract. No traceability claim is made. The exact source must be supplied before mapping. Contract invariants are not substitutes for the project's authoritative principles.

---

# 13. Frozen / Provisional / Pending register

## 13.1 FROZEN

- Advisory-only Model Intelligence.
- Scheduler, Resource Coordination, Orchestrator, and Router authority boundaries.
- Main Model assignment separated from Coordinator role; `sealion coding` preserved.
- Model, Provider, and Route identity separation.
- Seven task categories, two roles, three modes, independent complexity and risk.
- Separate Code Review and Security Review qualification.
- LIGHTWEIGHT as derived workload.
- Sparse profile assessments and no implicit inheritance.
- Evidence provenance/applicability/sufficiency semantics.
- Direct Coordinator evidence.
- Mandatory acceptance separate from graded quality.
- Critical failure and reliability measured separately.
- Non-compensatory gates and PASS/FAIL/INDETERMINATE semantics.
- Independent sample and attribution rules.
- One-sided vs. two-sided confidence method distinction.
- Paired Content Acceptance, Paired E2E Acceptance, and Paired Graded Quality.
- Quality superiority/equivalence rules, no transitive equivalence.
- Operational optimization only after quality equivalence.
- Fixed-anchor logarithmic normalization.
- Separate reliability/latency/resource measurements and units.
- Scoped PRIMARY/CO-PRIMARY/SECONDARY/QUALIFIED_UNRANKED.
- CONDITIONAL and RESERVE as independent modifiers/designations.
- Four derived Matrix views.
- Static initial evidence snapshot and reproducible report.
- No probing, recurring learning, or Phase 4 mechanism.

## 13.2 PROVISIONAL numerical parameters

| Parameter | Initial hypothesis |
|---|---|
| Implementation rubric | 45/20/15/10/10 |
| Debugging rubric | 35/30/20/10/5 |
| Diagnosis-only rubric | 50/25/15/5/5 |
| Repository Analysis rubric | 40/25/20/10/5 |
| Architecture rubric | 30/25/20/15/10 |
| Code Review rubric | 35/25/15/15/10 |
| Security Review rubric | 35/25/15/15/10 |
| Testing rubric | 35/25/20/15/5 |
| Documentation rubric | 35/20/20/15/10 |
| Coordinator rubric | 20/20/15/15/15/10/5 |
| Quality floors by risk | 75/82/88/92 |
| Content acceptance floors by risk | 80/90/95/99% |
| Nominal confidence by risk | 90/95/95/99% |
| Acceptance equivalence margins | 3/2/1/0.5 percentage points |
| Quality equivalence margins | 3/2/1/0.5 points |
| Balanced operational weights | 40/30/30 |
| Interactive operational weights | 35/45/20 |
| Agentic stable weights | 50/25/25 |
| Batch efficient weights | 40/15/45 |
| Median/P95 latency weights | 40/60 |
| Operational equivalence margin | 3 points |
| Reliability failure-rate utility anchors | 0.1% / 5% |
| Evidence maturity boundaries | 10/30/100 scenarios |
| Latency descriptive boundaries | 20/50/100/200 observations |
| Rubric scale anchors | 0/0.25/0.50/0.75/1.00 |

These are hypotheses, not validated provider/model facts or guaranteed service targets.

## 13.3 PENDING

- Actual inventory and route mapping.
- Official documentation and local configuration facts.
- Existing capability and performance evidence.
- Coordinator and mode-specific evidence.
- Reliability floors and critical failure budgets.
- Workload latency and resource normalization anchors.
- Actual context/output limits and restrictions.
- Default Coordinator workload profile.
- Actual role/task classifications.
- Exact source wording of the project's 15 principles.

---

# 14. Contract acceptance criteria

An initial assessment conforms only if the following requirements are met. These are acceptance conditions for future implementation/assessment, not authorization to run providers now.

## 14.1 Architecture

- No assessment result authorizes execution or overrides Scheduler eligibility/selection.
- Resource Coordination, Orchestrator, and Router retain their existing authority.
- `sealion coding` remains Main Model.
- Coordinator qualification grants no authority.
- No parallel routing or manual priority engine is introduced.

## 14.2 Evidence and capability

- Every material fact has provenance or is UNKNOWN.
- Provider documentation alone is not independently verified behavior.
- Local configuration alone is not proof of service behavior.
- Unknown context/output/quota/tool limits are not fabricated.
- Unresolved aliases remain unresolved.
- Route-specific restrictions are preserved.
- Repeated runs are not silently counted as independent scenarios.
- Missing evidence is distinct from demonstrated failure.
- Material conflicts are disclosed.

## 14.3 Quality and mathematics

- Every rubric sums to exactly 100%.
- Mandatory acceptance cannot be offset by graded quality.
- Operational score cannot compensate for quality failure.
- Content acceptance, E2E acceptance, graded quality, critical failure, and reliability remain separate.
- Confidence assumptions, denominator, sample, and missing outcomes are disclosed.
- Seven successes do not prove perfect reliability.
- Two one-sided bounds are not mislabeled as a two-sided interval.
- Paired comparison includes Content, E2E, and Graded Quality endpoints.
- Unknown paired E2E outcomes are retained as intervals or leave comparison unresolved.
- Point estimate differences alone do not prove superiority or equivalence.
- Quality conflicts are not resolved by speed/resource use.
- Pairwise equivalence is not inferred transitively.
- Fixed normalization is independent of candidate values.
- Missing operational metrics do not trigger weight redistribution.
- Resource units are not conflated; failures are attributed without double counting.
- Fallback success does not erase prior Route failures.
- Provisional values are visibly labelled.

## 14.4 Roles and matrices

- Specialist evidence does not automatically qualify Coordinator.
- Coordinator evidence does not automatically qualify unrelated Specialist tasks.
- ONE_SHOT does not imply AGENTIC or HYBRID.
- Tool-call support does not prove Agentic reliability.
- Code Review does not imply Security Review.
- Lightweight documentation does not imply lightweight coding.
- Complexity and risk remain independent.
- One qualified candidate may remain QUALIFIED_UNRANKED.
- Incomparable candidates are not silently demoted to SECONDARY.
- PRIMARY/SECONDARY do not prescribe dispatch or fallback.
- RESERVE does not reduce intrinsic quality.
- Unassessed profiles remain NOT_ASSESSED.
- Four matrices are derived from the same underlying assessments.
- Every summary traces to explicit scope and evidence.

## 14.5 Scope

- Initial assessment uses only permitted existing evidence.
- No new Provider probe or quota-consuming experiment is initiated.
- No new evaluator call is initiated.
- No Observation Ledger, periodic refresh, promotion/demotion, or Phase 4 mechanism is introduced.
- Missing 15-principle source is disclosed, not fabricated.

An honest result with insufficient evidence may conform. A fabricated qualification does not.

---

# 15. Final freeze declaration

## Architectural disposition

**FROZEN — Initial Model Intelligence & Scoring Contract v1.0**

The architecture, role/task/mode taxonomy, authority boundaries, evidence semantics, hierarchical qualification sequence, quality comparison method, operational optimization conditions, preference semantics, and four-view Role & Suitability Matrix are settled.

## Mathematical methodology disposition

**FROZEN — methods; PROVISIONAL — numerical calibration**

The one-sided and two-sided confidence-bound distinction and the three paired comparison endpoints are part of the frozen methodology. Rubric weights, thresholds, confidence parameters, equivalence margins, operational weights, and normalization anchors remain provisional until properly calibrated.

## Inventory disposition

**PENDING — actual Model / Provider / Route inventory and existing evidence**

Actual candidate qualifications must remain unpopulated until identities, existing configuration, official documentation, and existing performance evidence are supplied and assessed.

## Implementation disposition

**NOT STARTED by this contract.**

This document does not authorize implementation, live Provider calls, quota consumption, Main Model changes, or changes to the existing routing architecture.

## Project principles traceability

**PENDING exact authoritative source text for the project's 15 principles.**

## Governing rules

\[
\boxed{\text{Operational efficiency may optimize a supported quality decision.}}
\]

\[
\boxed{\text{It must never manufacture qualification or override execution authority.}}
\]

\[
\boxed{\text{Unknown is not zero, unlimited, success, or permission.}}
\]

**The initial design is frozen. The next scoring activity, when authorized, is actual Model / Provider / Route inventory assessment—not another architecture redesign.**
