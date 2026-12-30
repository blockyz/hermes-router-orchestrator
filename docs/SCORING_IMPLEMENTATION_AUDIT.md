# Scoring implementation audit

## Initial release interpretation

Initial assessment uses documented capabilities and limits with sources, revisions and UNKNOWN/CONFLICTING fields, plus applicable accepted evidence. `assess_evidence` supplies inventory and sparse A–D views; `score_snapshot` performs numerical calculations only for supplied dimensions under v1.0. Documentary coverage is not a quality score. Independent review for stronger empirical claims and calibration are future evidence work, not initial release gates. `evidence_review` returns Task/Attempt observations by model with Provider attribution; follow `inspect_run` for the exact Run and settlement. Review on demand, never automatically rank, promote or dispatch.

The numerical and integration checkpoints below are cumulative. Earlier missing-function findings are historical, not release requirements. [Release verification](SKILL_CLI_VERIFICATION.md).

## Continuation integration checkpoint — 2026-12-30

Static evidence validation and four derived A–D matrix views are now implemented in `router/scoring_evidence.py` and `router/scoring_matrices.py`, exposed by `intelligence.query(assess_evidence)`. [Integration report](MISSION_ASSESSMENT_INTEGRATION.md) records schema, tests and the exact external-attestation boundary. This supersedes the missing-matrix statements in the prior checkpoint below, not its formula audit. JSON is always unreviewed; only trusted application code may supply a digest-bound external review. No actual adjudication, automatic ledger-to-benchmark conversion, empirical calibration or route qualification is claimed. Numerical scoring formulas are unchanged; all calibration remains PROVISIONAL.

## Prior numerical implementation checkpoint — 2026-12-30

Source baseline `9e537b4ef7df43755a20bd68620fb78cf0e1cddd`, canonical `X:/hermes-router-orchestrator`, `master`. This checkpoint supersedes the implementation-status claims in the **historical read-only audit** below; its formula crosswalk and provenance remain retained evidence. The frozen contract has not been edited.

**Outcome: the dependency-free on-demand numerical pipeline is implemented for explicitly submitted, versioned evidence snapshots. Actual model scoring, independent evidence validation, four presentation matrices and production activation are NOT established.** Ordinary ledger history still returns `quality_score: NOT_PRODUCED`; it is not silently promoted into benchmark data. No Scheduler, dispatch, retry, resource admission or active-preference integration was added.

### Calculation and test traceability

| Contract requirement | Implemented source path | Deterministic tests |
|---|---|---|
| §§6/7.6 ten exact rubric vectors; accepted/complete grading; intermediate-grade method | `router/scoring.py`: `RUBRICS`, `grade`, `_rubric`, `_assessment` | `test_scoring_pipeline.py`, `test_scoring_extended.py`, `test_scoring_boundaries.py` |
| §7.5 exact Clopper–Pearson statistical method | `router/scoring_math.py`: continued-fraction regularized beta CDF and bisection quantiles, boundary identities, `all_success_sample` | `test_scoring_math.py` numeric references/tail equations n through 1000; `test_scoring_boundaries.py` independent finite-binomial sums |
| §§7.4/7.6 one/two-sided Hoeffding; missingness sensitivity; distinct C/E denominators | `binary_summary`, `sensitivity`, `hoeffding`, `_assessment` | math/pipeline/extended/boundaries tests |
| §§4/5/7.7–9 independent scenarios, applicability, critical/reliability and noncompensatory gates | canonical profile validation, duplicate-scenario blocking, evidence assertions, `minimum`, `maximum`, `gate`, role/mode-specific capability checks | pipeline/extended/validation/integration tests |
| §§7.9/7.10 multiplicity, paired C/E/Q and unknown E2E interval extension | `assess` declared Bonferroni family, `paired`, `quality_relation` | pipeline/validation tests; 50,000-scenario **synthetic** equivalence case |
| §§7.13–7.18 fixed anchors, workflow reliability, P50/P95, quantile intervals, resource/accepted ratio and simultaneous uncertainty | `normalize`, `normalized_interval`, `quantile_interval`, `ratio_interval`, `operational_metrics`, all four operational profiles | math/extended/validation tests; quantile tails independently checked with finite binomial sums |
| §8 direct pairwise preference/tier quantifiers; no transitive equivalence | `quality_relation`, `operational_relation`, `tiers`, gated `assess` comparisons | pipeline/extended/validation tests; co-primary, outsider, single-candidate and unresolved cases |
| §9.3 context arithmetic | `context_capacity` | extended tests (shared budget must be explicitly established) |
| §§10/14 reproducibility and advisory-only on-demand integration | snapshot metadata + canonical SHA256; explicit `score_snapshot` branch in `router/intelligence.query`; existing Skill worker automatically uses it without modification | integration tests execute real worker subprocess, absent ledger and disposable home remain absent/unmodified |

### On-demand entry point and submitted evidence boundary

The existing Model Intelligence worker accepts exactly one JSON operation, now including `{"score_snapshot": SNAPSHOT}`. Call `python3 -IB X:/hermes-router-orchestrator/skills/model-intelligence/worker.py` with that JSON on stdin and `HERMES_HOME` pointing to the intended home. `score_snapshot` bypasses SQLite entirely: it does not create, initialize, migrate or mutate a ledger or home. A missing ledger is not an error for this explicit pure calculation. The public query serializes non-informative infinite statistical bounds as `UNBOUNDED_UNCERTAINTY`, not operational capacity.

`SNAPSHOT` requires `policy_version`, `inventory_version`, `evidence_snapshot`, `assessment_date`, canonical `profile` and `candidates`. Profile is exact `(role, category, subtype, complexity, risk, mode, workflow, requirements)`; no cross-profile inheritance. Each candidate declares exact route/model/provider, matching profile, provenance/source, applicability, independence, validity, population applicability, conflicts, capability verification, direct role/mode evidence, and scenario observations. Observations separately contain `content`, `content_evaluable`, `e2e`, ordered rubric `grades`, `critical`, component/workflow reliability, attempts/workflows. `null` is UNKNOWN. Technical no-output cases must explicitly set `content_evaluable:false` and their established E2E failure separately. `comparison_comparable:true` explicitly asserts cross-candidate comparability before inference. Assertions are prominently labelled submitted, not independently verified by the calculator.

