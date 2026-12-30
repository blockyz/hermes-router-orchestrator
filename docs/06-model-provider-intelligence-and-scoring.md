# Model and Provider Intelligence — Current Adoption Guide

Initial assessment uses documented capabilities and limits with sources, revisions and UNKNOWN/CONFLICTING fields, plus applicable accepted evidence. `assess_evidence` supplies inventory and sparse A–D views; `score_snapshot` performs numerical calculations only for supplied dimensions under v1.0. Documentary coverage is not a quality score. Independent review for stronger empirical claims and calibration are future evidence work, not initial release gates. `evidence_review` returns Task/Attempt observations by model with Provider attribution; follow `inspect_run` for the exact Run and settlement. Review on demand, never automatically rank, promote or dispatch.

[Product Definition](PRODUCT_DEFINITION.md) · [Execution Contract](PRODUCT_CONTRACT.md) · [Frozen mathematical specification v1.0](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md) · [15 principles](advanced-router-bible.md)

## 1. Authority and purpose

`Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md` is the **sole authority for scoring mathematics**. This guide explains how the product adopts that contract alongside the current Hermes-native planning and managed execution architecture. Do not replace, simplify, or silently recalibrate the v1.0 formula.

The objective is not a universal model leaderboard. Assess the exact Model + Provider + Route against a specific profile:

`(role, task category, subtype, complexity, risk, candidate mode, workflow profile, explicit capabilities/context/output/acceptance/latency/resource requirements h)`.

The exact Route is the primary operational suitability unit. Preserve underlying Model and Provider identities separately. Unknown aliases remain unresolved; no implicit cross-route qualification inheritance is allowed.

## 2. Critical distinction: formula contract versus implementation status

The v1.0 document freezes the methodology and its mathematical specification. It labels many numerical parameters `PROVISIONAL`; those numbers are not empirical facts or validated service objectives.

The current implementation includes an explicit on-demand `score_snapshot` operation in `router/intelligence.py`, backed by dependency-free `router/scoring.py` and `router/scoring_math.py`. It calculates the v1.0 rubrics, confidence bounds, gates, comparisons, operational metrics and tiers from explicitly submitted versioned snapshots. See [current numerical audit](SCORING_IMPLEMENTATION_AUDIT.md) for exact methods and tests. Its boundary remains important:

- Submitted provenance, independence and comparability assertions are not independently established by arithmetic.
- Ordinary execution-history review still returns `quality_score: NOT_PRODUCED`; no ledger-to-qualified-evidence adapter or automatic scoring/promotion was added.
- Static `assess_evidence` ingestion validates fingerprints, identities, provenance and conflicts; an out-of-band application review binds the exact bundle digest. JSON cannot supply that authority. Four sparse A–D matrix views derive from the same assessments. See [integration evidence](MISSION_ASSESSMENT_INTEGRATION.md). Actual source authenticity/adjudication, route qualification and ledger-to-benchmark conversion are not established by this validation.
- All contract calibration parameters remain PROVISIONAL. Documentary coverage and stored evaluation metadata are not empirical quality scores.
- The numerical calculation pipeline is implemented; the complete evidence-to-assessment product pipeline is not yet established.

The old v1.0 freeze contains dated operational notes (including an earlier fixed `sealion coding` Main assignment), and §0/§12 contains initial-assessment metadata that predates current implementation and the authoritative 15-principle Bible. Those historical statements do not override current user decisions: Main is session-bound, and the exact 15 principles are in `advanced-router-bible.md`. Preserve the v1.0 mathematical rules while clearly superseding stale operational notes in this adoption guide; do not rewrite the frozen formula to conceal history.

## 3. Qualification sequence — non-compensatory

For each exact Route and profile:

1. Verify identity and evidence applicability (`DIRECT`, `COMPARABLE`, `CONTEXTUAL`, `INCOMPARABLE`, `UNKNOWN`).
2. Assess every mandatory capability.
3. Establish evidence sufficiency and disclose sample/independence/conflict/missingness.
4. Apply acceptance gates.
5. Apply task-specific graded-quality gates.
6. Apply critical-failure gates.
7. Apply component and workflow reliability gates.
8. Establish direct role qualification (`COORDINATOR` or `SPECIALIST`).
9. Establish mode qualification (`ONE_SHOT`, `AGENTIC`, `HYBRID`).
10. Only after absolute qualification, compare quality.
11. Only after quality equivalence and mandatory reliability gates, compare operational efficiency.
12. Derive scoped classification and reasons.

