# Hermes — Initial Model Intelligence Assessment

**Assessment date:** 2026-12-27  
**Contract:** `Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md` (v1.0; architecture and methodology frozen)  
**Inventory:** `Provider-Model-Inventory-Snapshot-2026-12-27.md`  
**Output:** Static, evidence-bounded initial assessment  
**Overall disposition:** **INSUFFICIENT_EVIDENCE** — no active route is yet established as fully qualified; no route is declared technically failed merely because evidence is missing.

> This is an assessment of the supplied configuration and permitted existing evidence. It is not a live connectivity test, provider benchmark, credential check, quota test, or authorization to dispatch. No Provider calls were made for this assessment.

## Executive findings

| Finding | Result |
|---|---:|
| Provider configuration groups | 37 |
| Configured Model/Provider associations | 99 |
| `disabled: false` groups / associations | 20 / 48 |
| `disabled: true` groups / associations | 14 / 43 |
| `disabled: null` groups / associations | 3 / 8 |
| Groups with no configured model | 1 (`runcomputer`) |
| Distinct configured model-ID strings | 87 |
| Model-ID strings repeated across associations | 10 strings / 12 extra associations |
| Routes fully qualified by this assessment | 0 |
| Preference tiers assigned | 0 |

The 99 rows are Provider/Model associations, not 99 unique upstream models. The 87 count is only the number of distinct literal model-ID strings in the extract; aliases and serving variants may still resolve to the same or different upstream models.

**Decision:** the 48 associations under locally enabled Provider groups remain **INDETERMINATE**, not qualified. The 43 associations under locally disabled groups are outside the active candidate pool and remain **NOT_ASSESSED** (one disabled Koskon route retains limited historical observations, but still remains indeterminate). The 8 associations under unresolved enablement remain **NOT_ASSESSED** until their state is resolved. Therefore the correct portfolio result is `INSUFFICIENT_EVIDENCE`, not `NO_QUALIFIED_CANDIDATE`, `NOT_QUALIFIED`, or a fabricated ranking.

No numeric quality score or operational score is published. The source evidence does not contain a valid, attributable, independently adjudicated set of accepted and graded task outputs, comparable E2E outcomes, component reliability measurements, or comparable actual latency/resource data. Under Contract v1.0, those fields remain `UNKNOWN`; missing measures cannot be replaced with zero or omitted-and-renormalized weights.

## 1. Assessment rules applied

1. **Identity unit:** the assessment unit is the Provider/account + exact configured route/alias + model identifier + serving/adapter configuration. A configured base URL and model string alone do not prove the account, upstream mapping, protocol behavior, or a separate quota pool.
2. **Provenance:** local `disabled` state is `LOCALLY_CONFIGURED`; provider/model specifications are `PROVIDER_DOCUMENTED`; prior test reports are `OBSERVED` only to the extent explicitly recorded. Documentation about a model artifact does not verify the gateway route serving it.
3. **Qualification:** the Contract v1.0 hierarchy is preserved: profile → applicability → mandatory capability → evidence sufficiency → acceptance → graded quality → critical failure → reliability → role → mode → comparison. Missing gates produce `INDETERMINATE`, not `FAIL`.
4. **No universal ranking:** no score is inferred from model name, parameter count, context size, provider labels, or locally enabled state.
5. **No live tests:** initial assessment uses the supplied inventory, already existing project evidence, and public documentation. No provider request, benchmark, synthetic prompt, or quota-consuming experiment was initiated.
6. **Provisional numerics:** the contract's existing thresholds, rubric weights, equivalence margins, and operational weights remain explicitly provisional. Nothing here recalibrates or changes them.

### 1.1 Canonical Bible traceability

The project's canonical `advanced-router-bible.md` is now located and confirms exactly these 15 principles: **Quality First; Capability Independence; Execution Compatibility; Quota Is a Constraint; Quality Before Economy; Maximum Practical Performance; Reserved Capacity; Evidence-Based Routing; Contract-Preserving Fallback; No Unnecessary Calls; Honest Accounting; No Blind Retry; Controlled Evolution; Preserve Working State; Minimum Sufficient Evidence.** This resolves the source-identification dependency previously listed in Contract v1.0 §12.3 for this assessment record; the frozen contract itself is not edited.

## 2. Inventory census and route hygiene

### 2.1 Configuration state is not runtime eligibility