Optional candidate `operational` evidence uses unique submitted-task executions with accepted/technical/deadline outcomes, end-to-end accepted-result latency and reconciled resource totals; exact units/accounting/scope/workload/profile/versioned anchors must match across candidates. Failures remain in resource numerator. Unknown costs are not zero. Actual status or explicitly validated estimation is required. No workload latency/resource anchor, critical tolerance or mandatory reliability floor is invented. Quantile/resource bounds and operational intervals propagate missing/unbounded inputs. Points without uncertainty never establish preference. Operational comparisons require qualified candidates, all-endpoint quality equivalence and identical operational comparison keys.

### Confidence accounting

Every report declares one Bonferroni family: both directions of each absolute content/E2E/quality/critical/reliability measure, three two-sided endpoints per candidate pair, and one reserved operational subfamily per candidate. Absolute CP tail error is `alpha_bound`; absolute two-sided quality uses total error `2*alpha_bound`. Thus no pair of one-sided bounds is mislabeled as a joint interval at the same error. The operational subfamily allocates to six simultaneous measures (workflow reliability, P50, P95, mean resource, E2E acceptance, deadline); CP endpoints each receive half their measure error. Resource ratio uses those simultaneous mean-cost/acceptance bounds. Provisional risk confidence may be strengthened but never weakened. Conservative completion bounds combine missing-outcome sensitivity and sampling; unknowns are never silently resolved.

### Verification actually executed

- RED stages observed missing module/operation/function failures before implementation; subsequent regression tests exposed and fixed inapplicable-failure leakage, missing mode/Coordinator direct-capability checks, invalid thresholds and missing paired marginal quality reporting.
- Focused command: `python3 -m pytest tests/test_scoring_math.py tests/test_scoring_pipeline.py tests/test_scoring_extended.py tests/test_scoring_integration.py tests/test_scoring_validation.py tests/test_scoring_boundaries.py tests/test_model_intelligence_workflow.py tests/test_model_intelligence_e2e.py tests/test_intelligence_history_compat.py -q --basetemp E:/hermes/cache/scratch/scoring-final --junitxml=data/verification/scoring-v1-focused.xml` — **56 passed in 29.81s** on the final rerun after JSON-safe serialization (initial checkpoint: 56 passed in 40.16s).
- `python3 -m ruff check router/scoring.py router/scoring_math.py router/intelligence.py tests/test_scoring*.py` — passed at focused checkpoint.
- `python3 -m mypy router/scoring.py router/scoring_math.py router/intelligence.py` — no issues in 3 source files at focused checkpoint.
- `git diff --check` — exit 0; unrelated concurrent parent files emitted CRLF notices only.
- No full suite run by this child (parent owns integration regression), no provider/evaluator calls, no profile/credential changes, no commit/push.

### Remaining gaps and precise limits

1. **Evidence ingestion/independent validation:** source authenticity, adjudication validity, independence, representative sampling, comparability and non-double-counted resource attribution are explicit submitted assertions, not facts proven by arithmetic. No automatic ledger-to-qualified-snapshot adapter exists. Existing conditional history alone remains insufficient.
2. **Presentation:** four canonical A–D matrix renderers and broad model/provider inventory population are not implemented here. The common assessment/comparison dataset is available, but this is not a claim of complete matrix product acceptance.
3. **Assurance/schema breadth:** current role/mode checks enforce named independent capabilities; arbitrary context/output/permissions/latency/resource requirements still need trusted profile construction and evidence-backed capability mapping. No route is made dispatch-eligible by this calculator. Explicit justified NOT_APPLICABLE gates and fully covered PARTIALLY_VERIFIED subsets need richer trusted evidence schemas; current behavior is conservative INDETERMINATE.
4. **Numerics:** CP is the exact statistical method evaluated in standard floating point, not arbitrary-precision symbolic arithmetic. Deterministic references and independent finite-binomial tail checks cover practical sizes; extreme counts/tails are not formally certified. No new math dependency was added.
5. **Calibration/live status:** all contract numeric policy values remain PROVISIONAL. Missing service failure budgets, workload anchors and actual route evidence remain unknown. Synthetic tests are not actual model scores or provider qualification. Operational/profile claims are scoped only to supplied snapshots.
6. **Deployment/authority:** no active preferences are updated, no models promoted, no routes called, no production qualification or Product Complete claimed. Public Hermes CLI acceptance and publication remain parent-owned gates.

---

## Historical read-only audit (baseline-specific, non-operative)

Date: 2026-12-30. Source baseline: `master`, `1a8ce89492efba83ccb32bb8350fda8abbac2a23`, tracking `origin/master` (observed ahead/behind `0/0`). Scope: read-only source, test and supplied-pack audit; this report is the only file owned by this audit. No scoring implementation, provider/evaluator calls, production changes, database-file writes, installation or Git publication were performed.

## Verdict

**The v1.0 mathematical methodology is defined; its full numerical assessment pipeline is NOT_IMPLEMENTED in the inspected active source.** Model Intelligence facts, history, diagnostic projections and operator-approved preference overlays are implemented. These are not v1.0 statistical qualification or empirical ranking.

- `router/intelligence.py:717–731,768–842` explicitly returns `quality_score: NOT_PRODUCED`, `confidence: UNKNOWN`, `provider_reliability: UNKNOWN`, `comparative_change: false`, and states that no approved comparative estimator exists. A direct in-memory check reproduced this for both zero and one recorded observation.
- `skills/model-intelligence/worker.py:106–168` copies allowlisted registry fields, including `evaluation.score`, as **stored metadata**, explicitly not an approved comparative score/ranking. It does not calculate the v1.0 formulas.
- All ten quality rubric vectors and four operational profile vectors in the supplied adoption guide match v1.0. All ten rubrics and four operational vectors sum to 100%; latency weights sum to 1. These numbers remain **PROVISIONAL**, not validated model performance or service objectives.
- The 27-row documentary JSON has 27 distinct providers; every `quality_score` and `operational_score` is `null`. Its populated coverage values measure supplied documentation, not v1.0 quality, qualification, capacity or dispatch permission.
- No computation path or deterministic formula tests were found for the complete confidence, paired-comparison, qualification, normalization or tier derivation pipeline. Existing workflow tests explicitly protect the `NOT_PRODUCED` boundary rather than prove that pipeline exists.