Each mandatory gate is `PASS`, `FAIL`, `INDETERMINATE`, or justified `NOT_APPLICABLE`. A missing requirement is not `NOT_APPLICABLE`. Speed, quota, cost, or token economy cannot compensate for a failed quality/capability/reliability gate.

## 4. The v1.0 quality and statistical formulas

### 4.1 Graded output quality

For accepted output `j`, rubric dimension `l`, contract-listed provisional weight `w_l`, and grade `x_jl` in `[0,1]`:

`Q_j = 100 * Σ_l(w_l * x_jl)`, with `Σ w_l = 1`.

Mandatory acceptance remains separate; a mandatory failure cannot be offset by a high weighted grade. Missing rubric dimensions must not be silently dropped or reweighted. Mean quality is calculated only over independent, accepted, fully graded comparable evidence units; attempts are not automatically independent scenarios.

### 4.2 Contract-listed provisional task/role rubric weights

All weights below are exactly those in v1.0, shown in the listed dimension order. They are methodological values but remain subject to the contract's stated PROVISIONAL status for numerical calibration.

| Profile | Dimension weights |
|---|---|
| Implementation | 45 / 20 / 15 / 10 / 10 |
| Debugging (diagnosis + resolution) | 35 / 30 / 20 / 10 / 5 |
| Debugging (diagnosis-only) | 50 / 25 / 15 / 5 / 5 |
| Repository Analysis | 40 / 25 / 20 / 10 / 5 |
| Architecture Design | 30 / 25 / 20 / 15 / 10 |
| Code Review | 35 / 25 / 15 / 15 / 10 |
| Security Review | 35 / 25 / 15 / 15 / 10 |
| Testing / Verification | 35 / 25 / 20 / 15 / 5 |
| Documentation / Synthesis | 35 / 20 / 20 / 15 / 10 |
| Coordinator | 20 / 20 / 15 / 15 / 15 / 10 / 5 |

Coordinator is independently evaluated; do not average Specialist scores to infer Coordinator capability. Code Review does not establish Security Review. ONE_SHOT evidence does not qualify AGENTIC/HYBRID.

### 4.3 Acceptance and confidence

Keep content acceptance and end-to-end task acceptance separate:

- `P_C = content-accepted / (content-accepted + content-rejected)`; technical no-output failures are excluded from this content-only denominator and attributed to reliability/E2E.
- `P_E = accepted tasks / adjudicated submitted tasks`; confirmed technical failure, timeout, no output, unusable output or incomplete required workflow is an E2E failure. Unresolvable outcomes remain UNKNOWN.

For `x` successes among `n` independent binary observations, use the exact one-sided Clopper–Pearson beta-quantile bounds from v1.0. For a bounded quality measure, use v1.0 Hoeffding bounds with the correct one- or two-sided confidence semantics. Never claim that 7/7 proves 95% reliability; the contract notes the one-sided 95% lower bound is about 65.2% under its independence assumptions.

Unknown outcomes are not silently counted as successes or failures. Preserve missing-outcome bounds and return `INDETERMINATE`/`UNRESOLVED` where they could change the result.

Exact equations (v1.0 §§7.4–7.10; notation `BetaInv(q;a,b)` is the beta quantile):

