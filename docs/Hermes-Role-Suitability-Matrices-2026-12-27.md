# Hermes — Initial Role & Suitability Matrices A–D

**Assessment date:** 2026-12-27  
**Contract:** `Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0` (architecture and methods frozen; numeric calibration provisional)  
**Inventory:** `Provider-Model-Inventory-Snapshot-2026-12-27`  
**Fact register:** `Hermes-Provider-Route-Fact-Resolution-2026-12-27`  
**Evidence boundary:** supplied local configuration + official public documentation + previously recorded execution evidence only. No new Provider calls or quota-consuming tests.

## 1. Executive disposition

**Portfolio result: `INSUFFICIENT_EVIDENCE`.** The four matrices are now populated as derived views for all 99 Provider/Model associations. This is not a model leaderboard and does not change Scheduler authority.

| Measure | Result |
|---|---:|
| Provider groups in source inventory (including the empty `runcomputer` group) | 37 |
| Provider groups with one or more configured model associations | 36 |
| Provider/Model associations | 99 |
| Locally enabled associations | 48 |
| Locally disabled associations | 43 |
| Associations with unresolved enablement | 8 |
| Active Provider groups with useful public official documentation | 19 / 20 |
| Active associations with provider documentation recorded | 47 / 48 |
| Fully qualified Routes | 0 |
| Numeric quality / operational scores assigned | 0 |
| Preference tiers assigned | 0 |
| Narrow task/mode `CANDIDATE` cells | 2 |

The two `CANDIDATE` cells are limited to one historical Sea-Lion delegated coding/debugging child in the AGENTIC Specialist view (T1 Implementation and T2 Debugging). They are not qualifications. The portfolio qualification remains 48 `INDETERMINATE` and 51 `NOT_ASSESSED`.

## 2. Scope, identity and assessment rules

- Assessment unit is one configured Provider + Route/alias + configured model ID association (`R001`–`R099`), not a globally unique model.
- The source contains 87 distinct configured model-ID strings across 99 associations. Repeated strings do not prove identical model weights, serving revision, credentials, account, quota or route behavior.
- `ENABLED_LOCAL_ONLY` means `disabled:false` in the supplied local configuration. It is not proof of current dispatch eligibility, valid credentials, available quota or route reachability.
- `DISABLED_LOCAL_ONLY` and `UNKNOWN_LOCAL_STATE` stay outside the active candidate cohort and are `NOT_ASSESSED`, not technical failures.
- Provider and model documentation populate published-fact fields only. They are not promoted to route-verified context, output, tool, streaming, adapter or reliability facts.
- Missing evidence remains `UNKNOWN` / `INDETERMINATE`; no missing data is replaced with zero, success, failure, unlimited capacity or permission.
- `sealion coding` remains the current Main Model assignment. Main assignment is independent of Coordinator qualification.

## 3. Matrix A — Role & Execution-Mode Suitability

Matrix A provides six broad role/mode views per route. It deliberately does not inherit the narrow Sea-Lion task candidate into a broad Specialist or Coordinator qualification.

| Configuration cohort | Route count | Coordinator ONE_SHOT | Coordinator AGENTIC | Coordinator HYBRID | Specialist ONE_SHOT | Specialist AGENTIC | Specialist HYBRID |
|---|---:|---|---|---|---|---|---|
| Locally enabled | 48 | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE |
| Locally disabled | 43 | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED |
| Enablement unresolved | 8 | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED |

No route has direct, adequate Coordinator evidence for task understanding, task-contract preservation, decomposition, delegation reasoning, synthesis and continuity. Specialist evidence is not transferred to Coordinator. A ONE_SHOT observation does not qualify AGENTIC or HYBRID.

## 4. Matrix B — Task-Specific Specialist Suitability