`NOT_IMPLEMENTED` below means no implementation of that **v1.0 assessment computation** was found in the inspected active paths. It does not deny the existence of separate operational capability/acceptance/admission checks. `NOT_PRODUCED` is the actual MI quality projection value. `POPULATED` describes existing data, not proof of valid qualification.

## 1. Authority, evidence and limits

Read in full: [AGENTS](../AGENTS.md), [product contract](PRODUCT_CONTRACT.md), [status](PROJECT_STATUS.md), [documentation index](README.md), [frozen v1.0](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md), and [exact-15 Bible](advanced-router-bible.md). Mathematical references below use v1.0 section numbers; source/test line references refer to the inspected baseline.

Input integrity:

| Input | SHA256 |
|---|---|
| Frozen v1.0 file | `f9c36988a187566177e4303934550d3327f493da8e215f35c3e4f13bc18b847c` |
| `E:/hermes/attachments/hermes_documentation_mission_pack.zip` | `a66e264533f7cb2c0a3cf39a2dbeb5de8c17289943328f0c8eb73c4ed4c9f15c` |
| Pack member `hermes_documentation_mission_pack/docs/06-model-provider-intelligence-and-scoring.md` | `ed95dd3717174f81a4a693d6a77a24738a8ebe2e0aa21f1cef28f2e3b64174a6` |

The pack mission and adoption guide were read directly from the ZIP without extraction. No external consultation was used. `X:/P0-HOST-CORE-GATE/MISSION_STATE.md` is missing; this historical reference did not block read-only work. Initial Git tree was clean. Other documentation writers subsequently modified their assigned canonical files; their work was preserved and is not part of this audit's evidence or authorship. No claim about installed production execution is made from checkout inspection. The stale prunable worktree listed by Git was not used or modified.

### Current adoption of historical operational notes

The frozen contract's fixed `sealion coding` Main language (§2.2, §12.1, §13.1, §14.1) and initial `not started`/inventory/principle-source metadata are historical. Current owner direction makes Main session-selected and pinned, not a universal fixed model. The Bible supplies the exact 15 principles; v1.0 §12.3's missing-source note no longer describes source availability. Neither change authorizes altering the frozen mathematics. The pack adoption guide correctly distinguishes these matters.

## 2. Profile, gates and evidence crosswalk

| v1.0 requirement | Exact rule / required scope | Inspected implementation and status |
|---|---|---|
| §2–§4 identity and taxonomy | Separate Model, Provider, Route; route/profile-specific evidence. `p=(r,t,s,c,k,m,w,h)`: role, primary category, subtype, complexity, risk, candidate mode, workflow and explicit requirements. Exactly COORDINATOR/SPECIALIST; seven task categories; CODE_REVIEW and SECURITY_REVIEW separately; independent complexity/risk; ONE_SHOT/AGENTIC/HYBRID. | Worker projects model/provider/route alias/upstream identity and metadata (`worker.py:13–75,106–168`); MI pending/fact records are keyed by model (`intelligence.py:48–77,272–334`). This is partial identity/fact support, not a complete canonical profile assessment schema. Full sparse route/profile qualification NOT_IMPLEMENTED. |
| §3.8–§3.9 sparse scope | LIGHTWEIGHT is a derived view, not role/category. Absent profiles NOT_ASSESSED; no role/task/subtype/mode/complexity/risk/route inheritance. | MI review groups observations by selected model and includes task/category/mode when recorded (`intelligence.py:768–842`). No full sparse suitability matrix computation. |
| §4 evidence | Provenance DOCUMENTED/CONFIGURED/OBSERVED/INDEPENDENTLY_VERIFIED; applicability DIRECT/COMPARABLE/CONTEXTUAL/INCOMPARABLE/UNKNOWN; sufficiency SUFFICIENT/PROVISIONAL/INSUFFICIENT/UNKNOWN. Preserve conflicts and fingerprints. | Provenance allowlist, sourced records, missing/conflicting values and restricted registration implemented (`intelligence.py:15–45,184–334`). Labels are retained, not independently verified. Full applicability/sufficiency/fingerprint evaluator NOT_IMPLEMENTED. |
| §4.7 maturity | Independent comparable scenario count: 0 UNKNOWN; 1–9 EXPLORATORY; 10–29 PROVISIONAL; 30–99 ESTABLISHED; >=100 EXTENSIVE. Count does not establish qualification. | Review `samples` counts selected recorded attempts, not independent scenarios (`intelligence.py:789–836`). Maturity classification NOT_IMPLEMENTED; must not relabel this count as scenario evidence. |
| §5.1 gate composition | FAIL if any mandatory gate FAIL; otherwise INDETERMINATE if any is INDETERMINATE; otherwise PASS. NOT_APPLICABLE requires explicit profile justification. Confirmed failure takes precedence over unknown. | Full v1.0 gate combiner NOT_IMPLEMENTED. Operational rejection/access checks are separate, not substitute statistical gates. |
| §5.2–§5.3 qualification | `G=Gate(G_cap,G_evidence,G_acceptance,G_quality,G_critical,G_reliability,G_role,G_mode)`; PASS → QUALIFIED; FAIL → NOT_QUALIFIED; INDETERMINATE → INDETERMINATE. Comparison follows absolute qualification. | Full eight-gate assessment NOT_IMPLEMENTED; registration reports INSUFFICIENT_EVIDENCE / UNRANKED / RESTRICTED (`intelligence.py:337–458`). |
| §5.4, §7.12 hierarchy | Efficiency never establishes absolute qualification. Operational optimization requires both qualified, practical quality equivalence, mandatory reliability PASS, comparable measurements/units, fixed anchors and adequate uncertainty. | MI does not produce an operational score or empirical preference. Scheduler external-score ordering is a different path (section 7 below), not evidence that this hierarchy has been implemented. |
| §9–§10 views/reproducibility | Four derived A–D views sharing exact profile, inventory/evidence/policy versions, cohort/date; explicit counts, missingness, estimates, bounds, provenance and reasons. | Registry hash, overlays and run context/history exist (`worker.py:155–165`; `intelligence.py:80–95,734–765,945–1014`). Not a complete common v1.0 assessment/pairwise dataset or four derived matrices. NOT_IMPLEMENTED as a full assessment output. |