- `L_B(x,n,α) = 0` if `x=0`, otherwise `BetaInv(α;x,n-x+1)`.
- `U_B(x,n,α) = 1` if `x=n`, otherwise `BetaInv(1-α;x+1,n-x)`.
- For `n=0` both are UNKNOWN. For `x=n>0`, `L_B=α^(1/n)`; zero observed critical failures have upper incidence `1-α^(1/n)`. The all-success sample requirement is `ceil(ln(α)/ln(p_min))` for `0<p_min<1`.
- For independent observations in `[a,b]`, `h_one=(b-a)*sqrt(ln(1/α)/(2n))`; `L_one=max(a,mean-h_one)` and `U_one=min(b,mean+h_one)` each have their declared one-sided coverage. For joint two-sided coverage use `h_two=(b-a)*sqrt(ln(2/α)/(2n))` and `[max(a,mean-h_two), min(b,mean+h_two)]`. Quality uses `[0,100]`; paired C/E differences use `[-1,1]`, Q differences `[-100,100]`. No observations yields UNKNOWN, not zero.
- For known successes `x`, failures `f`, unknowns `u`, possible acceptance lies in `[x/(x+f+u),(x+u)/(x+f+u)]`; this is sensitivity, not confidence. A zero denominator is UNKNOWN.
- Paired E2E outcome bounds `[l_i,u_i]`, `[l_k,u_k]` produce `[l_i-u_k,u_i-l_k]` per scenario. Average the lower/upper endpoints over all `n` comparable scenarios to obtain `meanL,meanU`; `H_E=2*sqrt(ln(2/α)/(2n))` and `CI_E=[max(-1,meanL-H_E),min(1,meanU+H_E)]`. Do not delete unknown pairs or assign them 0/1.
- For simultaneous bounds identify the family and its error budget; if Bonferroni is selected, `α_bound=α_family/M`. These methods do not repair dependence, biased samples, invalid adjudication or incomparable populations. If their assumptions cannot be established, retain descriptive/indeterminate results.

### 4.4 Risk-based provisional gates

| Risk | Quality floor | Content acceptance floor | Nominal one-sided confidence |
|---|---:|---:|---:|
| LOW | 75 | 80% | 90% |
| MEDIUM | 82 | 90% | 95% |
| HIGH | 88 | 95% | 95% |
| CRITICAL | 92 | 99% | 99% |

These are PROVISIONAL. A stricter Task Contract threshold wins. Failure to prove a PASS is not automatically proof of FAIL.

### 4.5 Paired quality comparison

Compare three separate endpoints; never average them into one quality score:

- `C`: paired content acceptance;
- `E`: paired end-to-end task acceptance;
- `Q`: paired graded quality of jointly accepted and fully graded outputs.

For a higher-is-better paired difference interval `[L,U]`, v1.0 practical-equivalence margins are:

| Risk | `δ_C` | `δ_E` | `δ_Q` |
|---|---:|---:|---:|
| LOW | 3 pp | 3 pp | 3 points |
| MEDIUM | 2 pp | 2 pp | 2 points |
| HIGH | 1 pp | 1 pp | 1 point |
| CRITICAL | 0.5 pp | 0.5 pp | 0.5 point |

All are PROVISIONAL. Candidate `i` is quality-superior to `k` only when both qualify, `i` is non-inferior on every required endpoint (`L_e >= -δ_e`), and meaningfully superior on at least one (`L_e > δ_e`), with no contradictory mandatory condition. Quality equivalence requires every applicable confidence interval to be contained within its endpoint's `[-δ,+δ]` band. Overlapping intervals do not prove equivalence; equivalence is not transitive by assumption.

## 5. Operational optimization — only after quality equivalence

V1.0 operational score:

`O = w_R * R_N + w_L * L + w_E * E`, with nonnegative weights summing to 1 and components normalized to `[0,100]`.

`R_N` is normalized direct observed workflow reliability; `L` is normalized end-to-end accepted-result latency; `E` is normalized resources per accepted task. Use fixed, workload-specific good/poor anchors independent of the current candidate set. For a lower-is-better measurement `x` and anchors `0 < G < B`:

- `N(x;G,B) = 100` when `0 <= x <= G`;
- `N(x;G,B) = 100 * ln(B/x) / ln(B/G)` when `G < x < B`;
- `N(x;G,B) = 0` when `x >= B`;
- `N(UNKNOWN;G,B) = UNKNOWN`.

Negative measurements are invalid. Missing or invalid anchors yield UNKNOWN; never award a favorable score to an invalid input. No candidate-relative min-max normalization. No conversion between unlike resource units. Failed/retry/fallback/coordination costs remain included under the defined attribution scope.

### 5.1 Operational profiles (all weights PROVISIONAL)

| Profile | Reliability | Latency | Resources |
|---|---:|---:|---:|
| BALANCED | 40% | 30% | 30% |
| INTERACTIVE | 35% | 45% | 20% |
| AGENTIC_STABLE | 50% | 25% | 25% |
| BATCH_EFFICIENT | 40% | 15% | 45% |

Latency aggregation is `L = 0.40 * L50 + 0.60 * L95` (PROVISIONAL). Operational preference margin `δ_O = 3` points (PROVISIONAL). If any positively weighted input is UNKNOWN, the combined `O` is UNKNOWN; do not redistribute weights.

