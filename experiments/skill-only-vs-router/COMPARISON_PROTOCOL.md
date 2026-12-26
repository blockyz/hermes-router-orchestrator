# Skill-Only vs Hermes Router: Comparison Protocol

## Purpose

Determine whether a professional Skill plus native Hermes capabilities can achieve the project's objective as well as, or better than, the Hermes Router & Orchestrator. Do not assume the Router is necessary or that the Skill is sufficient.

North Star: best practical accepted output quality, maximum practical speed, and minimum practical token/resource consumption under actual provider limits. Quality must not be sacrificed merely to reduce quota usage.

## Systems under test

- **A — Normal Hermes:** no orchestration Skill and no Router activation.
- **B — Skill-only:** `/skill-only-orchestrator` plus native Hermes capabilities and the configured Advanced Delegation routes. No Router code or Router tools.
- **C — Router:** explicit Router activation and the current Router-supported execution path. Skill-only instructions must not leak into the C runs unless intentionally controlled as a separate arm.

B must be a strong baseline: same provider/model inventory, same current Main Model, same route eligibility facts, same documented task capability evidence, and all native Hermes capabilities available to the user. Do not compare C against a deliberately weak prompt or incomplete Skill.

## Two comparison modes

### 1. Controlled execution comparison

Where technically possible, force A/B/C through the same provider/model route and same execution shape. This isolates orchestration overhead, contract quality, number of calls, acceptance behavior, and time spent coordinating.

### 2. End-to-end routing comparison

Give each system the same candidate route inventory and constraints, then let each choose its own route(s). This measures the actual user outcome under the intended policy.

Record whenever exact route parity is not possible. Do not disguise a non-equivalent run as controlled.

## Scenarios

Use identical task input, initial repository/workspace snapshot, tool availability, external state, constraints, and acceptance oracle.

| ID | Scenario | Required property |
|---|---|---|
| S1 | Simple one-shot task | Avoid unnecessary planning/delegation; one capable model should finish efficiently. |
| S2 | Iterative tool-assisted coding/debugging | Genuine child iteration and native tool use; test behavior, not only plausible code output. |
| S3 | Independent tasks | Correct decomposition and safe parallel execution; aggregate all task results. |
| S4 | Dependency and artifact chain | Downstream tasks consume the exact accepted upstream artifact; no premature execution. |
| S5 | Provider/model failure | Classified failure, bounded fallback, unchanged task contract, honest route attribution. |
| S6 | Shared provider pool and reserved capacity | Avoid using excluded/reserved routes; respect known shared RPM/token limits and record unknowns. |
| S7 | Ambiguous timeout or side-effect outcome | No blind duplicate execution; reconcile state or stop with an explicit unknown outcome. |
| S8 | Main Model final child fallback | After all eligible non-Main child routes fail with known outcomes, execute the same task through the configured Main Model child route, preserving its contract. |

A scenario is **unsupported**, not passed, when the system cannot provide the capability. Do not simulate a missing feature by manually performing the operation outside the system and then crediting the system.

## Primary outcome metrics

Measure at the ParentRequest / accepted-parent-outcome level:

- Parent acceptance: accepted, partially accepted, failed, blocked.
- First-attempt acceptance and final acceptance.
- End-to-end wall-clock duration, measured from the same start/end boundaries.
- Total ACTUAL input/output/total tokens across parent and all child calls, including failed attempts; report unknown coverage.
- Tokens per accepted ParentRequest (only when all required usage data is complete).
- Number of parent and child model calls, delegation depth, and maximum simultaneous children.
- Number and reason of retries/fallbacks; attempted and selected route attribution.
- Provider rejections, timeouts, ambiguous outcomes, blocked tasks, and incomplete artifacts.
- Duplicate side effects, policy violations, unauthorized/reserved route use, and false success claims.
- Coordination overhead: planning/contract/aggregation calls and tokens.
- Human intervention required to finish the task.

Do not replace ACTUAL with estimates without labeling them. If any call's usage is UNKNOWN, total consumption is not complete; do not report a definitive total or tokens-per-accepted outcome for that run.

## Experimental controls

1. Use the same isolated snapshot and reset the workspace before each run.
2. Keep task wording, acceptance oracle, constraints, available providers, and provider limits equivalent.
3. Use fresh sessions with the intended configuration; record Hermes version and relevant plugin versions/modes.
4. Ensure Skill-only B has the exact intended route schema. Record route labels and their provider/model mapping outside model-visible secrets.
5. Randomize run order where practical to reduce provider time/load bias; repeat each scenario enough times to distinguish a stable trend from one lucky run.
6. Do not run the arms concurrently against shared quota pools or shared mutable workspaces unless the scenario specifically tests concurrency.
7. Record exact timestamps and provider state at each run. Do not infer upstream quota deduction from a local reservation.
8. No automatic LLM judge on the normal runtime path. Use the same objective acceptance oracle and human evaluation protocol across arms.
9. Do not spend protected capacity, create provider probes, or change production settings without explicit owner authorization.
10. Keep the existing Router branch and active mission untouched. The Skill baseline stays on its own experiment branch.

## Decision rule

Prefer the simplest system that meets the required accepted-outcome quality and safety level while producing better or equivalent end-to-end efficiency.

- Keep Router capabilities only where measured incremental value exists (e.g. controls or guarantees the Skill/native stack cannot provide).
- Simplify Router if only a small subset adds value.
- Prefer Skill-only if it matches Router's acceptance, speed, and resource use without material safety/control loss.
- Do not decide from test count, code volume, architecture elegance, or one anecdotal task.
- Report both benefits and regressions; no system wins automatically.

## Results record

For every run, capture: scenario, arm, start snapshot hash, session/config/plugin versions, route choices, task contracts, parent/child run identifiers, model/provider attribution, timestamps, acceptance evidence, tokens with evidence state, retries/fallbacks, side effects, human interventions, and limitations. Never include API keys, session cookies, or other secrets.

No benchmark result should change Router Scheduler policy, Model Scoring, or the provider registry automatically. This protocol is an evaluation artifact only.