Mandatory capability semantics remain: exact verified requirement or verified subset covering it PASS; absent demonstration/conflict INDETERMINATE; confirmed unsupported requirement FAIL. Tool calling alone cannot qualify Agentic; Specialist scores cannot qualify Coordinator; Code Review cannot qualify Security Review. Capacity/RPM rules are operational restrictions, not rubric dimensions or quality gates.

## 3. Rubric crosswalk — every dimension and weight

Weights below are percentages, in exact contract order. Each dimension grade is in `[0,1]`; scale anchors are `0, .25, .50, .75, 1`. Intermediate grades require a defined evaluation method. All numerical weights are PROVISIONAL; structures are frozen. **Each row is method-defined, calculation NOT_IMPLEMENTED, v1.0 quality NOT_PRODUCED.**

| v1.0 | Profile | Exact dimension = weight | Sum |
|---|---|---|---:|
| §6.2 | IMPLEMENTATION | Behavioral correctness/implementation validity beyond mandatory acceptance 45; completeness 20; robustness/edge cases 15; maintainability/clarity 10; integration quality/consistency 10 | 100 |
| §6.3 | DEBUGGING diagnosis + resolution | Root-cause accuracy 35; fix correctness 30; validation/supporting evidence 20; regression avoidance 10; explanation quality 5 | 100 |
| §6.3 | DEBUGGING diagnosis-only | Root-cause accuracy 50; supporting evidence 25; causal reasoning vs symptoms 15; appropriate uncertainty 5; explanation quality 5 | 100 |
| §6.4 | REPOSITORY_ANALYSIS | Factual accuracy 40; evidence traceability 25; relevant coverage 20; dependency/execution-path understanding 10; clarity 5 | 100 |
| §6.5 | ARCHITECTURE_DESIGN | Technical correctness/feasibility 30; constraint satisfaction beyond mandatory compliance 25; trade-off analysis 20; failure-mode/risk awareness 15; maintainability/evolution 10 | 100 |
| §6.6 | CODE_REVIEW | Coverage of independently established reference concerns 35; precision/false-positive control 25; severity assessment 15; evidence quality 15; actionability 10 | 100 |
| §6.6 | SECURITY_REVIEW | Accuracy of established security-control/compliance assessments 35; precision/unsupported-claim control 25; risk/impact classification 15; evidence/traceability 15; defensive corrective guidance 10 | 100 |
| §6.7 | TESTING_VERIFICATION | Effective verification of established incorrect behavior 35; test correctness/executability 25; relevant behavioral coverage 20; edge/failure-path coverage 15; maintainability 5 | 100 |
| §6.8 | DOCUMENTATION_SYNTHESIS | Factual correctness 35; completeness 20; evidence/source fidelity 20; clarity/usability 15; appropriate uncertainty/limitations 10 | 100 |
| §6.9 | COORDINATOR | Task understanding/contract preservation 20; planning/decomposition 20; Specialist assignment reasoning 15; evidence integration/synthesis 15; verification/error recognition 15; context/continuity management 10; communication/clarification 5 | 100 |

No missing dimension may be removed and remaining weights renormalized. Mandatory acceptance is separate and cannot be rescued by rubric points. Coordinator needs direct workload-scoped evidence, never an average of Specialist scores.

## 4. Statistical formula crosswalk

Notation follows v1.0. `UNKNOWN` is not zero. All rows in this section are **NOT_IMPLEMENTED as v1.0 computations** in the inspected MI engine/worker; raw outcome/history fields are populated separately. Existing tests cited in section 8 do not test these formulas.

