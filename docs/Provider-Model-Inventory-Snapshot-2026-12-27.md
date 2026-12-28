# Hermes Router — Provider / Model Inventory Snapshot

**Snapshot date:** 2026-12-27  
**Source:** User-supplied output of `D:\cliproxy\node extract.js`  
**Purpose:** Initial inventory input for `Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md`  
**Assessment status:** Inventory captured; model/provider/route qualification and scoring are **NOT YET ASSESSED**.

> This document transcribes the supplied local configuration snapshot. It does not independently verify provider documentation, credentials, connectivity, quota, actual rate limits, model identity, tool support, context limits, reliability, quality, or route performance. Provider annotations such as `10rpm`, `1m-context`, `100rpd`, and `✅` are operator-supplied notes, not verified facts.

## 1. Snapshot summary

| Measure | Count / interpretation |
|---|---:|
| Provider configuration groups | 37 |
| Configured model entries / provider associations | 99 |
| `disabled: false` | 20 groups — enabled in this local configuration only |
| `disabled: true` | 14 groups — disabled in this local configuration |
| `disabled: null` | 3 groups — enablement state unresolved |
| Groups with no configured models | 1 (`runcomputer`) |

The 99 entries are **provider/model associations**, not 99 unique upstream models. The same upstream model may appear under multiple providers or aliases. No deduplication or shared-pool inference is performed in this snapshot.

## 2. Interpretation rules

- `disabled: false` means the local config does not mark the provider disabled. It does **not** prove valid credentials, endpoint reachability, quota availability, dispatch authorization, or operational reliability.
- `disabled: true` means the provider is disabled in the supplied local config. It must not be treated as dispatch-eligible unless the configuration is deliberately changed through the approved process.
- `disabled: null` means the supplied configuration does not establish enabled/disabled state. Treat it as **UNKNOWN**, not enabled.
- An alias-to-model mapping is preserved exactly as supplied. An alias is not proof that the upstream identity or model revision is correct.
- A configured base URL is a local configuration fact, not proof of endpoint ownership, service behavior, or separate quota pools.
- Quota/rate/context annotations in provider names are unverified operator notes until supported by authoritative documentation or existing observed evidence.
- Inventory presence never grants execution permission. The Scheduler and Resource Coordination remain the authorities for eligibility and admission.
- No numeric quality, reliability, latency, or resource-efficiency score is assigned from names, model sizes, provider notes, or enablement state.

## 3. Provider inventory

### 3.1 Configured as not disabled (`disabled: false`)