| Local configuration state | Provider groups | Model/Provider associations | Assessment treatment |
|---|---:|---:|---|
| `disabled: false` | 20 | 48 | Include as configured candidates; technical qualification stays INDETERMINATE until required evidence exists. |
| `disabled: true` | 14 | 43 | Do not treat as currently dispatch-eligible; preserve inventory and historical evidence; no technical failure inferred. |
| `disabled: null` | 3 | 8 | UNKNOWN enablement; do not count as enabled. |
| **Total** | **37** | **99** | One disabled group (`runcomputer`) has no configured model. |

The exact per-association status and reason codes are in `Provider-Model-Assessment-2026-12-27.csv`.

### 2.2 Duplicate identifiers and endpoint collisions

The raw extract contains 87 distinct model-ID strings across 99 associations. Ten strings recur, producing 12 additional associations. These are string-level duplicates only; they do not prove that providers serve identical weights, use the same revision, share credentials, share an account, or draw from one resource pool.

Important clusters:

- `agent router` (disabled) and `agent-router` (enablement unknown) share `https://agentrouter.org/v1` and both point to DeepSeek V4.1 Flash aliases. Resolve whether they are separate credentials/accounts or duplicate definitions before assigning capacity.
- `gpt xi` and `gemini` share `https://api.xingchiapi.com`; both include `gpt-6.3-astra`. Their account/auth relationship and independent capacity are unknown.
- `google/gemma-4-26b-a4b-it:free` appears under Vaaya (enabled locally) and AnyAPI (disabled locally).
- Nemotron 3 Ultra appears across multiple Provider groups. Same model family does not make the routes equivalent.
- Additional repeated literal IDs include `gpt-6-luna:free`, `glm-5.3-flash-free`, `meta/muse-ember-1.1:free`, and `stealth/glyph-cluster:free`.

**No shared-pool deduction is made from identical model IDs or base URLs.** Provider/account identity, credential scope, rate-limit scope, concurrency scope, and reset semantics remain explicit unknowns until a reliable non-invasive source establishes them.

## 3. Existing performance evidence

The following historical records were available from the project context. The original raw scenario ledger, task prompts, acceptance adjudication, model/route fingerprints, and measurement definitions were not attached to this assessment. They are therefore retained as descriptive observations, not converted into acceptance rates, confidence intervals, quality grades, or qualification.

| Route/model reference | Historical report | What it can support | What it cannot establish |
|---|---|---|---|
| `agnes-3.0-flash` / Agnes | 7/7 coding outcomes; 7.93 seconds reported; evidence described as incomplete. | A prior observed coding-oriented interaction record, with contextual applicability only until exact route fingerprint is confirmed. | Independent sample count, accepted-result definition, rubric quality, risk/complexity, mode, P50/P95, reliability, or current reachability. |
| `koskon-coder-flash` / Koskon Coder Flash | 7/7 coding, 2/2 debugging, 4/4 review; about 2.7 seconds reported; tool calling was reported. | Prior observed specialist-oriented signal, subject to exact route and scenario identity. | Formal acceptance/quality, sample independence, review subtype (Code vs Security), tool-schema reliability, latency statistic, or current availability. Current inventory marks Koskon disabled. |
| `sealion coding` | Preserved as the current Main Model assignment. | The operational assignment is known and must remain separate from Coordinator role qualification. | It does not, by itself, establish a scored Specialist or Coordinator profile. |

The counts above are reported run counts, not confirmed independent scenario counts. Do not assign the contract's evidence-maturity bands until independence, scenario uniqueness, and task adjudication are verified. For context only, Contract v1.0 notes that even 7/7 independent successes have a one-sided 95% Clopper–Pearson lower bound of about 65.2%; the prior reports do not currently justify that calculation because independence is not established.

## 4. Public model documentation findings

These sources document model identity/specifications or vendor-published service policy. They do **not** establish that a third-party Provider route serves the same model revision, uses the same quantization, honors the published context, exposes tools correctly, or meets a reliability/quality target.