| v1.0 | Exact formula / decision and edge conditions |
|---|---|
| §7.1–§7.3 endpoints/population | Keep content acceptance, E2E acceptance, graded accepted-output quality, critical incidence, component reliability, workflow reliability, accepted-result latency and resources/accepted task separate. Attribution ATTEMPT / ROUTE_WORKFLOW / TASK_EXECUTION. Report independent scenarios, attempts, workflows, evaluable outputs, accepted outputs and unknown outcomes separately. No universal aggregate. |
| §7.4 content | `A_C=1` iff all mandatory content criteria pass, `0` if any fails, UNKNOWN if not adjudicable. `P_C_hat=x_content_accepted/(x_content_accepted+f_content_rejected)`. Technical failure without content is excluded from this denominator, not erased from E2E/reliability. |
| §7.4 E2E | `A_E=1` accepted within assessed scope; `0` confirmed unsuccessful; UNKNOWN unestablished. `P_E_hat=n_accepted_tasks/n_adjudicated_submitted_tasks`. Confirmed in-scope technical failure/final timeout/no output/unusable output/mandatory failure/incomplete workflow is 0; missing/unexecuted/unresolvable is UNKNOWN. |
| §7.4 missingness | For successes `x`, failures `f`, unknown `u`: `P_possible=[x/(x+f+u),(x+u)/(x+f+u)]`. This is sensitivity, NOT a confidence interval. Zero denominator UNKNOWN; if unknowns can change decision, retain INDETERMINATE/UNRESOLVED. Do not multiply content and E2E probabilities. |
| §7.5 exact binomial | `L_B=0` if `x=0`, otherwise `BetaQuantile(alpha;x,n-x+1)`; `U_B=1` if `x=n`, otherwise `BetaQuantile(1-alpha;x+1,n-x)`. `n=0` UNKNOWN. For `x=n`, `L_B=alpha^(1/n)`. Zero-failure sample requirement `ceil(ln(alpha)/ln(p_min))`. These are one-sided tail-error bounds, subject to independent comparable binary observations. |
| §7.6 grade/mean | `Q_j=100*sum_l(w_l*x_jl)`; `w_l>=0`, `sum w_l=1`, `0<=x_jl<=1`. `Q_bar=sum_j(Q_j)/n_Q` over independent accepted fully graded outputs. `n_Q=0` UNKNOWN. Missing dimensions disclosed, not reweighted. |
| §7.6 one-sided Hoeffding | For independent bounded observations `[a,b]`, `h_one=(b-a)*sqrt(ln(1/alpha)/(2*n))`; `L_one=max(a,X_bar-h_one)`, `U_one=min(b,X_bar+h_one)`. Each direction separately has confidence >=`1-alpha`; both do not constitute a two-sided interval at that same error. |
| §7.6 two-sided Hoeffding | `h_two=(b-a)*sqrt(ln(2/alpha)/(2*n))`; `CI=[max(a,X_bar-h_two),min(b,X_bar+h_two)]`. Quality uses `[0,100]`. Two-sided quality gate PASS if lower >=`Q_min`; FAIL if upper <`Q_min`; otherwise INDETERMINATE. A predeclared lower-only test may use the one-sided lower bound. |
| §7.7 critical incidence | `F_C_hat=c/n_C`; upper `F_C,U=U_B(c,n_C,alpha)`. Zero observed events: `F_C,U=1-alpha^(1/n_C)`. Individually disqualifying authoritative event causes FAIL. Universal tolerances PENDING; undefined mandatory assurance INDETERMINATE, not an invented threshold. |
| §7.8 reliability | Per component `R_j_hat=s_j/n_j`, bounds `L_B(s_j,n_j,alpha), U_B(s_j,n_j,alpha)`. Workflow `R_W_hat=n_technical_workflow_successes/n_adjudicated_workflows`. Required lower bound >= explicit component floor; `G_R=Gate(G_R1,...,G_Rd,G_RW)`. No component averaging/multiplication without dependency model. Missing mandatory floor INDETERMINATE. Technical success may coexist with content failure. |
| §7.9 minimum gate | `G_min(L,U,T)`: PASS if `L>=T`; FAIL if `U<T`; else INDETERMINATE. |
| §7.9 maximum gate | `G_max(L,U,T)`: PASS if `U<=T`; FAIL if `L>T`; else INDETERMINATE. Failure to prove PASS is not proof of FAIL. |
| §7.9 multiplicity | Where Bonferroni selected: `alpha_bound=alpha_family/M`. Declare family, count and adjustment; multiple unadjusted bounds do not establish simultaneous coverage. |
| §7.10 paired C | Common adjudicable-content set `S_C`; `D_C,j=A_C,i,j-A_C,k,j` in `[-1,1]`; `D_C_bar=sum(D_C,j)/abs(S_C)`. Not unconditional task completion. |
| §7.10 paired E known | Common comparable task scenarios `S_E`; known `D_E,j=A_E,i,j-A_E,k,j` in `[-1,1]`, mean over common scenarios. Unknown pairs must not be silently dropped. |
| §7.10 paired E unknown | Candidate intervals `[l_i,j,u_i,j]`, `[l_k,j,u_k,j]` imply difference `[l_i,j-u_k,j,u_i,j-l_k,j]`. Set `L_bar=sum(l_j)/n`, `U_bar=sum(u_j)/n`, `H_E=2*sqrt(ln(2/alpha)/(2*n))`; `CI_E=[max(-1,L_bar-H_E),min(1,U_bar+H_E)]`. Retain full unknown interval; invalid independence/comparability/adjudication assumptions leave descriptive/unresolved results. |
| §7.10 paired Q | Jointly accepted fully graded comparable set `S_Q`; `D_Q,j=Q_i,j-Q_k,j` in `[-100,100]`; mean over `S_Q`. Report common total/evaluable/jointly accepted scenarios, per-candidate rejection/unknown counts and marginal accepted-output quality. |
| §7.10 paired intervals | For bounded difference `[a,b]`, `H=(b-a)*sqrt(ln(2/alpha)/(2*n))`; `CI_D=[max(a,D_bar-H),min(b,D_bar+H)]`. C/E ranges `[-1,1]`, Q `[-100,100]`; partial E uses interval extension. Include all required endpoints in multiplicity family. |
| §7.11 endpoint relations | Higher-is-better interval `[L,U]`: superior `L>delta`; inferior `U<-delta`; equivalent `L>=-delta AND U<=delta`; otherwise unresolved. Non-inferior `L>=-delta`. |
| §7.11 quality superiority | Both absolutely qualified, applicable/comparable evidence; non-inferior on EVERY required C/E/Q endpoint and superior on AT LEAST ONE; no contradictory mandatory condition. Do not average C/E/Q. |
| §7.11 quality equivalence | Every required endpoint CI contained in its `[-delta,+delta]`. Overlap does not establish equivalence; lack of superiority does not establish equivalence. Opposing material endpoint advantages remain INCOMPARABLE absent explicit resolving requirement. Speed/cost cannot resolve quality conflict. |

### Provisional risk parameters — exact verification

| Risk | `Q_min` | `P_C,min` | Nominal one-sided confidence | `delta_C` | `delta_E` | `delta_Q` |
|---|---:|---:|---:|---:|---:|---:|
| LOW | 75 | .80 | .90 | .03 (3 pp) | .03 (3 pp) | 3 |
| MEDIUM | 82 | .90 | .95 | .02 (2 pp) | .02 (2 pp) | 2 |
| HIGH | 88 | .95 | .95 | .01 (1 pp) | .01 (1 pp) | 1 |
| CRITICAL | 92 | .99 | .99 | .005 (.5 pp) | .005 (.5 pp) | .5 |

These match v1.0 §7.9/§7.11 and the pack. A stricter Task Contract wins. These are not universal reliability floors or E2E acceptance floors. Critical failure budgets and universal reliability floors remain PENDING service objectives. Confidence must be paired with the declared sidedness and multiplicity handling.

Numerical sanity check, not a new assessment: `.05**(1/7) = 0.6518363448688391`, agreeing with the contract's approximately .652 lower bound for 7/7 at unadjusted one-sided 95%. `ceil(log(.05)/log(.95))=59` for the corresponding zero-failure .95 success-probability target. These arithmetic checks are not an implementation of general beta quantiles.

## 5. Operational and context formula crosswalk

All operational formulas below are **NOT_IMPLEMENTED as the v1.0 scoring pipeline**. Stored duration/token/latency fields are not normalized scores or uncertainty-supported comparisons.

