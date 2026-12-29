# Requested route review — 2026-12-29

## Authority, scope and policy

Owner explicitly requested live checks of Agnes, Qwen4 uncensored, GLM Uno, ORC, GPT-OSS and the named community Nemotron route, provider inspection, assessment updates, and Main-last recovery repair. These calls are separately authorized; the scoring contract itself does not authorize benchmarks. The authoritative file found is [Scoring Contract v1.0](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md), not a separate v0.1. Its methods remain unchanged. No protected OAuth, XAI, PiRouter or FreeAI routes were used. No installed profile configuration, credentials or operational registry was changed.

Revision baseline: `39132db2d2ceebcbc23abb3ca8c0de5e2d04c654`, branch `mission/router-operational-value-and-right-sizing`, with prior changes preserved. Historical `X:/P0-HOST-CORE-GATE/MISSION_STATE.md` is absent. Existing checkout-contained ledger had three CONSUMED reservations and no unresolved reservations; none was replayed.

## Reproducible evaluation scope

Seven serial client POSTs, one per named alias, to the existing authenticated local proxy `http://127.0.0.1:8317/v1/chat/completions`. No client retries or fallback. Proxy-internal upstream attempts remain UNKNOWN. At most 1,024 completion tokens, temperature 0, non-streaming, 75-second client timeout. This is a direct route diagnostic, NOT managed Scheduler admission, public Hermes CLI acceptance, Agentic qualification or deployment.

Profile: SPECIALIST / IMPLEMENTATION / LOW complexity / LOW risk / ONE_SHOT. One common independent scenario per route: emit JSON `source` implementing inclusive integer range 1..n and [] for n<=0. Four deterministic cases: -3, 0, 1 and 4. Candidate source is accepted only after the existing closed AST grammar validates it; arbitrary source is never executed. Four assertions within one task are not four independent scenarios.

Evidence: `data/verification/provider-review-1229/` contains pre-send checkpoint, immutable scenario, local and xKiro inventories, per-route before/after records, derived assessment and JUnit output. Those runtime artifacts are Git-ignored; this report and the adjacent assessment snapshot preserve reviewable findings. Credential values are absent.

## Observed route results

| Exact proxy alias | HTTP | Mandatory acceptance | Request seconds | Attribution / limitation |
|---|---:|---|---:|---|
| `agnes middle code` | 200 | FAIL | 1.578 | Reported `agnes-3.0-flash`; returned range starting at 0 for positive n. Transport worked; implementation was wrong. |
| `qwen/qwen4-35b-a3b-uncensored` | 200 | PASS, 4/4 cases | 3.471 | Reported same model string. |
| `glm uno` | 503 | E2E FAIL; content not evaluable | 21.348 | Provider interaction failed; no content score assigned. |
| `glm orc` | 200 | PASS, 4/4 cases | 10.078 | Reported `glm-5.3-flash`. |
| `auto deepsick orc` | 402 | E2E FAIL; content not evaluable | 0.360 | Payment/quota refusal; no paid escalation or retry. |
| `oss vaaya` | 200 | PASS, 4/4 cases | 6.363 | Reported `openai/gpt-oss-120b:free`. |
| `community/YoannDev90/vercel-nemotron-3.5-lightning:free` | 200 | E2E FAIL; no content | 24.951 | Reported `nvidia/nemotron-3.5-lightning-free`; 1,024 completion tokens, all reported as reasoning. This bounded task had no deliverable; not proof the route cannot work with a different budget. |

Totals: seven submitted/adjudicated route tasks, three accepted, four unsuccessful, zero uncertain sends. These totals are not pooled into a model-quality score. Five HTTP-200 responses do not equal five accepted results. The community alias is not present in the xKiro public catalogue, so its local-proxy success must not be attributed to xKiro.

## Contract-derived assessment

Per-route E2E point acceptance is 1/1 for Qwen, GLM ORC and GPT-OSS, 0/1 for the other four. Content acceptance excludes provider failures and no-content output: Qwen/GLM ORC/GPT-OSS 1/1, Agnes 0/1, others UNKNOWN. Historical observations remain separate; no earlier failure was overwritten.