| Evidence ID | Inventory association(s) | Officially documented fact | Assessment consequence |
|---|---|---|---|
| E01 | Sea-Lion `sealion coding` → `aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4` | AI Singapore model card: 262,144 context; text/image/video input; nine Southeast Asian languages; NVFP4 quantization details. | Exact model-artifact identity is documented. Effective API context, output limit, serving revision, tool calls, and route reliability remain UNKNOWN. Preserve Main assignment. |
| E02 | `gpt-6.3-astra`; `gpt-6.2-sol` where exact IDs occur | OpenAI's current model catalogue identifies GPT-6.3 Astra and GPT-6.2 Sol; lists 1.05M context and 128K output for flagship entries and supported tool families. | Exact model IDs are documented where they match. Third-party gateway mappings and tool availability remain unverified. |
| E03 | `gpt-6-luna:free`, `free/gpt-6-luna` | OpenAI documents model ID `gpt-6-luna`, 1.05M context and 128K max output. | Model family documented; `:free`/gateway wrapper is not the exact official ID. No inference about free entitlement or route limits. |
| E04 | `claude-haiku-5.5` under disabled FreeModel.in | Anthropic docs identify official ID `claude-haiku-5-5`, 1M context and 128K max output. | The configured `claude-haiku-5.5` spelling differs. Gateway mapping needs verification. Provider is disabled locally; no active-pool role. |
| E05 | Cohere `north-mini-code-1.0` | Cohere docs: exact model ID; 256K context, 64K output; documented reasoning, tool use, structured output, and agentic coding use cases. | Strong model-level documentation signal for coding/tool workflows. Still no route-level tool/schema/reliability proof or task acceptance sample. |
| E06 | OpenTyphoon `typhoon-v2.5-30b-a3b-instruct` | Official Typhoon docs: exact ID, 128K context, Thai/English use, agentic use cases, code understanding/generation; vendor page lists 5 req/s and 200 req/min. | Model and published service facts are documented. Actual account limits and route behavior remain unverified. |
| E07 | CheapLLM `qwen4-35b-a3b`; Inferway `qwen/qwen4-35b-a3b-uncensored` | Official Qwen card for `Qwen4-35B-A3B`: 1,048,576 context, multimodal input, official Qwen Cloud model name `qwen4-35b-a3b`. | CheapLLM ID matches the official model name; Inferway's `uncensored` suffix is a variant/alias and must not inherit the base model's claims automatically. Route capabilities remain unverified. |
| E08 | Nemotron 3 Ultra associations | NVIDIA model card: Nemotron 3 Ultra 550B total / 55B active, up to 1M context. | Model-family fact only. Exact quantization/build and provider-served revision are unknown. |
| E09 | Nemotron 3.5 Lightning associations | NVIDIA model card: 30B total / 3B active, up to 1M context, positioned for long-running autonomous-agent/sub-agent work. | Model-family fact only. It does not prove that the configured provider serves the same NVFP4 artifact or has reliable agentic tool execution. |
| E10 | MiMo v2.6 associations under Aether/AiHubMix | Xiaomi's official release notes identify MiMo-V2.6-Flash and MiMo-V2.6-Pro. | Aether's `mimo-2.6-flash` and AiHubMix's `xiaomi-mimo-v2.6-pro-free` are gateway-specific naming variants; identity translation and route specs remain unverified. |

### 4.1 Important provider-limit discrepancy: AIHubMix

The local inventory annotation says **5 RPM per model**, 100 RPD, and 1M tokens/day. AIHubMix's current public free-model page instead describes **10 RPM, 100 requests/day, and 1M tokens/day shared across the free catalogue after a top-up of at least $1**; before top-up it describes 10 trial calls shared across free models. The public page also says model request weights can count as multiple requests.

This is a material scope mismatch, not proof that the operator's account currently has those limits. Do not apply either figure as the user's actual allowance until the account tier, top-up state, request weighting, and reset behavior are established. For now the safe ledger entry is `QUOTA_SCOPE=UNKNOWN` with `EVIDENCE_CONFLICT` between the operator note and current public policy page.

## 5. Scoring result under Contract v1.0

### 5.1 Absolute qualification

| Candidate state | Absolute qualification | Reason |
|---|---|---|
| 48 associations under `disabled:false` Provider groups | `INDETERMINATE` | Configuration includes them, but mandatory route capabilities, comparable acceptance, graded quality, critical failures, reliability, and mode-specific workflow evidence are insufficient. |
| 43 associations under `disabled:true` groups | `NOT_ASSESSED` for the current active candidate cohort | Locally disabled. This is not a technical failure or unsupported-capability finding. Koskon Coder Flash has historical descriptive observations but remains indeterminate and locally disabled. |
| 8 associations under `disabled:null` groups | `NOT_ASSESSED` | Enablement is UNKNOWN; do not assume active or dispatchable. |