| v1.0 | Exact formula / constraints |
|---|---|
| §7.13 normalization | For `0<G<B` and nonnegative lower-is-better `x`: `N=100` if `0<=x<=G`; `N=100*ln(B/x)/ln(B/G)` if `G<x<B`; `N=0` if `x>=B`. UNKNOWN input or missing anchors → UNKNOWN; negative input invalid. Fixed workload/unit/version anchors independent of candidates; no candidate-relative min-max. Poor anchor is not a hard limit or permission. |
| §7.14 reliability utility | `f_W=1-R_W_hat`; `R_N=N(f_W;G_f,B_f)`. Illustrative PROVISIONAL anchors `G_f=.001` (0.1%), `B_f=.05` (5%), not floors. For reliability CI `[R_L,R_U]`: `R_N,L=N(1-R_L)`, `R_N,U=N(1-R_U)` using same anchors. Direct workflow reliability, not component average. |
| §7.15 latency | Accepted task `T_j=t_accepted,j-t_submitted,j`, including applicable queue, dispatch/generation, iterations/tools, retries/fallback, coordination/aggregation and final validation. Separate route/task boundaries. Nearest-rank `T_p=T_(ceil(p*n))`, P50/P95 at `.50/.95`. `L50=N(T50;G50,B50)`, `L95=N(T95;G95,B95)`; `L=.40*L50+.60*L95`. |
| §7.15 uncertainty/deadline | Quantile intervals use order-statistic ranks selected with declared two-sided binomial tails; non-informative endpoints 0/+infinity, transformed monotonically through N (lower-is-better reverses interval endpoints). `P_D_hat=n_accepted_by_deadline/n_adjudicated_submitted`. Hard deadline not offset by good median. Workload latency anchors PENDING; normalized latency/ranking UNKNOWN until calibrated. |
| §7.16 resource point | For exact comparable unit `u`, `C_accepted^(u)=sum_j(C_j^(u))/n_accepted`. Include scoped successful/failed attempts, repeated context, iterations, retries/fallback, coordination/aggregation and tools' model calls without double counting inclusive totals. Zero accepted → UNKNOWN. Tokens/credits/currency/quotas not interchangeable. |
| §7.16 resource uncertainty | Given defensible per-submitted-task bound `C_max`, derive mean resource CI `[C_L,C_U]` by bounded-mean method and E2E acceptance CI `[P_L,P_U]` with simultaneous coverage: accepted-cost bounds `[C_L/P_U,C_U/P_L]`. `P_L=0` → uninformative upper; `P_U=0` → undefined. Without defensible bound/valid analysis, descriptive points only. |
| §7.16 resource utility | `E=N(C_accepted;G_C,B_C)`; input CI `[C_L,C_U]` maps to `E_L=N(C_U)`, `E_U=N(C_L)`. Workload/accounting anchors PENDING; illustrative 5,000/50,000 tokens not universal constants. |
| §7.17 operational score | Only after quality equivalence and mandatory reliability PASS: `O=w_R*R_N+w_L*L+w_E*E`, nonnegative weights sum 1; components and O `[0,100]`. Profile chosen BEFORE candidate results. Any positively weighted missing/incomparable input → UNKNOWN; no weight redistribution. |
| §7.18 operational CI | Simultaneous components: `O_L=w_R*R_N,L+w_L*L_L+w_E*E_L`, analogous upper. `CI_deltaO=[O_i,L-O_k,U,O_i,U-O_k,L]`. PROVISIONAL `delta_O=3`; lower >3 → i preferred; upper <-3 → k preferred; whole CI within `[-3,3]` → equivalent; otherwise unresolved; required input absent → insufficient operational evidence. No point-only winner/tie or arbitrary identifier tie-break. |
| §9.3 context | For applicable known compatible upper bounds: `C_upper=min(C1,...,Cn)` (not verified usable capacity). Only when shared input/output accounting and all terms established: `C_usable=C_verified-C_overhead-C_reserved_output`. Not valid for independently separated input/output budgets. Full six-way documented/configured/verified/effective-reasoning/task-usable/output distinction is not calculated by MI projection. |

| Operational profile | `w_R` | `w_L` | `w_E` | Sum | Initial mapping (§7.17) |
|---|---:|---:|---:|---:|---|
| BALANCED | .40 | .30 | .30 | 1 | General bounded Specialist |
| INTERACTIVE | .35 | .45 | .20 | 1 | Explicit interactive/latency-sensitive |
| AGENTIC_STABLE | .50 | .25 | .25 | 1 | Multi-stage Agentic / iterative Hybrid |
| BATCH_EFFICIENT | .40 | .15 | .45 | 1 | Explicit background/batch |

All profile and latency weights and `delta_O=3` are PROVISIONAL and exactly match the pack. Risk changes assurance gates, not these weights by default. Latency descriptive bands (§7.15): `<20` descriptive; `20–49` preliminary median; `50–99` P90 descriptive/P95 uncertain; `100–199` P95 provisional; `>=200` potentially comparable subject to uncertainty. These are evidence bands, not qualification or permission.

## 6. Preference derivation crosswalk

**All v1.0 pairwise/tier derivations below are NOT_IMPLEMENTED in the MI projection.** Operator priority lists are not derived tiers.

- §8.3: `i ≻ k` only if quality-superior OR quality-equivalent and operationally preferred. `i ~ k` only when BOTH quality and operational equivalence established. Quality equivalence with missing/unresolved operations is not CO-PRIMARY.
- §8.4–§8.5: Declare qualified cohort `C_p`, profile, exclusions/reasons, inventory/evidence/policy snapshot. PRIMARY requires `abs(C_p)>=2` and `i ≻ k` for EVERY other member.
- §8.6: CO-PRIMARY set `S`, `abs(S)>=2`, requires EVERY distinct pair in S directly equivalent and EVERY member preferred to EVERY outside qualified candidate. No transitive-equivalence assumption.
- §8.7: SECONDARY only for qualified candidates demonstrably dominated by every member of an established leading candidate/group; never automatic fallback order.
- §8.8: One qualified route, missing comparisons, quality conflict, operational gaps or no uniquely defensible leader → QUALIFIED_UNRANKED where applicable. Do not force total ranking.
- §8.9–§8.11: CONDITIONAL scope, operational RESERVE/ACTIVE/DISABLED/RETIRED, qualification, maturity, sufficiency, quality relation and operational relation remain separate axes. No candidates ≠ all demonstrably fail ≠ insufficient evidence. Missing evidence must not manufacture NOT_QUALIFIED.

## 7. Existing calculations that must not be mistaken for v1.0

### Scheduler diagnostic and external-score paths

`router/scheduler.py:28–90` parses legacy `correct/total` fields and averages available coding/debugging/architecture/review ratios. It explicitly returns `comparable=False`, labels the average DIAGNOSTIC ONLY, and states that shared source text does not prove comparability. This is **not** a v1.0 rubric: it averages task domains and omits missing fields. Its deliberate noncomparability fence matters; do not repurpose it as the approved formula.

