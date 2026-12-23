# Model, Provider, Route Intelligence and Scoring Plan

**Status:** Direction accepted; Pre-4 and Phase 4 are not started.  
**Runtime Scoring integration:** Not authorized.

## 1. Purpose

Model Intelligence & Scoring is intended to improve task-specific route preferences using qualified evidence about Models, Providers, and realized Routes. It is not a universal leaderboard and does not replace runtime eligibility or execution authority.

## 2. Runtime boundary

> **Scoring recommends preferences; Scheduler determines runtime eligibility and route selection; Orchestrator manages execution.**

Scoring cannot own or override:

- Task Contract or required capabilities;
- final eligibility or dispatch authorization;
- live availability, cooldown, quota, or capacity admission;
- Grant or Reservation lifecycle;
- Attempt lifecycle;
- retry/fallback decisions;
- UNKNOWN reconciliation;
- Acceptance or aggregation.

Target output:

```text
RoutePreferenceResult {
    task_class
    candidate_preferences
    preference_status
    evidence_references
    evidence_version
    evaluation_policy_version
    evaluated_at
}
```

Possible preference statuses: `PREFERRED`, `EQUIVALENT`, `INCOMPARABLE`, `INSUFFICIENT_EVIDENCE`. `INELIGIBLE` belongs to runtime eligibility and is not a Scoring preference status.

## 3. Three data domains — never mix them

### Real Inventory Snapshot

A dated snapshot of actual Model/Provider/Route identities available in the target environment. Include exact IDs/aliases, versions, serving/quantization details where known, capability/tool/mode evidence, context/output limits, RPM/TPM/concurrency/quota scopes where legitimately known, and provenance. It is time-bound and must be versioned after environment changes. Do not use restricted Management APIs or Usage Queue to collect data.

### Verified Evidence

Public model cards/technical reports, dated published benchmarks with methodology, reliable public evaluations, and operational observations whose identity and measurement provenance are trustworthy. Capture source, access date, identity match, version, serving differences, task relevance, comparability, uncertainty, and limitations. Avoid double-counting correlated/republished benchmarks.

### Simulation Configuration

Synthetic test-only controls such as RPM, TPM, latency, capacity, failure patterns, token usage, quality labels, and test oracle outcomes. Simulation data must never enter production Registry, verified evidence, or actual accounting.

## 4. Model, Provider, and Route are distinct

- **Model:** model identity/version.
- **Provider:** service/account exposing the model.
- **Route:** actual Model + Provider + endpoint/serving configuration + quantization + limits + Adapter behavior.

Two routes for the same model may differ in latency, context, quota, rate limit, tool support, error mapping, and reliability. Evidence must be attached to the identity it actually measured.

## 5. Task-specific evidence taxonomy

Candidate categories (not frozen): focused code generation/editing, debugging/diagnosis, repository exploration, architecture/design review, test generation/failure analysis, documentation/explanation, tool use/Agentic execution, and multi-step coordination/synthesis. Final taxonomy must be grounded in actual workloads and Task Contracts.

Quality evidence is task-specific. Model quality, Provider/Route reliability, and Execution/Adapter/tool reliability must remain separate. The system should prefer an abstention over a fabricated precise ranking when evidence is weak or incomparable.

## 6. Formula candidates — no winner selected

| Family | Concept | Key risk |
|---|---|---|
| F1 Weighted Sum | Normalize and weight quality/speed/resources | Speed or low tokens may compensate for unacceptable quality |
| F2 Strict Lexicographic | Compare ordered dimensions | A noisy high-priority measure dominates |
| F3 Fixed Quality Tiers | Establish quality bands, then optimize inside tier | Arbitrary thresholds / boundary instability |
| F4 Dynamic Quality Bands | Adapt to task criticality and evidence | Calibration complexity |
| F5 Pareto | Identify non-dominated options | Many incomparable choices; tie/abstention policy required |
| F6 Evidence-Aware Hybrid | Hard gates + evidence qualification + task-specific quality + preference policy | Risk of overengineering; must prove simpler alternatives inadequate |

Do not preselect F6 or any other candidate. The simplest maintainable design satisfying non-negotiables and performing best under independent evaluation should win.

## 7. Decision stages to compare

1. Hard eligibility: remove routes that fail required capability, execution/tool mode, context, permission, Provider policy, or other hard requirements.
2. Evidence qualification: relevance, identity, comparability, currency, provenance, uncertainty.
3. Task-specific quality acceptability: a speed/token score cannot compensate for failure of a required quality floor.
4. Preference/optimization: compare eligible routes with the formula under evaluation.
5. Live admission: Scheduler independently checks present availability, quota, Grant, reservation, and capacity.
6. Abstention: represent `INCOMPARABLE` or `INSUFFICIENT_EVIDENCE`; do not fabricate confidence or values.

Quality beyond a minimum floor can still matter when evidence supports a meaningful difference. Quality First must not be reduced to “all candidates above a threshold are equivalent.”

## 8. Metrics