No candidate is declared `NOT_QUALIFIED` because the supplied evidence does not establish a mandatory technical failure. The correct overall portfolio result is `INSUFFICIENT_EVIDENCE`.

### 5.2 Numeric scoring

| Contract measure | Current result | Why |
|---|---|---|
| Content acceptance | UNKNOWN | No adjudicated per-scenario accepted/rejected numerator and denominator attached. |
| E2E acceptance | UNKNOWN | No complete comparable task-execution outcomes or unknown-outcome bounds. |
| Graded quality | UNKNOWN | No accepted, fully graded outputs under the task-specific frozen rubrics. |
| Critical failure incidence | UNKNOWN | No predefined, adjudicated critical-failure opportunity ledger. |
| Reliability by component/workflow | UNKNOWN | No attributable provider/route/adapter/tool/workflow counts with comparable denominators. |
| P50/P95 E2E latency | UNKNOWN | Historical point timings lack metric definition, acceptance boundary, workload cohort, and adequate samples. |
| Resource efficiency | UNKNOWN | No comparable actual resource units and failure/retry attribution. |
| Operational score `O` | UNKNOWN | Quality equivalence and reliability gates have not passed; latency/resource anchors and actual metrics are missing. |
| Preference tier | NONE_ASSIGNED | No route is fully qualified; no defensible pairwise comparison exists. |

### 5.3 Required reason codes

Primary codes across active candidates: `EVIDENCE_INSUFFICIENT`, `CAPABILITY_UNVERIFIED`, `ROLE_EVIDENCE_MISSING`, `MODE_EVIDENCE_MISSING`, and `OPERATIONAL_DATA_MISSING`. Additional candidate-specific codes are in the CSV. Do not interpret these reason codes as an instruction to call, retry, activate, disable, or route to any Provider.

## 6. Derived matrices A–D

The detailed 99-association register is `Provider-Model-Assessment-2026-12-27.csv`. This section gives the matrix-level disposition without implying that repeated `INDETERMINATE` cells are model failures.

### Matrix A — Model/Route Role & Execution Mode Suitability

| Scope | Coordinator One-shot | Coordinator Agentic | Coordinator Hybrid | Specialist One-shot | Specialist Agentic | Specialist Hybrid |
|---|---|---|---|---|---|---|
| Locally enabled routes | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE | INDETERMINATE |
| Locally disabled routes | NOT_ASSESSED for active pool | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED, except historical notes remain descriptive | NOT_ASSESSED | NOT_ASSESSED |
| Enablement unknown | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED | NOT_ASSESSED |

**Main assignment:** `sealion coding` remains the Main Model. Main assignment is a separate execution-state field, not a Coordinator score or role qualification. No change is proposed.

Coordinator requires direct evidence of task understanding, planning/decomposition, delegation reasoning, synthesis, and continuity under its own rubric. Specialist evidence is not inherited by Coordinator. Similarly, One-shot evidence does not qualify Agentic or Hybrid execution.

### Matrix B — Task-Specific Specialist Suitability

For the 48 locally enabled associations, all of the following remain `INDETERMINATE`: lightweight documentation, summaries, focused analysis, implementation, debugging, complex debugging, architecture design, repository analysis, Code Review, Security Review, and testing/verification. The Agnes/Koskon historical observations narrow only the existence of coding/debug/review-related observations; they do not qualify those cells.

For the 43 locally disabled associations, cells are `NOT_ASSESSED` in the active candidate cohort. For the 8 unresolved associations, cells are `NOT_ASSESSED` pending enablement resolution. The CSV supplies this at each route association. Risk and complexity are not inferred from provider name or model size; no LOW result is inherited to MEDIUM/HIGH/CRITICAL.

### Matrix C — Capabilities and Execution Limitations

The public model facts in §4 populate model-documentation fields only. For every route, the following are still route-level `UNKNOWN` unless the source explicitly documents otherwise: configured/verified context limit, output limit, structured output, tool protocol compatibility, streaming behavior, tool-result handling, adapter compatibility, effective context reasoning, provider quota, concurrency, credential/account scope, and route reliability. No documented model context is copied into a route's verified operational context field.

### Matrix D — Qualification, Complexity, Risk, and Conditions

For each enabled candidate, performance statistics and confidence intervals remain UNKNOWN; `qualification=INDETERMINATE`; `quality_relationship=UNRESOLVED`; `operational_relationship=INSUFFICIENT_EVIDENCE`; and `preference_tier` is unassigned. For disabled/unknown routes, the CSV retains their configuration state and NOT_ASSESSED status. No complexity/risk range, task-mode coverage, or route restriction is invented. The assessment metadata, inventory version, evidence sources and reason codes are carried in this package.