| Provider name (as supplied) | Base URL | Configured models / local alias → configured model ID | Operator note (unverified) |
|---|---|---|---|
| `oxygen` | `https://oxy-gen.ir/v1` | `oxy/coder-parsa-free` | — |
| `aether` | `https://api.aethercomputee.com/v1` | `mimo aether` → `mimo-2.6-flash` | — |
| `uno` | `https://api.unorouter.com/v1` | `kimi uno` → `kimi-k3.1-pro:free`; `luna uno` → `gpt-6-luna:free`; `6 gpt uno` → `gpt-6:free`; `glm uno` → `glm-5.3-flash:free`; `3 gemini uno` → `gemini-3-flash:free`; `gemini 3.6 uno` → `gemini-3.6-flash:free` | — |
| `see lion ✅ 10rpm` | `https://api.sea-lion.ai/v1/` | `sealion coding` → `aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4`; `sealion documenting chat` → `aisingapore/Qwen-SEA-LION-v5-27B` | `10rpm` |
| `agens ✅ c-512K` | `https://apihub.agnes-ai.com/v1` | `agnes middle code` → `agnes-3.0-flash` | `c-512K` |
| `vaaya ✅ 200,000tpd deepsick-1m gpt-oss-128k 30rpm` | `https://vaaya.ai/api/llm/v1/` | `vaaya` → `vaaya/free`; `deep vaaya` → `deepseek/deepseek-v4.1-flash:free`; `oss vaaya` → `openai/gpt-oss-120b:free`; `google/gemma-4-26b-a4b-it:free`; `whisper vaaya` → `openai/whisper-large-v3-turbo:free`; `qwen vaaya` → `qwen/qwen3-embedding-8b:free` | `200,000tpd`, `deepsick-1m`, `gpt-oss-128k`, `30rpm` |
| `orc ✅ 50 rpm 1m-context` | `https://api.orcarouter.ai/v1` | `glm orc` → `z-ai/glm-5.3-flash-free`; `auto deepsick orc` → `orcarouter/free` | `50 rpm`, `1m-context` |
| `merkium ✅ 30rpm 1m contex` | `https://chat.merkium.nl/api/v1` | `chat merkium` → `charon-1.2`; `code merkium` → `neptune-1.1` | `30rpm`, `1m contex` |
| `cohere ✅ 256-c 1000-monthly 20-rpm-per-model` | `https://api.cohere.ai/compatibility/v1` | `code cohere` → `north-mini-code-1.0` | `256-c`, `1000-monthly`, `20-rpm-per-model` |
| `negaia ✅ 10-rpm 100-rpd` | `https://api.naga.ac/v1` | `muse ember 1m-c negaia` → `meta/muse-ember-1.1:free`; `toolcall 1m-c negaia` → `scaledown/toolcall:free`; `glm 5.3 negaia` → `z-ai/glm-5.3:free`; `nemo ultra negaia` → `nvidia/nemotron-3-ultra-550b-a55b:free` | `10-rpm`, `100-rpd` |
| `aihubmix ✅ per model 5 rpm, 100 rpd, 1M tokens/day. 1m-contex` | `https://aihubmix.com/v1` | `mimo aihubmix` → `xiaomi-mimo-v2.6-pro-free`; `minimax aihubmix` → `coding-minimax-m3-free`; `nemotron aihubmix` → `nemotron-3-ultra-550b-a55b-free`; `glm aihubmix` → `glm-latest-free` | `per model 5 rpm`, `100 rpd`, `1M tokens/day`, `1m-contex` |
| `requesty ✅ 20 rpm, 200 rpd across all free models` | `https://router.requesty.ai/v1` | `nemortron requesty 1m-contex` → `nvidia/nemotron-3-ultra-550b-a55b`; `google/gemma-4-31b-it`; `Sub-agent nemo requesty 1m-c` → `nvidia/nemotron-3.5-lightning-30b-a3b` | `20 rpm`, `200 rpd across all free models` |
| `inferway` | `https://api.inferway.ai/v1` | `qwen/qwen4-35b-a3b-uncensored` | — |
| `nararouter 30rpm 3mpd` | `https://router.bynara.id/v1` | `glm nararouter` → `glm-5.3-flash-free`; `mistral nararouter` → `mistral-medium-free` | `30rpm`, `3mpd` |
| `opentyphoon` | `https://api.opentyphoon.ai/v1` | `docs&chat opentyphoon` → `typhoon-v2.5-30b-a3b-instruct` | — |
| `malibu` | `https://api.malibu.tech/v1/` | `glm-5.3-flash-uncensored` | — |
| `beatapi 1rpm` | `https://api.beatapi.io/v1` | `glm-5.3-flash-free`; `hy4-flash-free` | `1rpm` |
| `xkiro 1m-daily` | `https://api.xkiro.com/v1` | `qwen/qwen3.8-omni-flash:free`; `qwen/qwen3.8-max:free`; `qwen/qwen3.8-max-preview:free`; `stealth/glyph-cluster:free`; `stealth/iceman:free`; `recursive/flint-v1.1:free` | `1m-daily` |
| `cheapllm` | `https://cheapllm.shop/v1/` | `qwen4-35b-a3b` | — |
| `pollinations` | `https://gen.pollinations.ai/v1` | `community/YoannDev90/vercel-nemotron-3.5-lightning:free` | — |

### 3.2 Disabled in local configuration (`disabled: true`)