- **Quality:** task-specific acceptance and independent evidence; not one universal scalar.
- **Reliability:** Model reliability, Route/Provider reliability, and Execution/Adapter/tool reliability separately.
- **Speed:** wall-clock time to correct accepted result, including queueing, Provider latency, Agentic loops, retries/fallback, coordination and aggregation.
- **Total resources:** all model calls, repeated context, tools/agents that use tokens, retries, fallbacks, planning, coordination, and aggregation. Avoid double counting.

For parent jobs, elapsed time follows critical path; total token consumption sums all branches. Resource scarcity affects operational admission, not intrinsic model quality.

## 9. 1-RPM analysis

Pre-4 should compare: a suitable One-shot route that meets the same Contract; another eligible Agentic route; queue/pacing; and legitimate decomposition where semantically appropriate. Include repeated context and aggregation overhead. 1 RPM alone does not prove One-shot is valid. Artificial decomposition to evade limits is prohibited.

## 10. Pre-4 stages

- **Pre-4A:** Decision Architecture and Scoring Requirements.
- **Pre-4B:** Formula design, mathematical analysis, sensitivity and counterexamples.
- **Pre-4C:** Versioned live Model/Provider/Route Inventory Snapshot and evidence qualification.
- **Pre-4D:** Offline task-specific scoring and preference reports.
- **Pre-4E:** Integrated offline routing simulation with safe internal Router/Scheduler/Orchestrator components, Fake Adapters, temporary DBs, and scenario suite.
- **Pre-4F:** Robustness, regression, held-out evaluation, and performance.
- **Pre-4G:** Final decision and Phase 4 blueprint.

Pre-4 requires Phase 3 acceptance and separate authorization.

## 11. Candidate Scoring Evaluation properties

The following are candidate verification properties for the future Scoring decision system. They are not additional Bible principles and are not implemented/approved runtime behavior:

1. Hard Gate Dominance.
2. Quality Non-Compensation.
3. Quality Monotonicity.
4. Resource Independence (resource scarcity changes admission, not intrinsic quality evidence).
5. Provider Independence (Provider identity must not be mistaken for Model capability).
6. Unknown Preservation.
7. Pareto Consistency.
8. Determinism.
9. Candidate Order Independence.
10. Irrelevant Candidate Stability.
11. Evidence Non-Duplication.
12. Bounded Sensitivity.
13. Failure Attribution Integrity.
14. Contract Preservation.
15. Resource Conservation.
16. No Additional Inference (no unapproved runtime model calls for scoring).
17. Safe Degradation.
18. Explainability.
19. Operational Revalidation.
20. Core Independence.

## 12. Required reproducibility

A final evaluation snapshot should identify: inventory version, evidence dataset and sources/access dates, formula/version/weights, policy, task taxonomy, scenario corpus, oracle/acceptable set, simulation config, random seeds, software versions, and baseline hashes. Compare formula methods under identical candidate data and execution conditions. Evaluate formula effects separately from full architecture changes.

## 13. No live quota use and no runtime LLM judge

Offline evaluation must not call real Providers, probe quota, or spend actual tokens. Any future live evaluation requires separate approval, explicit budget, and safety controls. No automatic extra LLM judge belongs on the normal request path before separate Phase 4 approval.

## 14. Historical Provider/Model observations to preserve for the next inventory refresh

The following are historical user-reported observations from prior project work. They are **not a current inventory snapshot, not independently verified here, and must not be used as current runtime limits or Scoring evidence without revalidation**. Preserve them as leads for Pre-4 inventory collection:

| Provider / route observation | Historical report | Revalidation need |
|---|---|---|
| Main route `sealion-coding` | Main model reported as `sealion coding`, resolving to `Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4` | Preserve working state; verify exact current model/route identity before evaluation |
| Koskon | Dashboard reportedly showed 12 RPM, 400k tokens per UTC window, and a remaining-token display of 12,279,411 | Verify current account limits, reset window, and shared quota scope |
| Koskon `coder flash` | Reported 7/7 coding, 2/2 debugging, 4/4 review, about 2.7 seconds, and tool calling | Original test method/sample size/identity must be recovered before treating as evidence |
| Koskon `Nemo 3 Ultra` | Reported same task scores as coder flash but slower | Revalidate route identity and methodology |
| Uno | Six models reportedly each had 1 RPM | Verify per-model versus shared account bucket |
| Agnes | Reachable; reported 7/7 coding at about 7.93 seconds, but evidence incomplete | Treat as incomplete evidence |
| Copilot | Quota described as monthly AI Credits; exact usable capacity unknown | Do not treat as unlimited or directly comparable to RPM |
| Grok | Excluded previously due to low quota | Reassess only with a current user-approved inventory |
| GPT OAuth | Reserved/approval-only capacity | Do not dispatch without explicit policy/approval |
| FreeAI / PiRouter | Previously retired after poor coding performance | Keep retired unless separately reconsidered |
| Oxy-gen | Not added previously due to instability | Do not assume available |

Do not force utilization of these Providers. The next inventory must record exact Model, Provider, Route, account/shared-bucket identity, limits, capabilities, serving configuration, provenance, date, uncertainty, and authorization constraints.