A separate path, `_apply_evaluations` / `_rank_by_quality` (`scheduler.py:475–535`), accepts supplied external integer scores when all eligible records meet source/cohort/method/capability/expiry checks, then orders by descending score, ascending point latency, and inventory order (legacy callers otherwise use identifiers). Without all comparable records it orders by inventory/identifier, explicitly not empirical quality. This path does not derive Clopper–Pearson/Hoeffding bounds, C/E/Q relationships, equivalence or v1.0 tiers. It must not be advertised as v1.0 qualification or operational-equivalence enforcement; a metadata cohort check alone is not the contract's full comparison evidence.

### Documentary coverage (implemented and populated, separately authorized)

`scripts/initial_provider_assessment.py:9–32` computes `20*sum(five coverage booleans)` for numeric rate text, presence of quota keys, digit-bearing context text, nonempty model list and tool-documentation text. `build` sorts coverage descending then provider name (`:35–57`). This is documentation ordering, not quality ranking. It returns quality/operational scores `None`, `automatic_update=False`, `dispatch_enabled=False`, account headroom/tool workflow UNKNOWN, with retired exclusions retained. The implementation tests *presence/text*, not whether facts are independently true, numeric context semantics are valid, or tool workflows work. A quota key can be present without a verified usable quota.

`docs/provider-documentary-assessment-2026-12-30.json` is POPULATED: 27 unique entries, null quality/operational scores throughout. [Initial assessment](INITIAL_DOCUMENTARY_ASSESSMENT_2026-12-30.md) labels coverage and owner shortlists explicitly. Existing registry `coding_score` strings, `evaluation.score`, execution acceptance and duration/token records are also populated metadata/observations, not statistically qualified v1.0 scores.

## 8. Source/test evidence and actual checks

Tests were read, not executed in this read-only audit: running the existing suite would create disposable databases/fixtures and caches outside this child file's write scope. No historical suite count is promoted to a fresh result.

| Inspected test reference | What its assertions actually establish |
|---|---|
| `tests/test_model_intelligence_workflow.py:45–167` | Restricted registration; retained provenance/unknowns/conflicts; no secret/unproven fields; no dispatch authority from registration. |
| Same file `:170–236` | Preference/access separation, patch merge, approval/activation and stale-proposal rejection. Not empirical scoring. |
| Same file `:239–317` | History explanation and explicit conditional observations; quality NOT_PRODUCED; no comparative change; ambiguous adapter invocation not promoted to sample. |
| Same file `:367–438` | Allowlisted metadata including stored score 72; explicit non-approved-score interpretation; credential redaction. Stored fixture value is not a calculated grade. |
| `tests/test_model_intelligence_e2e.py:44–197` | Standalone worker/operator workflow, synthetic durable record, quality NOT_PRODUCED, approval/activation/rollback; no canonical catalog enablement. Not public Hermes CLI or provider acceptance. |
| `tests/test_intelligence_flow.py:9–61` | Controlled routing preference version pinning/rollback and revocation before dispatch; not numerical qualification. |
| `tests/test_intelligence_history_compat.py:83–281` | Legacy dispatch records not capability samples; model isolation; read-only bytes/schema preservation; missing history/database behavior; current/legacy deduplication and subprocess reader. |
| `tests/test_initial_provider_assessment.py:5–18` | 60-point partial coverage, no invented quality/dispatch/automatic update, and retired-provider exclusion despite rate. |

Checks actually executed during this audit (all exit 0):

1. Git root, branch, full HEAD, upstream, clean initial status and ahead/behind `0/0`; later status distinguished concurrent parent documentation edits. No fetch/provider operation by this child.
2. Read ZIP members in memory and calculated the SHA256 values in section 1; frozen contract hash matches its previously recorded value.
3. Parsed the ten rubric tables directly from v1.0: count 10, totals `[100,100,100,100,100,100,100,100,100,100]`; asserted each exact vector occurs in the pack adoption guide. Four operational profile sums `[100,100,100,100]` verified by arithmetic; risk/margin/anchor/latency parameters manually cross-checked to contract sections above.
4. Checked the contract's 7/7 numerical example and zero-failure sample-count expression using Python arithmetic (section 4).
5. Called `_empty_evidence_review` and `_evidence_review` with a solely in-memory SQLite connection and one explicitly synthetic observation: observed `samples=0/1`, quality NOT_PRODUCED, confidence/provider reliability UNKNOWN, comparative change false. No database file/fixture was created.
6. Parsed the existing documentary JSON without mutation: 27 rows, 27 unique provider identities, only null quality and operational values.
7. Searched active Python paths for confidence/operational-profile implementations (`Clopper`, `Hoeffding`, `beta.ppf`, `betainc`, `AGENTIC_STABLE`, `BATCH_EFFICIENT`) and traced the actual score-bearing engine, worker, Scheduler, script and tests rather than treating similarly named archived/installed copies as active calculations.

These checks verify source/report interpretation and documentary arithmetic, not empirical model quality, statistical calibration, operational activation, or full formula implementation.

## 9. Adoption-guide discrepancies and required clarifications

The supplied pack is substantially faithful but is a summary, not a replacement specification:

1. **Numerical freeze wording:** §4.1 says “frozen weight” and §4.2 is titled “Frozen task/role rubric weights,” although its body correctly calls the numerical calibration PROVISIONAL. V1.0 freezes rubric structures, NOT validated weights. Prefer “contract-listed provisional weights.” No numerical vector mismatch was found.
2. **Negative normalization input:** pack §5's first branch says `x<=G`, omitting v1.0's `0<=x`. Its introduction calls x lower-is-better but does not expressly reject negative measurements. Retain explicit nonnegative domain and invalid-negative rule; otherwise a literal implementation would grant 100 to invalid negative input. Also retain UNKNOWN for missing/invalid anchors and `0<G<B`.
3. **Mathematical compression:** beta-quantile limits, one/two-sided Hoeffding expressions, missingness sensitivity, partial E2E interval, multiplicity, critical/reliability bounds, resource ratio uncertainty, order-statistic latency uncertainty, context arithmetic and operational interval comparison are referenced/omitted rather than fully reproduced in the pack. Not contradictory when read with its sole-authority link, but not sufficient as standalone implementation instructions. Sections 4–6 above enumerate those obligations.
4. **Profile shorthand:** pack §1's final tuple element says required capabilities; canonical `h` also includes context/output, acceptance, latency/resource requirements (§3.9). Do not narrow h to capability names or omit its other mandatory conditions.
5. **Mean quality scope:** pack §4.1 says fully graded comparable outputs; preserve v1.0's independent accepted evidence-unit requirement and disclose denominators/missing outcomes. A count of attempts is not an independent-scenario count.
6. **Operational tier detail:** pack §5.2 correctly names tiers/no forced ranking, but omits the all-pairs/all-outsiders quantifiers and dual quality+operational equivalence prerequisite for CO-PRIMARY. Implement from §8, not a sorted point-score list.
7. **Historical precedence:** fixed-Main and missing-15-source statements are superseded as operational metadata by current owner direction/Bible, not by silently rewriting the frozen file. Pack handles this correctly. Canonical notes should say session-selected/pinned Main without enshrining today's model as a universal default.
8. **Coverage wording:** pack describes numeric context and supplied documentation coverage, while the actual script merely checks a digit in context, a quota key's presence and nonempty tool text. This is presence/completeness screening, not semantic validation or evidence of tools/Agentic reliability. Keep it visibly separate from model score and account headroom.