| Provider name (as supplied) | Base URL | Configured models / local alias → configured model ID | Operator note (unverified) |
|---|---|---|---|
| `tokenrouter` | `https://api.tokenrouter.com/v1` | `tr-nemotron-free` → `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | — |
| `runcomputer` | `https://api.runcomputer.id/v1` | *(none)* | — |
| `agent router` | `https://agentrouter.org/v1` | `deepseek agent router` → `deepseek-v4.1-flash` | — |
| `llmtr 1m-c but rate limit offen cause by provider servers` | `https://llmtr.com/v1` | `nemo ultra coding llmtr` → `nvidia/nemotron-3-ultra-550b-a55b`; `nemo super coding llmtr` → `nvidia/nemotron-3.5-super-vl-free` | `1m-c`; operator note says rate limit often caused by provider servers |
| `kudo 128k-c` | `https://api.kado.so/v1` | `deepsick web` → `kado`; `deepsick coding light` → `kado-overflow` | `128k-c` |
| `pirouter` | `https://api.pirouter.ai/v1` | `openai/gpt-6.2-sol-free`; `openai/gpt-6.3-astra-free` | — |
| `apinex` | `https://api.apinex.bond/v1` | `glm apinex` → `free/glm-5.3-flash`; `g flash apinex` → `free/gemini-3.8-flash`; `luna apinex` → `free/gpt-6-luna`; `kimi apinex` → `free/kimi-k3`; `mini apinex` → `free/minimax-m3`; `muse apinex` → `free/muse-spark-1.3`; `qwen apinex` → `free/qwen-3.8-max` | — |
| `anyapi` | `https://api.anyapi.ai/v1` | `google/gemma-4-26b-a4b-it:free`; `nvidia/nemotron-3-ultra-550b-a55b:free` | — |
| `koskon 12rpm` | `https://api.koskon.online/v1` | `gemma 4 koskon` → `gemma-4-31b-it:free`; `coder flash koskon` → `koskon-coder-flash`; `nemo 3 ulrta koskon` → `nemotron-3-ultra-550b-a55b:free`; `semo super koskon` → `nemotron-3.5-super-vl:free`; `nemo light koskon` → `nemotron-3.5-lightning:free` | `12rpm` |
| `wowrouter 1000rmp` | `https://api.wowrouter.org/v1` | `moonshotai/kimi-k3.1-pro:free`; `openrouter/free`; `meta/muse-ember-1.1:free`; `nvidia/nemotron-3-ultra-550b-a55b:free`; `z-ai/glm-latest:free` | `1000rmp` (as supplied; spelling retained) |
| `credit finished fmodelin ✅ 2M-tokens-per-month 30rpm` | `https://freemodel.in/v1` | `claude haiku 5.5 fmodelin` → `claude-haiku-5.5`; `astra 6.2 fmodelin` → `gpt-6.2-astra`; `glm fmodelin 1m-c` → `glm-5.3-flash`; `grok 4.7 fmodelin` → `grok-4.7` | `credit finished`, `2M-tokens-per-month`, `30rpm` |
| `electronhub ✅ 5rpm` | `https://api.electronhub.ai/v1` | `gpt-5.6-luna:free`; `gpt-6-luna:free`; `gpt-oss-120b:free`; `gemini-3.5-flash-lite:free`; `minimax-m3.1-flash:free`; `qwen3-coder-30-a3b-instruct:free`; `qwen3.8-27b:free`; `hermes-4-70b:free`; `glm-5.3-flash:free`; `mimo-v2.6-flash:free` | `5rpm` |
| `megaseek 10rpm` | `https://api.megaseek.dev/v1` | `deepseek-v4.1-flash` | `10rpm` |
| `bazaarlink 20rpm` | `https://api.bazaarlink.ai/v1` | `stealth/glyph-cluster:free` | `20rpm` |

### 3.3 Enablement unresolved (`disabled: null`)