## 7. Priority corrections and factual gaps

| Priority | Issue | Current finding | Required evidence (non-invasive first) |
|---|---|---|---|
| P0 | AIHubMix quota scope | Operator label conflicts with current public quota page. | Confirm account tier/top-up state, shared pool, request weights, rolling/reset windows, and concurrency from dashboard/docs. No test call. |
| P0 | Shared endpoint identities | AgentRouter and Xingchi aliases may be duplicate definitions or separate accounts. | Configuration/credential metadata in a safe redacted view; provider account ownership and quota scope. Never print keys/secrets. |
| P0 | Main Model preservation | `sealion coding` is current Main assignment. | Keep unchanged; no role-score substitution. |
| P1 | Route model mapping | Several IDs are gateway aliases or spelling variants (MiMo, Claude Haiku, free suffixes, uncensored variants). | Official model catalogue + provider mapping docs for each alias. |
| P1 | Tool/Agentic compatibility | Model documentation is not proof of route tool behavior. | Existing adapter/protocol docs and already-recorded execution traces; no new provider probe in this initial assessment. |
| P1 | Existing performance sample records | Agnes/Koskon outcomes lack raw scenario metadata. | Recover existing local logs/reports if already retained; do not rerun tests merely to fill the gaps. |
| P2 | Provider quota and limits | Numerous provider labels embed RPM/TPD/context notes without provenance. | For each provider: documented limits vs account-level allocation vs observed limit; shared-pool scope; concurrency; reset policy; unknowns. |
| P2 | Context/output semantics | Vendor model context differs from configured and operational route context. | Document total context, configured route cap, output cap, reserved output, and usable task context separately. |

## 8. Next work package (bounded)

**Next: Static Provider/Route Fact Resolution + Existing-Evidence Recovery.** Keep the frozen scoring method unchanged.

1. Resolve provider documentation and exact account/quota-pool facts for the 20 locally enabled groups first; record disabled groups separately without activating them.
2. Verify alias-to-upstream mappings, serving revisions, adapter/protocol, official context/output restrictions, tool/structured-output compatibility documentation, and whether the same base URL represents one or multiple accounts.
3. Recover already-existing Agnes/Koskon/Sealion evidence with scenario IDs, Task Contract, rubric/adjudication, mode, complexity, risk, outcome, latency definition, and raw source. No rerun is implied.
4. Update the evidence register and derive Matrix C facts; then rerun the same frozen qualification gates to populate any newly supportable Matrix A/B/D cells.
5. Only after adequate existing evidence permits, calculate the contract's separate Content Acceptance, E2E Acceptance, Graded Quality, critical-failure, reliability, and operational comparisons. Do not add new numeric weights or a model leaderboard.

This next package is still static/non-invasive unless a separate explicit authorization changes the contract boundary. It does not change Router, Scheduler, Resource Coordination, Orchestrator, Main Model assignment, provider configuration, credentials, or protected capacity.

## 9. Public-source register

Accessed/checked for this assessment on 2026-12-27. Provider documentation establishes published model/service facts, not the user's actual entitlement or third-party route behavior.

1. AI Singapore, Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4 model card: https://huggingface.co/aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4
2. OpenAI API model catalogue (GPT-6.3 Astra / GPT-6.2 Sol): https://developers.openai.com/api/docs/models
3. OpenAI GPT-6 Luna model documentation: https://developers.openai.com/api/docs/models/gpt-6-luna
4. Anthropic Claude Haiku 5.5 model overview: https://platform.claude.com/docs/en/models/haiku-5-5/overview
5. Cohere North Mini Code documentation: https://docs.cohere.com/v1/docs/north-mini-code-1.0
6. OpenTyphoon model documentation: https://docs.opentyphoon.ai/en/models/
7. Qwen4-35B-A3B official model card: https://huggingface.co/Qwen/Qwen4-35B-A3B
8. NVIDIA Nemotron 3 Ultra model card: https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/modelcard
9. NVIDIA Nemotron 3.5 Lightning model card: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
10. Xiaomi MiMo V2.6 official release notes: https://mimo.mi.com/docs/en-US/updates/model
11. AIHubMix current free-model policy page: https://aihubmix.com/models/free

