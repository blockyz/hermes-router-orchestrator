# Hermes — Provider / Route Fact Resolution Register

**Assessment date:** 2026-12-27  
**Mission:** Static Provider/Route fact resolution + recovery of existing evidence  
**Contract:** Initial Model Intelligence & Scoring Contract v1.0 (frozen methods; provisional numerical parameters)  
**Inventory:** Provider/Model Inventory Snapshot 2026-12-27  
**Evidence method:** Public official documentation + supplied configuration + previously recorded evidence only  
**Live Provider calls:** None  

> This register describes published service/model facts. It does not verify credentials, quota remaining, account tier, live reachability, actual served model revision, effective context, output limits, tool behavior, or route reliability. No API endpoints, model-list endpoints, dashboards, or usage endpoints were called.

## 1. Executive disposition

Public official provider documentation was located for **19 of the 20 locally enabled Provider groups**. `oxygen` is the only group for which this pass did not locate reliable public official documentation matching its configured endpoint and model ID. “Documentation found” does not mean the configured user account or route is verified.

| Metric | Result |
|---|---:|
| Active-in-local-config Provider groups assessed | 20 |
| Provider groups with useful public official docs | 19 |
| Provider groups with no reliable public docs found | 1 (`oxygen`) |
| Active Provider/Model associations fact-resolved | 48 |
| Provider/Model associations with numeric quality scores | 0 |
| Routes newly qualified | 0 |
| Provider calls / quota consumed | 0 |

**Portfolio status remains `INSUFFICIENT_EVIDENCE`.** This mission resolves published service facts and quota-pool semantics; it does not supply the missing independently adjudicated task outcomes, quality grades, critical-failure evidence, mandatory component reliability, or comparable actual latency/resource observations required by v1.0. The original qualification statuses and all score fields are preserved unchanged in the enriched CSV.

## 2. Material corrections to local operator notes

| Provider group | Local note | Provider documentation found | Operational correction / unresolved condition |
|---|---|---|---|
| `aihubmix` | Per-model 5 RPM, 100 RPD, 1M tokens/day | Before first top-up: 10 total trial calls; after $1+ top-up: 100 requests/day, 10 RPM and 1M tokens/day in a shared account pool. Weighted models can consume more request units. | Not per-model as a blanket rule. User top-up state remains UNKNOWN. |
| `negaia` / NagaAI | 10 RPM, 100 RPD | Free-model quota is shared across all free models and all API keys for the same account. | Confirmed provider-published values; shared account pool, not an independent pool per route. Account remains unverified. |
| `orc` / OrcaRouter | 50 RPM, 1M context | API limits are workspace-scoped and all keys share the workspace bucket; no fixed public 50 RPM for this user. `orcarouter/free` is a documented dynamic free-tier router; underlying free models rotate. | Retain 50 RPM/1M as operator notes only; do not apply 1M context to dynamic router. |
| `beatapi` | 1 RPM | One successful request/minute is the pre-top-up tier; after top-up, documented cap can rise to 10 RPM. | Conditional on account top-up state; local value is not universal. |
| `beatapi` model alias | `hy4-flash-free` | Current public model list shows `hy4.1-flash-free`. | Local identifier mismatch; alias mapping unresolved. No config edit was made. |
| `requesty` | 20 RPM, 200 RPD shared free models | Official public free page supports 200 requests/day shared across all free models. This pass did not confirm a fixed public 20 RPM. | 200 RPD supported; 20 RPM remains UNKNOWN, not unlimited. |
| `vaaya` | 200,000 TPD, 1M context / 128K OSS, 30 RPM | Free API advertises 200K tokens/day and 30 RPM; model page gives different individual model context values (DeepSeek 1M, GPT-OSS 131K, Gemma 4 262K). | Context is model-specific. Account key and available capacity unknown. |
| `xkiro` | 1M daily | RPM/token quotas and concurrency are plan/model-group dependent; free token reset at 00:00 UTC. No universal 1M/day entitlement was verified. | 1M daily stays unverified user/operator note. |
| `cohere` | 1,000 monthly; 20 RPM per model | Trial key docs: 20 RPM for North Mini Code; 1,000 monthly API-call allowance applies to trial key usage. Production/evaluation keys have different caps. | Split monthly key allowance from per-model RPM; user key tier unknown. |
| `malibu` | No quota note | Eligible accounts receive 1M free tokens/day on available standard pool models; RPM not published in retrieved docs. | Eligibility and available model pool must be established first. |
| `cheapllm` | No free/paid distinction in label | Current Qwen4 35B-A3B listing is paid and requires prepaid credit. | Do not assume the locally enabled route is free. Account credit unknown. |
| `pollinations` | No quota note | Zero-price models share 20 RPM and 2,000 requests per rolling 24h across account keys; 20-start burst refills one slot every 3 seconds. Eligible positive Quest/paid balance required. | Do not interpret the burst rule as a 20-agent concurrency guarantee. |
| `nara` | 30 RPM, 3M/day | Tier 0 public values also include 2 concurrent requests; daily token buckets differ by model class; lifetime top-ups change tier. | Tier0 resemblance only; current user tier unknown. |
| `uno` | No explicit note | Free route rates are generally 1 RPM per model/user, some 5 RPM; provider/upstream token limits can also apply. | Do not treat all six configured model associations as one free pool. |
| `merkium` | 30 RPM, 1M context | 30 RPM/key and 2-second request spacing; Charon 1.2 has 1M context, Neptune 1.1 context not stated in retrieved table. | 1M context applies to Charon only. |
| `agnes` | 512K context | Exact model ID, 512K context and 65,536 output documented; rate limit/availability depend on account/API key. | Model spec corroborated; actual quota and route execution unknown. |

## 3. Provider-by-provider fact register

Values below are provider-published unless explicitly labelled local or unknown. None are account-observed.

### 1. `oxygen` — NO_PUBLIC_DOC_LOCATED; IDENTITY_UNRESOLVED; LIMITS_UNKNOWN