| Provider name (as supplied) | Base URL | Configured models / local alias → configured model ID | Operator note (unverified) |
|---|---|---|---|
| `agent-router` | `https://agentrouter.org/v1` | `tr-deepseek-free agent-router` → `deepseek-v4.1-flash` | `disabled` is null |
| `gpt xi` | `https://api.xingchiapi.com` | `sol xi` → `gpt-6.1-sol`; `astra xi` → `gpt-6.3-astra` | `disabled` is null |
| `gemini ✅` | `https://api.xingchiapi.com` | `astra xi` → `gpt-6.3-astra`; `g flash lite 15 rpm` → `gemini-3.1-flash-lite`; `g 4 hydrogen 5 rpm` → `gemini-4-hydrogen`; `g 3.6 flash 5 rpm` → `gemini-3.6-flash`; `g 3.8 flash 5 rpm` → `gemini-3.8-flash` | `disabled` is null; per-model RPM notes appear in aliases |

## 4. Inventory observations requiring resolution

These are data-quality observations, not conclusions about provider service behavior:

1. `agent router` and `agent-router` use the same configured base URL (`https://agentrouter.org/v1`) but have separate local names and mappings. Confirm whether they are separate credentials/accounts, aliases to one account, or duplicate definitions before assigning separate resource pools.
2. `gpt xi` and `gemini ✅` use the same configured base URL (`https://api.xingchiapi.com`) and both contain `astra xi` → `gpt-6.3-astra`. Do not count the duplicate mapping as independent capacity or independent provider evidence without resolving the underlying account and route identity.
3. `gemma-4-26b-a4b-it:free` appears under both `anyapi` and `vaaya`; the same model family may also have different configured identities elsewhere. Treat each Provider/Route association separately until identity and serving equivalence are established.
4. `nvidia/nemotron-3-ultra-550b-a55b` appears across multiple providers. Its Model identity does not make those Routes equivalent.
5. `runcomputer` has no models configured and is disabled; it is inventory-only and not a scoring candidate.
6. `freemodel.in` is explicitly annotated `credit finished`; it is disabled in the supplied config. The note is retained as operator context, not independently verified billing evidence.
7. Several provider labels contain limits or context claims. These must be resolved into separately sourced facts: documented limits, operator allocations, observed limits, reset semantics, concurrency, shared-pool scope, and unknowns.
8. The exact `gpt xi` and `gemini` endpoint ownership and auth/account relationship are not established by this extract alone.

## 5. Scoring readiness using Contract v1.0

This snapshot is sufficient to create an initial **configured inventory**, but it is not sufficient to assign quality scores or qualification tiers.

For every model-provider association, the following remain separate and must be populated from authorized existing evidence:

- Exact upstream model identity and revision.
- Provider/account identity and authoritative documentation.
- Exact Route identity, adapter/protocol and configuration fingerprint.
- Context and output limits, including documented vs configured vs verified values.
- Tool-call and structured-output behavior.
- `ONE_SHOT`, `AGENTIC`, and `HYBRID` suitability evidence.
- Task category/subtype, complexity and risk scope.
- Comparable acceptance outcomes and independent scenario counts.
- Graded quality dimensions under the frozen task-specific rubrics.
- Critical failure and reliability evidence.
- Latency and resource measurements with comparable units.
- Evidence provenance, applicability, sufficiency and confidence.

Until those inputs are assessed, the correct default is `NOT_ASSESSED` or `INDETERMINATE`, not zero and not a fabricated ranking. `disabled: false` is a configuration state, not evidence of quality or permission to dispatch.

## 6. Relationship to Scoring Contract v1.0

This inventory snapshot is subordinate to:

`Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md`

The Scoring Contract's architecture, taxonomy, hierarchical qualification sequence, statistical methods, three paired comparison endpoints, quality-equivalence conditions, operational optimization constraints, four derived matrices, and preference semantics remain unchanged.

This snapshot does not amend the frozen contract, change numerical parameters, approve a new scoring formula, authorize live Provider calls, consume quota, change Main Model assignment, or enable disabled Providers.

## 7. Provenance and change control

- Snapshot date: 2026-12-27.
- Source: user-supplied local CLIProxyAPI extraction output in the conversation.
- No provider credentials or secret values were included.
- Any later configuration change should create a new dated snapshot rather than silently editing this historical intake record.
- Scoring results must reference a specific inventory snapshot, evidence snapshot and policy version.