At audit intake the short existing adoption page (`docs/06-model-provider-intelligence-and-scoring.md`) also said operational optimization follows “quality superiority or practical equivalence only when permitted.” Clarify: quality superiority may establish preference directly, but **operational optimization is permitted only after practical quality equivalence plus the other §7.12 prerequisites**. That page was concurrently being replaced by the parent; this observation is baseline-specific, not an instruction to overwrite parent work.

## 10. Exact-15 principle traceability (method, not enforcement claim)

The Bible has exactly 15 numbered principles. This crosswalk resolves source availability only; it does not turn the Bible's historical enforcement table into current runtime proof.

| # / exact principle | v1.0 relationship |
|---|---|
| 1 Quality First | §1.2/§5/§7.11 qualification before preference; no global leaderboard. |
| 2 Capability Independence | §3.7/§4 exact demonstrated capability and route evidence. |
| 3 Execution Compatibility | §3.7/§3.9/§9.3 explicit mode/tool/context requirements. |
| 4 Quota Is a Constraint | §2.3 availability/quota not intrinsic quality; Scheduler authority. |
| 5 Quality Before Economy | §5.4/§7.12 non-compensatory quality then equivalent-quality optimization. |
| 6 Maximum Practical Performance | §7.12–§7.18 accepted-result reliability/latency/resources under gates. |
| 7 Reserved Capacity | §2.1–§2.3 resource authority retained; assessment grants no reservation. |
| 8 Evidence-Based Routing | §4 applicability/provenance and §8 scoped supported comparisons. |
| 9 Contract-Preserving Fallback | §2.3 invariant 5 and §7.2/§7.10 attribution preserves original requirements/failures. |
| 10 No Unnecessary Calls | §1.4/§11 exclude new probing/evaluator calls and recurring learning. |
| 11 Honest Accounting | §4.10/§7 units, scope, missingness and ACTUAL/ESTIMATED/UNKNOWN. |
| 12 No Blind Retry | §2 existing Router authority; §7.2/§7.10 preserves failed attempts, no scoring retry authority. |
| 13 Controlled Evolution | §0/§10/§11 frozen/versioned policy and excluded automatic promotion. |
| 14 Preserve Working State | §2/§11 no Main/permission/configuration/resource changes from assessment. |
| 15 Minimum Sufficient Evidence | §4/§7.3/§10 sparse applicable evidence with limitations; no continuous observation mechanism authorized. |

## 11. Canonical-guide recheck and pure-estimator feasibility

After the parent installed and expanded the pack guide, its canonical §4.3 was re-read (`docs/06-model-provider-intelligence-and-scoring.md:88–96` at that point in the concurrent edit). It now explicitly supplies exact Clopper–Pearson boundary/beta-quantile formulas, all-success and zero-critical-failure expressions, one-/two-sided Hoeffding formulas, missing-outcome sensitivity, UNKNOWN paired E2E endpoint propagation/CI and Bonferroni adjustment. These additions agree with v1.0. The pack-compression finding in section 9 remains a finding about the immutable ZIP, not a claim that these equations are still absent from the canonical guide. The canonical normalization branch still read `x<=G` on recheck; require `0<=x<=G` and explicit invalid-negative handling. Numerical-weight headings and full profile `h` wording also warrant the section 9 clarifications.

**A pure, offline estimator library is feasible without inventing thresholds.** It can expose contract-exact arithmetic for accepted-output rubric sums, descriptive denominators/missingness, confidence bounds with caller-declared alpha/sidedness/family, paired bounded differences (including unknown E2E), fixed-anchor transforms, resource ratios, and threshold/margin comparisons with explicitly supplied policy inputs. It must return UNKNOWN/INDETERMINATE for absent required inputs and reject invalid domains. Missing critical/reliability floors or workload anchors must not acquire defaults; supplied provisional risk/profile constants must retain their provisional status. A numerical library cannot establish identity comparability, independence, adjudication validity or empirical calibration merely by calculating an interval.

The review boundary should separate (1) tested pure mathematics, (2) validated evidence/profile/cohort schemas and qualification/tier policy, and (3) any explicit integration into advice/Scheduler inputs. Start only under the parent's implementation authority and review; no large pipeline, Scheduler behavior change, automatic rescoring, provider/evaluator call or live qualification is authorized by this audit. General Clopper–Pearson implementation needs a reviewed accurate beta-quantile dependency or numerical method with deterministic reference/boundary tests; the 7/7 shortcut is insufficient. No estimator was implemented here.

## 12. Remaining implementation boundary

A future separately authorized implementation must add deterministic numerical and decision tests for the formulas above, including boundary/zero/missing cases, independence/scope validation, all risk/profile vectors, unknown paired E2E bounds, multiplicity, non-compensatory gates, monotone interval transforms, unknown-positive-weight propagation, and complete pairwise tier requirements. It must preserve provenance/snapshots and advisory-only status, without inventing calibration or obtaining provider evidence by implication.

For this documentation mission the accurate conclusion is: **partial MI workflow implemented; full v1.0 numerical scoring/qualification NOT_IMPLEMENTED; current MI quality NOT_PRODUCED; documentary coverage populated only.** Missing provider access does not prevent generic deterministic formula implementation, but neither documentation coverage nor offline plumbing establishes live qualification or Product Complete.