### 5.2 Preference tiers

`PRIMARY`, `CO-PRIMARY`, `SECONDARY`, and `QUALIFIED_UNRANKED` are scoped pairwise classifications. They are not dispatch or fallback instructions. One qualified candidate may remain `QUALIFIED_UNRANKED`; no forced ranking or identifier-based tie-break is permitted. Scheduler independently applies current eligibility and capacity. For a declared qualified cohort with at least two candidates, PRIMARY must be preferred to every other member. A CO-PRIMARY group must contain at least two members, every distinct pair must have both quality and operational equivalence, and every member must be preferred to every qualified outsider. SECONDARY requires qualification and demonstrated preference by every member of an established leading group. One qualified candidate or unresolved/incomparable comparisons remain QUALIFIED_UNRANKED; do not infer pairwise equivalence transitively.

## 6. Execution suitability versus capacity floor

The product's operational rule is separate from intrinsic quality scoring:

- Managed AGENTIC requires at least 5 **effective** RPM after the strictest applicable provider/account/model/route/shared-pool/local limit.
- `>=5 RPM` does not itself prove tool calling, continuation, tool-result interpretation, state continuity, or Agentic reliability.
- A roughly 1 RPM route may be listed for ONE_SHOT only when it meets the exact task contract and its ONE_SHOT capability/profile is qualified.
- Unknown effective RPM is not treated as satisfying the Agentic floor.
- Provider documentation and local account availability remain different evidence types.

## 7. Static inventory, execution history, and reassessment

- Maintain a prepared, versioned model/route inventory and scoped qualification/preferences.
- Ordinary execution appends per-Task/Attempt/Invocation evidence to SQLite. It does not automatically update model scores, classifications, or active preferences.
- Independent Model Intelligence assessment is explicitly invoked/on-demand, uses a stable evidence snapshot and policy version, and requires operator approval for any preference activation/rollback.
- Preserve accepted and failed attempts, actual/estimated/unknown token use, duration, outcome, mode, route, failure category and acceptance; do not turn a biased conditional execution history into an unbiased benchmark without the assumptions and cohort rules from v1.0.
- No per-request scoring model call, no hidden LLM judge, no runtime reinforcement learning.

## 8. Current provider facts and documentary coverage

The 2026-12-30 static documentary assessment retains 27 supplied Provider entries, including incomplete entries. Its numeric coverage values (20 points each for numeric rate, quota statement, numeric context bound, model list and tool documentation) measure **documentation coverage only**. They are not model-quality values, statistical qualification, route capacity, or dispatch permission.

Keep published limits, local configuration, observations, independently verified account facts and conservative assumptions separate. Record source, scope, date, account tier, shared-pool identity, concurrency, reset windows, and unresolved conflicts. If an account quota cannot be established, its remaining headroom is UNKNOWN. Do not use the largest published tier as the current account balance.

Provider documentation gaps do not block implementing generic model inventory, capacity policy, queueing, fault injection, CLI tests, SQLite reporting, or formula calculation. They do block claiming a route is live-qualified where the required evidence/limits are unknown. Do not probe or spend provider quota solely to improve documentation unless separately authorized.

## 9. Required implementation audit

The Agent must trace every v1.0 equation and gate to a real calculation path and tests. At minimum verify:

- task/role/mode profile identity and route-specific evidence;
- evidence provenance/applicability/sufficiency;
- each task-specific rubric and coordinator rubric;
- content and E2E acceptance denominators and UNKNOWN bounds;
- Clopper–Pearson and Hoeffding calculations with correct one-/two-sided semantics;
- critical-failure and component/workflow reliability bounds;
- paired C/E/Q confidence intervals including unknown E2E outcomes;
- quality superiority/equivalence and multiplicity handling;
- fixed-anchor reliability/latency/resource normalization;
- all four operational profiles and missing-positive-weight behavior;
- preference-tier pairwise relations and non-transitive equivalence;
- reproducibility by policy, inventory and evidence snapshot versions.

A report projection or stored `evaluation.score` field is not proof that these calculations exist. If only part is implemented, identify exactly which parts, add deterministic tests for implemented calculations, and leave missing calculations explicitly `NOT_IMPLEMENTED` / `NOT_PRODUCED`. Do not replace v1.0 with a simplified weighted average.