Matrix B is divided into three workbook views so execution mode remains an explicit dimension. Each view has the 11 workloads required by the contract. For each task cell, risk (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`) and complexity (`LOW`/`MEDIUM`/`HIGH`) have not been independently established; the matrix does not generalize one risk/complexity level into another.

| Mode view | Active task cells | INDETERMINATE | CANDIDATE | Disabled/unresolved task cells | NOT_ASSESSED |
|---|---:|---:|---:|---:|---:|
| ONE_SHOT | 528 | 528 | 0 | 561 | 561 |
| AGENTIC | 528 | 526 | 2 | 561 | 561 |
| HYBRID | 528 | 528 | 0 | 561 | 561 |

### Narrow task candidate signal

`R009 — sealion coding` receives `CANDIDATE` only for:

- `T1 IMPLEMENTATION`, `AGENTIC`, Specialist — one delegated native coding child; three model calls; observed `read_file` + `patch`; reported objective cases `-2`, `0`, `7` passed.
- `T2 DEBUGGING` (resolution), `AGENTIC`, Specialist — same single correction workflow.

This is one bounded execution, not a statistically qualified sample. Risk and complexity are unclassified; task-grade rubric, independent repetition, critical-failure opportunity, component reliability, and cross-route paired comparison are absent. Therefore both cells are `CANDIDATE`, not `QUALIFIED`.

### Historical signals not assigned to a mode-specific cell

- `R011 — Agnes 3.0 Flash`: previously reported 7/7 Coding outcomes and 7.93 seconds. Scenario IDs, independence, acceptance rubric, risk/complexity, latency boundary and raw records are unavailable. Execution mode is UNKNOWN; no ONE_SHOT/AGENTIC/HYBRID cell is promoted.
- `R067 — Koskon Coder Flash`: previous report of 7/7 Coding, 2/2 Debugging and 4/4 Review at about 2.7 seconds, with tool calling reported. Mode, sample independence, grading, review subtype and route fingerprint are unknown. Koskon is disabled in this snapshot; it remains a historical signal outside the active cohort.

No other enabled route has sufficient existing task-specific performance evidence to justify even a narrow candidate designation in this assessment.

## 5. Matrix C — Capabilities & Execution Limitations

Matrix C stores published model and provider facts alongside separate route-level fields. The following distinctions are mandatory:

| Dimension | Present assessment |
|---|---|
| Model identity | `EXACT_MODEL_ID`, family match, gateway-suffix match or unresolved, as recorded per association |
| Published model context/output | Retained only as documented facts; not copied into effective Route limits |
| Provider API protocol / advertised tools / streaming | Provider-published claims only |
| Provider RPM/RPD/TPD/quota and pool scope | Published service facts recorded; account tier and remaining entitlement UNKNOWN |
| Explicit configured Route context cap | UNKNOWN (the operator label is retained separately and is not treated as a verified cap) |
| Verified operational context and task-usable context | UNKNOWN |
| Verified output limit | UNKNOWN |
| Tool-call / structured-output / streaming compatibility on this exact Route | UNKNOWN / unverified |
| Tool-result handling / adapter compatibility | UNKNOWN / unverified |
| Agentic workflow and observed Route reliability | UNKNOWN except narrow descriptive historical executions; no denominator sufficient for qualification |

### Active Provider documentation coverage and published limits

| Provider group | Route associations | Provider-published limit / pool notes (not user-account verified) |
|---|---:|---|
| `oxygen` | 1 | No reliable public official documentation located; identity, quota, pool and protocol remain UNKNOWN. |
| `aether` | 1 | Free tier: published 5 RPM / 5 concurrent; plan limits and token pools vary by tier. User tier and balance UNKNOWN. |
| `uno` | 6 | Free routes generally 1 RPM per user/model; selected routes 5 RPM. Not one shared pool across all six routes. |
| `see lion ✅ 10rpm` | 2 | 10 RPM per user documented; account-level reset and actual key entitlement UNKNOWN. |
| `agens ✅ c-512K` | 1 | No universal RPM; rate/availability are account-key dependent. Exact model ID; 512K context and 65,536 output are published. |
| `vaaya ✅ 200,000tpd deepsick-1m gpt-oss-128k 30rpm` | 6 | 200K tokens/day + 30 RPM on free-key documentation; model context differs by model. Account key entitlement UNKNOWN. |
| `orc ✅ 50 rpm 1m-context` | 2 | Workspace-shared limits; 50 RPM unverified. `orcarouter/free` is dynamic; do not apply one context size to it. |
| `merkium ✅ 30rpm 1m contex` | 2 | 30 RPM per API key + 2-second spacing. Charon 1.2 has 1M context; Neptune context not established. |
| `cohere ✅ 256-c 1000-monthly 20-rpm-per-model` | 1 | Trial key: 20 RPM for North Mini Code; 1,000 monthly API-call allowance. User key tier UNKNOWN. |
| `negaia ✅ 10-rpm 100-rpd` | 4 | 10 RPM / 100 RPD shared across all free models and API keys for the same account; user account entitlement UNKNOWN. |
| `aihubmix ✅ per model 5 rpm, 100 rpd, 1M tokens/day. 1m-contex` | 4 | After ≥$1 top-up: 10 RPM, 100 RPD and 1M tokens/day shared account pool; before top-up: 10 shared trial calls. User top-up state UNKNOWN. |
| `requesty ✅ 20 rpm, 200 rpd across all free models` | 3 | 200 RPD shared across free models published; fixed 20 RPM not verified. |
| `inferway` | 1 | Provider docs and Qwen4 model card found; exact route serving/plan and user entitlement UNKNOWN. |
| `nararouter 30rpm 3mpd` | 2 | Tier 0 docs include 30 RPM and 2 concurrent; token buckets vary by model class. User tier UNKNOWN. |
| `opentyphoon` | 1 | Official Typhoon v2.5 docs; 128K context and published service rates. Actual account limits and route behavior UNKNOWN. |
| `malibu` | 1 | Eligible accounts may receive 1M free tokens/day on standard-pool models; RPM and eligibility UNKNOWN. |
| `beatapi 1rpm` | 2 | Pre-top-up: one successful request/minute; higher tier after top-up. Local `hy4-flash-free` vs public `hy4.1-flash-free` mismatch. |
| `xkiro 1m-daily` | 6 | No universal 1M/day entitlement verified; limits depend on plan/model group; free reset noted at 00:00 UTC. |
| `cheapllm` | 1 | Qwen4 35B-A3B listing is paid and requires prepaid credit; user account balance UNKNOWN. |
| `pollinations` | 1 | Zero-price models: 20 RPM and 2,000 requests/rolling 24h shared across account keys; positive Quest/paid balance prerequisite. |

Important discrepancies carried forward from Fact Resolution:

- **AIHubMix:** local `5 RPM per model` is not a safe blanket assumption. Public docs describe shared free-catalog pools, with 10 RPM / 100 RPD / 1M tokens/day after at least a $1 top-up, and 10 shared trial calls before top-up. The user's top-up/tier remains UNKNOWN.
- **NagaAI/Negaia:** 10 RPM / 100 RPD is documented as shared across free models and API keys for the same account; it is not a separate pool for each model.
- **OrcaRouter:** request limits are workspace-scoped; the local 50 RPM note is not verified for this user. `orcarouter/free` is dynamic and should not inherit static context claims.
- **BeatAPI:** 1 successful request/minute is a pre-top-up tier; local `hy4-flash-free` does not match the currently documented `hy4.1-flash-free` model slug.
- **Requesty:** 200 requests/day shared among free models is documented; a fixed 20 RPM was not confirmed in this pass.
- **Vaaya, Cohere, NaraRouter, Pollinations, Malibu, CheapLLM and Xkiro:** published limits are tier-/eligibility-/model-group-dependent; actual account state was not accessed.
- **Oxygen:** no reliable public official documentation matching the configured endpoint and model ID was found. This is not evidence that the endpoint does not exist.

## 6. Matrix D — Qualification, Risk, Complexity & Conditions

| Dimension | Locally enabled (48) | Disabled / unresolved (51) |
|---|---|---|
| Absolute qualification | INDETERMINATE | NOT_ASSESSED |
| Assessed complexity / qualified complexity | NOT_ESTABLISHED / NONE_ESTABLISHED | NOT_ASSESSED |
| Assessed risk / qualified risk | NOT_ESTABLISHED / NONE_ESTABLISHED | NOT_ASSESSED |
| Content acceptance | UNKNOWN | NOT_ASSESSED |
| E2E acceptance | UNKNOWN | NOT_ASSESSED |
| Graded quality | UNKNOWN | NOT_ASSESSED |
| Critical failure incidence | UNKNOWN | NOT_ASSESSED |
| Mandatory component / workflow reliability | UNKNOWN | NOT_ASSESSED |
| P50 / P95 end-to-end latency | UNKNOWN | NOT_ASSESSED |
| Resource efficiency | UNKNOWN | NOT_ASSESSED |
| Quality relationship | UNRESOLVED | NOT_ASSESSED |
| Operational relationship | INSUFFICIENT_EVIDENCE | NOT_ASSESSED |
| Preference tier | NONE_ASSIGNED | NONE_ASSIGNED |

No task-specific quality means, confidence bounds, critical-failure rates, reliability floors, operational scores, pairwise superiority/equivalence or preference tiers can be computed from the current evidence snapshot. Provisional rubric weights and thresholds remain unchanged.

## 7. Main assignment and execution evidence

`R009 — sealion coding` remains `MAIN_ASSIGNED`. The recorded two-arm comparison was a Normal Hermes vs Skill-only orchestration comparison on the same configured Sea-Lion route; it is not a model-vs-model comparison. Two paired parent scenarios per arm were accepted. The separate coding child recorded 3 calls over 63.294 seconds and passed three reported objective cases after a read/patch flow. The records are useful route/workflow observations but cannot establish Coordinator suitability, independent task acceptance statistics, graded output quality or reliability.

The recovered experiment artifacts are located at the published GitHub commit:

`cec881bccc1d15c8d87637bad5e0b93395d7936c` — `experiments/skill-only-vs-router/measurement-data/`.

## 8. Required outputs and workbook layout

The workbook contains:

1. `00_Summary` — inventory census, qualification disposition and interpretation guardrails.
2. `A_Role_Mode` — 99 routes × six Role/Mode cells.
3. `B_OneShot`, `B_Agentic`, `B_Hybrid` — three separate 99-route × 11-task views.
4. `C_Capabilities` — 99 route associations with published facts separated from route-verified values.
5. `D_Qualification` — 99 qualification/risk/complexity records.
6. `Historical_Signals` — preserved Sea-Lion, Agnes and Koskon evidence, provenance, scope and limitations.
7. `Route_Inventory` — exact 99-row source register retained for traceability.

The same matrix views are also supplied as separate CSV exports.

## 9. Sources and reproducibility

- `Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md` — frozen v1.0 policy and matrix schema.
- `Provider-Model-Inventory-Snapshot-2026-12-27.md` — original 37-group / 99-association inventory.
- `Hermes-Provider-Route-Fact-Resolution-2026-12-27.md` — public official provider/model fact register.
- `Hermes-Initial-Model-Intelligence-Assessment-2026-12-27.md` — initial classification and statistical limitations.
- `advanced-router-bible.md` — canonical fifteen project principles.
- Existing execution evidence: GitHub commit `cec881bccc1d15c8d87637bad5e0b93395d7936c`, with exact JSON/CSV artifact references stored in the Historical Signals sheet.

## 10. Scope and change-control statement

This is a static, derived assessment. No live Provider endpoint, model list, dashboard, usage or credential endpoint was called. No quota was consumed. No provider was enabled/disabled. No Hermes or CLIProxyAPI configuration was changed. No Scheduler, Router, Resource Coordination or Orchestrator policy was changed. No Main Model assignment was changed. No Git commit or push was performed.

**Final result:** matrices A–D populated; empirical qualification remains `INSUFFICIENT_EVIDENCE`; architecture and scoring methodology unchanged.