Using contract §7.5 with unadjusted one-sided 90% bounds, 1/1 has lower bound 0.1 and upper bound 1; 0/1 has lower bound 0 and upper bound 0.9. These are separately directed bounds, NOT a joint 90% two-sided confidence interval or simultaneous coverage across seven routes. Each route has EXPLORATORY evidence maturity. None establishes the LOW-risk acceptance floor from one scenario. All complete suitability decisions remain INDETERMINATE.

Mandatory acceptance is not graded quality. The §6.2 dimensions (45/20/15/10/10) were not fully graded; therefore `Q=UNKNOWN`, not 100 for four passing cases, and no renormalization is applied. Reliability service floors, latency/resource anchors and quality equivalence are missing. Thus §7.17 operational score remains UNKNOWN and pairwise preference remains UNRESOLVED. Durations are actual client request measurements, not accepted-result latency through the full Hermes workflow. Token counts use provider-native accounting and are not automatically comparable compute units.

No route was automatically promoted, re-enabled or marked Agentic. One-shot success does not prove tools, observation interpretation, continuation, context capacity, >=5 effective RPM or workflow reliability. Session Main is unchanged.

## xKiro provider facts

`GET https://api.xkiro.com/v1/models` returned a public catalogue with **148 IDs**, **29 ending in `:free`**. GET `/v1` returning 404 says nothing about chat capability. Public catalogue access does not establish authenticated account eligibility or remaining quota. No direct xKiro inference or account/usage call was made.

Reviewed official sources:
- https://docs.xkiro.com/api/rate-limits/
- https://docs.xkiro.com/api/concurrency-limits/

Provider-documented: RPM is plan dependent; free daily tokens reset at 00:00 UTC; GLM and free-Qwen concurrency is per account/model group across all keys. Free/no-plan figures are GLM 1 and free-Qwen 2. Reseller accounts can have additional overall constraints. Other chat models lack this particular model-group concurrency limit, NOT all limits. Current account tier, entitlement, balances and local proxy-to-provider mapping remain UNKNOWN. Preserve `Retry-After`, quota error code and `X-Should-Retry`; a used-up daily allowance is not a seconds-long retry condition.

## Main-last defect and verification

Reproduced a real Worker bug: a dual-mode Main had independent AGENTIC and ONE_SHOT evidence in SQLite, but its grant allowed only the first evidence entry's mode/class. After a settled Specialist 503, Scheduler selected the correct Main for ONE_SHOT, but authorization refused it. Regression failed before repair.

`desktop_router/worker.py` now derives the grant's allowed mode and class sets from **all validated evidence for that exact route**. Dispatch still rechecks the exact capability/class/mode row, so this does not authorize unverified combinations. Main stays last, receives fresh admission/grant consumption, preserves the Task Contract and is not recursively retried. A second regression verifies Main alone when there is no Specialist. Existing protected/disabled/mode-mismatch/ambiguous-outcome tests remain intact.

This is controlled end-to-end Worker verification, not a new live Main-fallback run. Missing Main evidence/capacity or unknown previous outcome still blocks rather than silently using ordinary unrecorded Main inference.

Final candidate checks:
- `python3 -B -m pytest -q --ignore=data --tb=short --junitxml=data/verification/provider-review-1229/project.xml`: **904 passed, 3 additional subtests**, 254.64 seconds.
- Ruff on orchestrator/router/desktop_router, CLI/probe scripts and entrypoint/fixture: PASS.
- Mypy on orchestrator/router/entrypoint/fixture: **63 source files**, PASS under existing configuration; not strict checking of all untyped bodies.
- `git diff --check`: PASS (line-ending warnings only).

The first unrestricted pytest command stopped with 11 collection errors inside generated third-party plugins/skills under `data/runtime/hermes`; missing third-party dependencies were not installed to hide the boundary. The successful run explicitly excludes generated data and exercises the repository suite. Runtime installation remains untouched; no commit/push/deployment is claimed by this review.