- **Documentation status:** NO_PUBLIC_OFFICIAL_DOCUMENTATION_LOCATED.
- **Service / identity:** No reliable public official documentation located for oxy-gen.ir or configured model ID `oxy/coder-parsa-free` in this pass.
- **Published limits:** UNKNOWN. No authoritative public RPM/RPD/TPM/concurrency/reset facts located.
- **Pool scope:** UNKNOWN. No documented shared-pool semantics located.
- **Protocol / capabilities:** UNKNOWN. OpenAI-compatible behavior, tool calling, streaming, and structured output are not established from a reliable official source.
- **Model specifications:** Exact model identity, origin, context/output limits, and serving configuration remain unresolved.
- **Route mapping:** Provider and route identity are not resolved. Local base URL/model ID are LOCALLY_CONFIGURED facts only.
- **Account-specific unknowns:** Credentials, service account, tier, availability, quota, and upstream identity all UNKNOWN.
- **Sources:** No reliable official public source located in this pass.
- **Assessment note:** Do not interpret inability to locate indexed docs as proof the endpoint/model does not exist.

### 2. `aether` — EXACT_PROVIDER_CATALOG_ID_MATCH; FREE_TIER_5_RPM; ACCOUNT_TIER_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** AetherComputee publishes the exact configured `mimo-2.6-flash` identifier in its own model catalog and documents the configured API base URL as its OpenAI-compatible gateway. This is a provider-catalog match, not independent upstream identity verification.
- **Published limits:** Aether docs list Free Tier 5 RPM / 5 concurrent; Builder 20/20; Pro 40/40; Power 60/60. Free tier is listed with a 50M monthly cap and a 5M daily allowance claimed in the console. These are published plan claims; the user tier and live balance are unknown.
- **Pool scope:** Plan/account allowance. The provider describes daily and monthly token pools; exact token reset and sub-pool accounting should be read from account state, which was not accessed.
- **Protocol / capabilities:** Provider docs list Chat Completions, function calling, SSE streaming, tool calling and vision for the configured MiMo route.
- **Model specifications:** Provider catalog lists `mimo-2.6-flash` with 200,000 input context and 128,000 max output, tool calling and vision. Provider-published limits do not prove effective serving capacity.
- **Route mapping:** Exact local model ID and base URL match AetherComputee own catalog/docs. Upstream weights/revision/quantization and backend are not independently verified.
- **Account-specific unknowns:** User plan, account limits, credential state and actual serving backend UNKNOWN.
- **Sources:** [https://aethercomputee.com/docs](https://aethercomputee.com/docs)
- **Assessment note:** Treat model catalogue and plan limits as provider-published statements, not evidence of actual upstream brand/model ownership.

### 3. `uno` — DOCS_FOUND; FREE_LIMITS_PER_MODEL; ACCOUNT_ENTITLEMENT_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** UnoRouter documents an OpenAI-compatible model-routing service and the configured API host.
- **Published limits:** Free routes are generally limited to 1 RPM per user per model; some named free routes can have 5 RPM. Additional upstream/provider and daily-token limits may apply. Paid models have no UnoRouter-imposed cap but remain subject to upstream limits.
- **Pool scope:** Per-user per-free-model for the stated free RPM policy; some upstream daily token pools may have different scopes. Do not assume the six configured free model routes share one common RPM bucket.
- **Protocol / capabilities:** OpenAI-compatible API. Model catalog advertises tools/parallel tools/vision/video or JSON features selectively per model; these capabilities are not universal across the configured six.
- **Model specifications:** Exact model pages exist for Kimi K3.1 Pro Free, GPT-6 Luna Free, GLM-5.3 Flash Free, Gemini 3 Flash Free and Gemini 3.6 Flash Free. Published context limits are model-specific and may be routed variants.
- **Route mapping:** Configured IDs with `:free` suffix are Uno gateway identifiers, not proof of exact upstream vendor model identity. `gpt-6:free` needs a direct model-page confirmation in this pass.
- **Account-specific unknowns:** Current account plan, per-model allowance, upstream constraints, and actual model eligibility UNKNOWN.
- **Sources:** [https://unorouter.com/en/docs/platform/errors-and-rate-limits](https://unorouter.com/en/docs/platform/errors-and-rate-limits), [https://unorouter.com/](https://unorouter.com/)
- **Assessment note:** Do not copy one model context value across all six routes; preserve model-specific facts.

### 4. `see lion ✅ 10rpm` — DOCS_FOUND; 10_RPM_PROVIDER_DOCUMENTED; SERVED_REVISION_UNVERIFIED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** SEA-LION API docs describe the API host and user-level request frequency limits. The configured first model card is independently findable on Hugging Face.
- **Published limits:** 10 RPM per user in SEA-LION API documentation (page dated 2025-03-18); current account-level reset/other daily quota not established.
- **Pool scope:** Per user, as stated by API docs. Whether several API keys are combined at account level is not established.
- **Protocol / capabilities:** Chat Completions API documented. Additional tool/structured-output/streaming guarantees were not established for the configured route in this pass.
- **Model specifications:** Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4 model card states 262,144 context and NVFP4 format. Model artifact facts do not prove API-served revision, operational context, or output budget. Second configured Qwen-SEA-LION-v5-27B model was not separately resolved here.
- **Route mapping:** Provider host matches local base URL. Exact serving revision, adapter route and second model capability profile remain UNKNOWN.
- **Account-specific unknowns:** User API key/account tier, active rate-limit policy, output cap and exact deployed versions UNKNOWN.
- **Sources:** [https://docs.sea-lion.ai/guides/inferencing/api](https://docs.sea-lion.ai/guides/inferencing/api), [https://huggingface.co/aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4](https://huggingface.co/aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4)
- **Assessment note:** The locally written 10rpm annotation is consistent with the published API limit, but still does not prove current key entitlement.

### 5. `agens ✅ c-512K` — EXACT_MODEL_ID_MATCH; PROVIDER_LIMITS_ACCOUNT_SPECIFIC

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Agnes 3.0 Flash official docs identify `agnes-3.0-flash`; the configured model ID matches exactly.
- **Published limits:** Model docs list 512K context and 65,536 max output. Rate limits and availability depend on Agnes account/API key; no universal static RPM figure was found.
- **Pool scope:** Per account/API key eligibility; exact quota aggregation and reset semantics are not stated in retrieved docs.
- **Protocol / capabilities:** Docs state Chat Completions and Responses/Messages interfaces, tools/tool_choice, streaming, and text/image URL/video-frame inputs.
- **Model specifications:** 512K advertised context; 65,536 max output. These are provider documentation values and do not establish effective context/reasoning or the actual route limits.
- **Route mapping:** Exact configured model ID matches official model identifier; local endpoint uses Agnes API hub, not proof of serving correctness.
- **Account-specific unknowns:** Current user key tier, RPM/daily cap, quota remaining and availability UNKNOWN.
- **Sources:** [https://www.agnes-ai.com/en/docs/agnes-30-flash](https://www.agnes-ai.com/en/docs/agnes-30-flash)
- **Assessment note:** Historical observation 7/7 coding and 7.93s remains descriptive only; does not qualify this Route.

### 6. `vaaya ✅ 200,000tpd deepsick-1m gpt-oss-128k 30rpm` — DOCS_FOUND; 200K_TPD_AND_30_RPM_PUBLISHED; ACCOUNT_KEY_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Vaaya publishes one OpenAI-compatible API key for GPT-OSS, DeepSeek, Gemma and related free services; configured host and several model IDs match listed catalog entries.
- **Published limits:** The free API page advertises 200,000 tokens/day and 30 RPM, with daily reset at midnight IST. Model catalogue lists DeepSeek V4.1 Flash at 1M context, GPT-OSS 120B at 131K, and Gemma 4 26B at 262K (provider-listed values).
- **Pool scope:** One free key is described for multiple models; 200K/day and 30 RPM appear as free-key service limits. Exact model-specific token weighting and concurrency not fully specified.
- **Protocol / capabilities:** OpenAI-compatible endpoint. Some services on the key include embeddings/speech/transcription; do not generalize their availability/limits to chat model routes.
- **Model specifications:** DeepSeek V4.1 Flash, GPT-OSS 120B, Gemma 4 26B, Whisper and Qwen embeddings have published listings. Local `gpt-oss-128k` alias text does not exactly match published 131K; effective route context unknown.
- **Route mapping:** `vaaya/free` is a provider-specific alias. Other configured IDs are close to catalog IDs but serving revisions/context are provider claims, not independently verified.
- **Account-specific unknowns:** Current user API-key eligibility, remaining daily balance, account age/payment gate, and route-specific capability UNKNOWN.
- **Sources:** [https://vaaya.ai/free-llm-api](https://vaaya.ai/free-llm-api), [https://vaaya.ai/](https://vaaya.ai/)
- **Assessment note:** Do not treat `200,000tpd` or `30rpm` local note as actual remaining capacity; preserve as PROVIDER_DOCUMENTED plus account UNKNOWN.

### 7. `orc ✅ 50 rpm 1m-context` — DOCS_FOUND; WORKSPACE_SHARED_POOL; 50_RPM_UNVERIFIED; DYNAMIC_MODEL_ALIAS

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** OrcaRouter documents `https://api.orcarouter.ai/v1`, OpenAI-compatible routing and `orcarouter/free` as a built-in router for the free tier.
- **Published limits:** Request rate limits are controlled at Workspace level; all keys in a workspace share a bucket. More restrictive key-level caps may apply. Public docs do not establish a fixed 50 RPM for this user.
- **Pool scope:** Workspace-shared bucket across API keys. Free-route entitlement depends on account tier and may have changing RPM/RPD and request-size caps.
- **Protocol / capabilities:** Provider documents tools, vision, reasoning and streaming for supported routes; not a universal guarantee for all dynamic free candidates.
- **Model specifications:** `orcarouter/free` dynamically selects among free-tier models based on prompt difficulty; model IDs in the free catalog rotate. It does not fall back to paid models. A static `z-ai/glm-5.3-flash-free` mapping is not guaranteed to remain on the current free list.
- **Route mapping:** Local `orcarouter/free` alias is officially documented. Local 50 RPM and 1M context must not be applied to all dynamic selected models; exact current dynamic candidate and limits unknown.
- **Account-specific unknowns:** Workspace plan, tier, current bucket size, free access qualification and current model allowlist UNKNOWN.
- **Sources:** [https://docs.orcarouter.ai/operations/rate-limits](https://docs.orcarouter.ai/operations/rate-limits), [https://docs.orcarouter.ai/routing/free-models](https://docs.orcarouter.ai/routing/free-models), [https://docs.orcarouter.ai/](https://docs.orcarouter.ai/)
- **Assessment note:** Do not infer 1M context for the `orcarouter/free` router as a whole.

### 8. `merkium ✅ 30rpm 1m contex` — EXACT_MODEL_IDS_MATCH; 30_RPM_PER_KEY; CONTEXT_ONLY_CHARON

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Merkium model docs list exact `charon-1.2` and `neptune-1.1` route identifiers.
- **Published limits:** 30 RPM per API key with a minimum 2-second spacing between requests; no daily limit published in retrieved docs.
- **Pool scope:** Per API key. Cross-key or account-wide aggregation not established.
- **Protocol / capabilities:** Chat Completions, streaming, tool calling and reasoning interfaces documented. Does not establish actual end-to-end agent reliability.
- **Model specifications:** Charon 1.2 has 1M context and 16,384 max output. Neptune 1.1 max output 16,384 is listed; context is not stated in the retrieved model table.
- **Route mapping:** Local aliases match exact provider model IDs. The 1M-context note applies to Charon, not Neptune by default.
- **Account-specific unknowns:** Current key entitlement, remaining quota and service availability UNKNOWN.
- **Sources:** [https://www.merkium.nl/docs/models](https://www.merkium.nl/docs/models), [https://www.merkium.nl/docs/rate-limits](https://www.merkium.nl/docs/rate-limits)
- **Assessment note:** Local blanket 1m-context label must not be propagated to both models.

### 9. `cohere ✅ 256-c 1000-monthly 20-rpm-per-model` — EXACT_MODEL_ID_MATCH; QUOTA_KEY_TIER_DEPENDENT

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Cohere officially lists North Mini Code 1.0 and provides a compatibility API endpoint; configured model ID matches the published model identifier.
- **Published limits:** Trial keys: North Mini Code 20 requests/minute; trial API keys generally have a 1,000 API-call monthly allowance. Production/evaluation keys have different limits (docs list higher RPM); actual key type is unknown.
- **Pool scope:** RPM is model/key-tier specific per Cohere docs; monthly trial allowance applies to trial API key/API usage, not automatically a 1,000-call allowance per model.
- **Protocol / capabilities:** Model docs describe reasoning, tool use, structured outputs and image inputs. API supports Chat and Chat Completions. Route compatibility still untested.
- **Model specifications:** 256K context, 64K max output in Cohere model docs.
- **Route mapping:** Local `north-mini-code-1.0` is exact model id; base URL is Cohere compatibility endpoint. No serving failure/success evidence.
- **Account-specific unknowns:** Trial vs production/evaluation key, remaining monthly calls and actual current RPM UNKNOWN.
- **Sources:** [https://docs.cohere.com/v1/docs/north-mini-code-1.0](https://docs.cohere.com/v1/docs/north-mini-code-1.0), [https://docs.cohere.com/v2/docs/rate-limits](https://docs.cohere.com/v2/docs/rate-limits)
- **Assessment note:** Local `1000-monthly` and `20-rpm-per-model` notes are broadly consistent for a trial key but require tier qualification.

### 10. `negaia ✅ 10-rpm 100-rpd` — DOCS_FOUND; ACCOUNT_WIDE_SHARED_FREE_POOL; 10_RPM_100_RPD_PUBLISHED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** The local name `negaia` points to NagaAI service domain `naga.ac`; docs show OpenAI-compatible API and `:free` model convention.
- **Published limits:** Free models: 10 RPM and 100 RPD. Provider docs specify shared free quota across all free model IDs and API keys for the same account; rolling windows begin with first request; `Retry-After` is provided. Paid models have no strict RPM limit per pricing page.
- **Pool scope:** Account-wide free-model pool shared across every key and free model, not per model.
- **Protocol / capabilities:** OpenAI-compatible chat API and provider model-list API documented. Actual tool/structured output behavior depends on model.
- **Model specifications:** Naga lists free models such as Muse Ember, Toolcall, GLM and Nemotron in its catalog; the configured Nemotron/Muse IDs are route-specific strings and exact served versions should remain unverified.
- **Route mapping:** Provider display name differs from local label; domain establishes a strong provider-domain mapping, not account identity confirmation.
- **Account-specific unknowns:** User account free tier, model allowlist, keys and current pool remaining UNKNOWN.
- **Sources:** [https://naga.ac/pricing](https://naga.ac/pricing), [https://docs.naga.ac/api-reference/rate-limits](https://docs.naga.ac/api-reference/rate-limits)
- **Assessment note:** The local quota note is substantiated but its pool scope needs correction from any implicit per-model interpretation to shared account pool.

### 11. `aihubmix ✅ per model 5 rpm, 100 rpd, 1M tokens/day. 1m-contex` — DOCS_FOUND; SHARED_ACCOUNT_POOL; LOCAL_NOTE_CORRECTION_REQUIRED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** AIHubMix official free-model catalog describes a shared free tier and lists 42 free models; local host matches the API provider domain.
- **Published limits:** Before first top-up: 10 trial calls total across all free models. After a $1+ top-up: shared account quotas of 100 requests/day, 10 RPM and 1M tokens/day. Some models carry higher request weights and lower effective counts (e.g. weight-2 models can consume 2 units, yielding about 5 RPM/50 daily units).
- **Pool scope:** Account-wide shared across free models; not per-model. Exact user status (pre-top-up vs topped-up) unknown.
- **Protocol / capabilities:** Catalog says supported models provide Chat Completions, Messages and Responses protocols; model-specific feature support still varies.
- **Model specifications:** Mimo, MiniMax, Nemotron and GLM have current catalog entries, but local model aliases/versions must be checked individually; membership is mutable.
- **Route mapping:** Local `per model 5 rpm, 100 rpd` annotation is inaccurate/incomplete as a general policy: current published post-top-up baseline is 10 RPM/100 daily requests/1M tokens shared account-wide; weighted models consume more units.
- **Account-specific unknowns:** Whether the account has topped up at least $1, key-level model allowlist and remaining quota UNKNOWN.
- **Sources:** [https://aihubmix.com/models/free](https://aihubmix.com/models/free), [https://docs.aihubmix.com/](https://docs.aihubmix.com/)
- **Assessment note:** Preserve the original local note in inventory history; this mission adds a dated, sourced correction rather than editing the snapshot.

### 12. `requesty ✅ 20 rpm, 200 rpd across all free models` — DOCS_FOUND; 200_RPD_SHARED_FREE_POOL; 20_RPM_NOT_VERIFIED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Requesty free-model page describes one OpenAI-compatible API across multiple provider models; configured endpoint is consistent with the documented router.
- **Published limits:** Public free plan: 200 requests/day. No authoritative fixed 20 RPM limit was found in retrieved official public docs. Terms indicate free limits may change.
- **Pool scope:** Daily 200 requests shared across all free models, not 200 per model.
- **Protocol / capabilities:** OpenAI-compatible endpoint; documented model catalog includes model-specific context/capability information. Exact tool compatibility for each configured model must be established model-by-model.
- **Model specifications:** Configured Nemotron 3 Ultra, Gemma 4 31B and Nemotron 3.5 Lightning IDs appear in the catalogue/family; exact route/version/feature parity is not fully established by this quota page.
- **Route mapping:** Local `20 rpm` note is not corroborated by the retrieved public Requesty docs; keep it LOCAL_OPERATOR_NOTE_UNVERIFIED. The 200 RPD shared free-tier statement is provider-documented.
- **Account-specific unknowns:** Current account plan, daily quota remaining and any account-specific RPM cap UNKNOWN.
- **Sources:** [https://www.requesty.ai/free-models](https://www.requesty.ai/free-models), [https://www.requesty.ai/pricing](https://www.requesty.ai/pricing)
- **Assessment note:** Do not convert missing public RPM statement to unlimited RPM; classify as UNKNOWN.

### 13. `inferway` — EXACT_API_HOST; KEY_SPECIFIC_LIMITS; ACCOUNT_TIER_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Inferway quickstart documents exact API base URL and Qwen4 35B-A3B Uncensored Chat as its primary example.
- **Published limits:** Rate limits are account/key-specific and communicated through headers/console; concurrency and caps vary by funded/unfunded account. Docs describe up to 15 concurrent requests for certain unfunded trial access; do not generalize across all accounts/models.
- **Pool scope:** Per API key/account and plan; exact rate bucket aggregation not established for the user account.
- **Protocol / capabilities:** OpenAI-compatible chat endpoint and streaming documented. Tool calling is shown/listed for the model, but no live route verification.
- **Model specifications:** Provider catalogue lists `qwen/qwen4-35b-a3b-uncensored`; model page indicates 1M context and 262,144 output. User config string is exact if the prefix is retained; backend model serving remains provider claim.
- **Route mapping:** Base URL matches official docs. The local configured model ID appears in docs, but exact served upstream identity remains not independently verified.
- **Account-specific unknowns:** API-key funded status, account concurrency, RPM and remaining credit UNKNOWN.
- **Sources:** [https://inferway.ai/docs](https://inferway.ai/docs), [https://inferway.ai/models](https://inferway.ai/models)
- **Assessment note:** No quota/credit inference from configured route presence.

### 14. `nararouter 30rpm 3mpd` — DOCS_FOUND; TIER0_30_RPM_2_CONCURRENCY_3M_TPD; ACCOUNT_TIER_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** NaraRouter quickstart documents the configured API host and account tier model.
- **Published limits:** Tier0 docs state 30 RPM, 2 concurrent requests and 3M tokens/day. Higher tiers depend on lifetime top-ups and change RPM/concurrency/token budgets. Daily token budget is segregated by model class (e.g. base/Lite/Pro), not necessarily one homogeneous pool.
- **Pool scope:** Tier-specific RPM/concurrency plus per-model-class daily token buckets. Exact current user tier is unknown.
- **Protocol / capabilities:** OpenAI-compatible API is documented; tool behavior and compatibility are model/route-specific.
- **Model specifications:** Free GLM and Mistral routes are listed by the provider. Exact model revision and tool support require per-model catalog confirmation.
- **Route mapping:** Local `30rpm 3mpd` corresponds to published Tier0 figures, but account tier and concurrency must be included; 3M/day is a per-model-class allowance, not a blanket global token pool.
- **Account-specific unknowns:** Current lifetime top-up tier, model class, token balance and per-key eligibility UNKNOWN.
- **Sources:** [https://router.bynara.id/docs](https://router.bynara.id/docs)
- **Assessment note:** No top-up or plan changes performed.

### 15. `opentyphoon` — MODEL_ID_FAMILY_MATCH; 128K_CONTEXT; 5_RPS_AND_200_RPM_DOCUMENTED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** OpenTyphoon model docs list the configured Typhoon v2.5 30B A3B Instruct model family.
- **Published limits:** Model/API docs specify 5 requests/second and a stated 200 requests/minute cap. This is a provider-published cap; actual account/key policy and current availability remain unknown.
- **Pool scope:** Account/API-level rate policy in docs; exact multi-key aggregation not established.
- **Protocol / capabilities:** OpenAI-style API documented. A model being described as agentic does not itself prove native tool-call or Agentic workflow reliability; specific tool endpoint details need separate evidence.
- **Model specifications:** Typhoon v2.5 30B A3B Instruct page documents 128K context.
- **Route mapping:** Configured model ID `typhoon-v2.5-30b-a3b-instruct` matches documented model family. No exact serving revision or adapter validation.
- **Account-specific unknowns:** Current API key quota, service state and account-specific caps UNKNOWN.
- **Sources:** [https://docs.opentyphoon.ai/en/models/](https://docs.opentyphoon.ai/en/models/), [https://docs.opentyphoon.ai/en/api/rate-limits/](https://docs.opentyphoon.ai/en/api/rate-limits/)
- **Assessment note:** Provider-published rate numbers may be subject to plan-specific restrictions.

### 16. `malibu` — DOCS_FOUND; ELIGIBILITY_GATED_1M_TPD; RPM_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Malibu publishes the configured GLM-5.3 Flash Uncensored model route and OpenAI-compatible API service.
- **Published limits:** Eligible Google/GitHub/wallet accounts receive 1M free API tokens/day on available standard Apple Silicon pool models. Docs do not publish a universal RPM cap. Free access depends on account eligibility and model pool availability.
- **Pool scope:** Daily free token allowance is account eligibility-based and applies to standard pool models; exact model-class accounting and concurrency not established.
- **Protocol / capabilities:** OpenAI-compatible API and model features (including tools/reasoning) appear in individual model docs; not independently validated on this route.
- **Model specifications:** GLM-5.3 Flash Uncensored model listing reports 200K context and 131K output; provider listing not independent serving verification.
- **Route mapping:** Configured model name matches model page slug. Local config does not state user eligibility for the free daily allowance.
- **Account-specific unknowns:** Google/GitHub/wallet eligibility, active pool slot, free allowance and any paid credit UNKNOWN.
- **Sources:** [https://malibu.tech/uncensored/free-uncensored-ai-api/](https://malibu.tech/uncensored/free-uncensored-ai-api/), [https://malibu.tech/docs/getting-started/daily-free-models](https://malibu.tech/docs/getting-started/daily-free-models)
- **Assessment note:** Do not describe 1M TPD as guaranteed for this account.

### 17. `beatapi 1rpm` — DOCS_FOUND; PRE_TOPUP_1_RPM; MODEL_ID_MISMATCH_HY4

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** BeatAPI docs list free model identifiers and their rate policy.
- **Published limits:** Before first top-up, free models have one successful request per minute. After any top-up, the stated allowance can rise to 10 RPM. Daily limits are not fixed in the retrieved page; availability and free-model caps can change.
- **Pool scope:** Account/key free tier; exact aggregation across keys not established in retrieved documentation.
- **Protocol / capabilities:** Model API/docs list OpenAI-compatible text endpoints; tools and other capabilities must be confirmed per model.
- **Model specifications:** Official free model list includes `glm-5.3-flash-free` and `hy4.1-flash-free`. The local `hy4-flash-free` does not match the currently documented ID.
- **Route mapping:** `hy4-flash-free` appears stale or unresolved relative to current documented `hy4.1-flash-free`; do not edit config automatically. Local 1RPM is accurate only for the pre-top-up tier, not universal.
- **Account-specific unknowns:** Top-up status, account quota, current model availability and ID alias mapping UNKNOWN.
- **Sources:** [https://beatapi.io/docs/free-models](https://beatapi.io/docs/free-models), [https://beatapi.io/docs](https://beatapi.io/docs)
- **Assessment note:** A provider alias mapping may exist, but absent explicit documentation do not assume it.

### 18. `xkiro 1m-daily` — DOCS_FOUND; PLAN_DEPENDENT_LIMITS; 1M_TPD_NOT_VERIFIED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** xKiro docs describe plan-based request, token and concurrency controls; exact Qwen model pages are available.
- **Published limits:** RPM is plan-dependent; daily free-token bucket resets at 00:00 UTC; concurrency is grouped by model family/account. No universal 1M tokens/day user entitlement was established from the public docs.
- **Pool scope:** Account plan plus model-group concurrency; per-model group rules differ. Exact plan not known.
- **Protocol / capabilities:** OpenAI-compatible chat and Messages API documented. Tool/vision/structured outputs vary by model.
- **Model specifications:** `qwen/qwen3.8-max:free` is listed with 1M context and 66K max output. Other configured Qwen/stealth/recursive routes need separate exact model pages and may have distinct resource policies.
- **Route mapping:** The local `1m-daily` label is not verified as current account allowance. Do not generalize Qwen Max context or concurrency to six routes.
- **Account-specific unknowns:** Plan tier, daily token allocation, exact RPM, key permissions and per-model availability UNKNOWN.
- **Sources:** [https://docs.xkiro.com/api/rate-limits/](https://docs.xkiro.com/api/rate-limits/), [https://docs.xkiro.com/api/concurrency-limits/](https://docs.xkiro.com/api/concurrency-limits/), [https://docs.xkiro.com/](https://docs.xkiro.com/)
- **Assessment note:** Public API docs include GET usage/limits capability, but no endpoint was called.

### 19. `cheapllm` — DOCS_FOUND; CURRENTLY_PAID_MODEL; CREDIT_AND_ALIAS_UNKNOWN

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** CheapLLM current home page advertises Qwen4 35B A3B and DeepSeek V4.1 Flash as paid APIs.
- **Published limits:** Qwen4 35B A3B currently shown as paid at $0.04/M input and $0.30/M output; the provider page states no per-key, per-minute or per-day request cap. Prepaid credits are required; a lack of a published RPM cap does not establish unlimited or guaranteed capacity.
- **Pool scope:** Prepaid account credit and service capacity; no public shared request-pool definition or daily limit found.
- **Protocol / capabilities:** Provider advertises API model access; no independently verified tool/structured-output/streaming compatibility evidence captured in this pass.
- **Model specifications:** Qwen4 35B A3B is priced paid, not an advertised zero-cost free route on the current provider page.
- **Route mapping:** Configured local alias `qwen4-35b-a3b` omits namespace/revision; likely model family mapping but exact API ID not confirmed. Do not assume it is free.
- **Account-specific unknowns:** Account credit balance, API key entitlement, actual endpoint policy and model alias resolution UNKNOWN.
- **Sources:** [https://cheapllm.shop/](https://cheapllm.shop/)
- **Assessment note:** Local enablement does not imply free access; no configuration changed.

### 20. `pollinations` — DOCS_FOUND; SHARED_ACCOUNT_POOL; POSITIVE_BALANCE_PREREQUISITE; MODEL_SLUG_UNRESOLVED

- **Documentation status:** PROVIDER_DOCUMENTATION_FOUND.
- **Service / identity:** Pollinations documents OpenAI-compatible Chat Completions, Responses and Messages interfaces.
- **Published limits:** Zero-price models share an account-wide pool across all keys: 20 requests/minute and 2,000 requests per rolling 24 hours. The docs describe a burst of up to 20 starts with one slot refilled every 3 seconds; do not relabel this as a 20-concurrent-workflow guarantee. Individual models may be stricter. Free use requires an eligible positive Quest or paid balance usable by the API key.
- **Pool scope:** Account-wide across all API keys and all zero-price models (except agents); rolling 24-hour request window, not a calendar midnight reset. Switching keys or models does not reset it.
- **Protocol / capabilities:** Docs explicitly list streaming, tools/function calls, vision and structured outputs for text APIs; support depends on chosen model.
- **Model specifications:** Configured community Nemotron slug was not individually matched to a current public catalog entry in this pass; model identity/availability remains unresolved.
- **Route mapping:** The namespace/slug `community/YoannDev90/vercel-nemotron-3.5-lightning:free` is not confirmed as active. Do not infer availability from `:free` suffix.
- **Account-specific unknowns:** Quest/paid balance, API key permission, model availability and any model-specific stricter limits UNKNOWN.
- **Sources:** [https://gen.pollinations.ai/docs/tag/text](https://gen.pollinations.ai/docs/tag/text), [https://gen.pollinations.ai/docs](https://gen.pollinations.ai/docs)
- **Assessment note:** No API list-models or quota endpoint was called.

## 4. Shared quota-pool conclusions

### Provider-documented shared pools
- **NagaAI:** all free model IDs and API keys share an account-wide 10 RPM / 100 RPD bucket.
- **AIHubMix:** after the $1+ top-up threshold, free-model quotas are shared at account level; request weights can make per-model effective request counts lower.
- **Requesty:** its 200 free requests/day are shared across free models.
- **OrcaRouter:** all keys under the same Workspace share the Workspace request bucket; free-model entitlement is tier-dependent and the catalog rotates.
- **Pollinations:** zero-price model request pools are shared across API keys in the account; 20 RPM and 2,000 requests per rolling 24h, with a burst refill rule. The docs do not establish 20 simultaneous Agent workflows.
- **Vaaya:** one advertised free API key is described as covering multiple model families; exact internal per-model quota accounting is not fully published.
- **NaraRouter:** tier-level RPM/concurrency plus daily token buckets separated by model class.
- **xKiro:** plan-level RPM/free tokens with model-group concurrency semantics; exact account plan unknown.

### Not enough evidence to merge pools
- Repeated model IDs across unrelated providers (e.g. Nemotron, GLM, Gemma) do not establish shared quota pools.
- Shared base URLs for `agent router`/`agent-router` and `gpt xi`/`gemini` do not prove same credential/account; these groups are outside this active-Provider-only documentation batch and remain unresolved.
- A common Provider group does not automatically imply all models draw from identical daily-token accounting; only use a published pool scope where the provider documents it.

## 5. Identity and capability caveats

1. **Model card ≠ serving route.** Upstream artifact context, quantization, or capability claims do not prove that a gateway serves the same revision or honors the same limits.
2. **Gateway suffixes and aliases matter.** `:free`, namespace prefixes, router aliases and dynamic routes may identify the Provider’s routing wrapper, not a first-party canonical model ID.
3. **Dynamic routing cannot inherit static capabilities.** `orcarouter/free` must be assessed as a dynamic route with a candidate set, not as one fixed model with a single context limit.
4. **Model-specific contexts stay model-specific.** In particular: Merkium’s 1M context only applies to Charon 1.2; Vaaya’s published context differs between DeepSeek, GPT-OSS and Gemma; Uno’s limits vary by free route.
5. **Tool support is not Agentic qualification.** Documentation describing tool APIs is a prerequisite/capability fact only; it does not establish task acceptance, tool execution reliability, safe retry, or end-to-end workflow success.
6. **No inference from current local enablement.** `disabled:false` is local configuration state, never evidence of active account balance, provider accessibility or dispatch permission.

## 6. Existing execution evidence recovery

The prior Library search exposed a published, versioned experiment record that was not reflected in the original preliminary note. Its sanitized JSON measurement records and measurement sheet were fetched at the exact experiment commit, allowing the existing evidence to be recovered without rerunning any Provider.

#### 6.1 Matched Normal Hermes vs Skill-only execution on the Main Route

**Evidence source:** `blockyz/hermes-router-orchestrator`, experiment commit `cec881bccc1d15c8d87637bad5e0b93395d7936c`; see the [measurement sheet](https://github.com/blockyz/hermes-router-orchestrator/blob/cec881bccc1d15c8d87637bad5e0b93395d7936c/experiments/skill-only-vs-router/measurement-data/sheet.csv), [Normal Hermes chain record](https://github.com/blockyz/hermes-router-orchestrator/blob/cec881bccc1d15c8d87637bad5e0b93395d7936c/experiments/skill-only-vs-router/measurement-data/chain-A.json), [Skill-only chain record](https://github.com/blockyz/hermes-router-orchestrator/blob/cec881bccc1d15c8d87637bad5e0b93395d7936c/experiments/skill-only-vs-router/measurement-data/chain-B.json), and [final direct Skill-only record](https://github.com/blockyz/hermes-router-orchestrator/blob/cec881bccc1d15c8d87637bad5e0b93395d7936c/experiments/skill-only-vs-router/measurement-data/final-direct.json). The source report describes two comparable parent scenarios per arm, using the same configured `sealion coding` route and common objective acceptance criteria.

| Measure | Normal Hermes (A) | Skill-only (B) | Scope |
|---|---:|---:|---|
| Parent tasks accepted | 2/2 | 2/2 | Two matched scenarios: S1 simple one-shot; S3+S4 parallel independent calculations with parent aggregation |
| S1 latency | 8.702 s | 9.494 s | One request per arm |
| S3+S4 latency | 30.210 s | 36.662 s | Four model calls per arm |
| Reported median of two task durations | 19.456 s | 23.078 s | Descriptive statistic only; not the Contract's nearest-rank P50 |
| Input tokens | 18,155 | 26,093 | Observed client/HTTP boundary |
| Output tokens | 959 | 1,132 | Observed client/HTTP boundary |
| Model calls | 5 | 5 | Per arm across both tasks |
| Maximum observed parallel width | 2 | 2 | Observed in the parallel scenario |

The source report calculates the Skill-only overhead as 18.6% higher median latency, 43.7% more input tokens, and 18.0% more output tokens for this small matched sample. Both arms achieved the same accepted parent outcomes. This is **execution-policy/Skill overhead evidence**, not a model-vs-model comparison: both arms used the same model and configured Route. Do not assign the difference to the model itself or use it to rank any other Provider.

Measurement provenance is good enough to retain exact observed request counts, status, model-reported ID, durations and client-boundary token counts. However, the experiment has only two paired parent-task scenarios, no independently graded quality rubric, no critical-failure assessment, and no adequate reliability sample. Its two-observation median is the conventional arithmetic median, whereas Contract v1.0 specifies nearest-rank percentiles; p95 is explicitly reported as insufficient. Hidden proxy retries/upstream quota deductions remain unknown. These numbers therefore do not populate contract P50/P95, Provider quota consumption, resource utility, or a performance score.

#### 6.2 Direct coding-child evidence for `sealion coding`

The published [child execution record](https://github.com/blockyz/hermes-router-orchestrator/blob/cec881bccc1d15c8d87637bad5e0b93395d7936c/experiments/skill-only-vs-router/measurement-data/child.json) records a bounded coding child on the same `sealion coding` route. It made three model calls across a tool-assisted read/patch sequence, completed in 63.294 seconds, reported 9,630 input and 271 output tokens, and the experiment report states that the corrected function passed the objective cases `-2`, `0`, and `7`. This is a concrete, single-workflow coding observation; it is not a statistically sufficient implementation qualification, a general code-quality grade, or proof of unrestricted repository-agent capability.

The record reports the served model identifier as `aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4`, matching the configured ID. This is an observed response field, not independent upstream attestation of backend revision/weights. `sealion coding` remains the Main Model assignment; Main assignment and Specialist/Coordinator qualification remain separate.

#### 6.3 Previously retained historical observations

- Agnes 3.0 Flash: 7/7 coding outcomes and 7.93 seconds reported; original scenario identity/adjudication, independence, route fingerprint and full task boundaries are still missing.
- Koskon Coder Flash: 7/7 coding, 2/2 debugging, 4/4 review; about 2.7 seconds and tool calling reported. Koskon is disabled in the 2026-12-27 local inventory. Its earlier route observations are not evidence of current availability; the later experiment also states the Koskon models were absent from the live proxy model inventory and withheld from execution.

No raw task prompts, adjudication rubric records, or independent scenario ledger sufficient for formal statistical quality scoring were recovered. The exact experiment measurement files are retained as `OBSERVED` evidence for the Main route and exact workflows only; Agnes and Koskon remain `OBSERVED — INCOMPLETE PROVENANCE`. No evidence maturity band, confidence bound, model quality score, or formal qualification is inferred.

## 7. Effect on v1.0 scoring and matrices

| Contract field/view | Effect of this mission | Status after mission |
|---|---|---|
| Identity / Provider documentation | Provider-public facts added for 19/20 active groups; Oxygen unresolved. | PARTIALLY_RESOLVED |
| Context/output limits | Some Provider/model published values added; configured/effective limits remain unknown. | PARTIALLY_RESOLVED |
| Quota/service restrictions | Pool scope and tier conditions improved for many groups; actual account values unknown. | PARTIALLY_RESOLVED |
| Protocol/tool capability | Documentation claims captured, no behavioral route verification. | DOCUMENTED_ONLY / PARTIAL |
| Matrix C (Capabilities & limitations) | Can now display documented Provider/model facts and explicit unknowns. | PARTIAL |
| Matrix A (role/mode) | No adequate direct Coordinator or complete mode evidence retrieved. | INDETERMINATE |
| Matrix B (task specialist) | A single bounded SEA-LION code-child workflow and two accepted parent workflows are now documented; no independently graded task rubric or sufficient task sample exists. | INDETERMINATE |
| Matrix D (risk/complexity/qualification) | No valid acceptance, E2E, quality, critical failure and reliability evidence. | INDETERMINATE |
| Quality / operational score | Exact same-route execution measurements recovered for two paired workflows, but no model-vs-model cohort, graded quality, adequate sample, comparable account quota or calibrated operational anchors. | UNKNOWN / NOT_SCORED |
| Preference tier | No qualified candidates/comparable cohorts. | NONE_ASSIGNED |

**No qualification or ranking changed.** The enriched CSV carries the original assessment fields unchanged and appends Provider fact fields. All 99 association rows are retained. The 48 associations belonging to the 20 active-local Provider groups receive researched Provider facts. The remaining 51 associations (43 disabled + 8 unresolved) are retained but explicitly marked `OUT_OF_SCOPE_DISABLED_OR_UNKNOWN`; no documentation assessment was performed for them in this mission.

## 8. Remaining facts that cannot be resolved from public documentation

- Exact account tier/plan, active API-key status, remaining quota, account top-up/payment gate and reset state for each Provider.
- Whether local duplicated base URLs correspond to the same credentials/account or separate tenants.
- Exact model/backend/quantization served by some gateways and whether alias strings still resolve as configured.
- Effective context and output limits of each configured route, rather than upstream model catalogue values.
- Provider-side concurrency and per-key restrictions where public docs state only plan-dependent values.
- Existing historical execution ledger and full scenario attribution needed for statistical scoring.

No user credential or dashboard data was accessed; no account-specific limits were guessed.

## 9. Mission controls and change record

- No API, `/models`, usage, quota, account, or inference endpoint was called.
- No provider quota was consumed.
- No configuration, credentials, rate limits, local aliases, or disabled flags were changed.
- No repository, branch, commit, push, or deployment was changed.
- Main Model `sealion coding` remains unchanged.
- The 2026-12-27 inventory snapshot remains immutable; corrections are recorded here as a later assessment layer.
- Contract v1.0, its frozen methodology and provisional numerical parameters remain unchanged.

## 10. Source register (official public pages)

All pages below were accessed on 2026-12-27. Provider docs establish what a provider publishes, not the entitlement or serving behavior of the user’s account.

- https://aethercomputee.com/docs
- https://unorouter.com/en/docs/platform/errors-and-rate-limits
- https://unorouter.com/
- https://docs.sea-lion.ai/guides/inferencing/api
- https://huggingface.co/aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4
- https://www.agnes-ai.com/en/docs/agnes-30-flash
- https://vaaya.ai/free-llm-api
- https://vaaya.ai/
- https://docs.orcarouter.ai/operations/rate-limits
- https://docs.orcarouter.ai/routing/free-models
- https://docs.orcarouter.ai/
- https://www.merkium.nl/docs/models
- https://www.merkium.nl/docs/rate-limits
- https://docs.cohere.com/v1/docs/north-mini-code-1.0
- https://docs.cohere.com/v2/docs/rate-limits
- https://naga.ac/pricing
- https://docs.naga.ac/api-reference/rate-limits
- https://aihubmix.com/models/free
- https://docs.aihubmix.com/
- https://www.requesty.ai/free-models
- https://www.requesty.ai/pricing
- https://inferway.ai/docs
- https://inferway.ai/models
- https://router.bynara.id/docs
- https://docs.opentyphoon.ai/en/models/
- https://docs.opentyphoon.ai/en/api/rate-limits/
- https://malibu.tech/uncensored/free-uncensored-ai-api/
- https://malibu.tech/docs/getting-started/daily-free-models
- https://beatapi.io/docs/free-models
- https://beatapi.io/docs
- https://docs.xkiro.com/api/rate-limits/
- https://docs.xkiro.com/api/concurrency-limits/
- https://docs.xkiro.com/
- https://cheapllm.shop/
- https://gen.pollinations.ai/docs/tag/text
- https://gen.pollinations.ai/docs

## 11. Result

**Mission result: COMPLETE — STATIC FACT RESOLUTION (PARTIAL FACT COVERAGE).** Provider documentation coverage increased and quota-pool semantics were clarified without consuming quota. The remaining blocker is evidence that only account-specific access or existing historical execution records can resolve. The accessible historical experiment records are now ingested into the evidence register. The next valid step is to derive the four assessment matrices from this fact/evidence snapshot and explicitly show remaining INDETERMINATE/NOT_ASSESSED cells; any further evidence intake must use already-existing authorized records, not new Provider probes. If that evidence does not exist, the correct v1.0 outcome remains `INSUFFICIENT_EVIDENCE` until a separately approved change to scope.
