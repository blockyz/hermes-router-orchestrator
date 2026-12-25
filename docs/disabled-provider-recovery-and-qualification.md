# Disabled Provider Recovery & Temporary Qualification

**Date:** 2026-12-25 (12:50–13:10 local)
**Scope:** Every configured provider in `D:\cliproxy\config.yaml` (CLIProxyAPI v8.1.18, `127.0.0.1:8317`, config-version 8), including all gateway-disabled providers.
**Method:** Static inspection of the live config, live gateway catalog (`GET /v1/models`, local only — no upstream/provider requests made), gateway logs (`auths/logs/main.log`, error logs — response sections only), the Hermes routing registry (`E:\hermes\skills\model-routing-policy\registry.json`), the Hermes config (`E:\hermes\config.yaml`, read-only), and OAuth auth-file state flags (non-secret fields only).
**Constraints honored:** No live provider requests, no quota probes, no inference, no edits to `D:\cliproxy\config.yaml`, no credential values reproduced in this document, no changes to Hermes Desktop active-model configuration.

## Evidence legend

- **[V] Verified** — observed directly in this session (catalog query, log line, file read, config read).
- **[U] User-reported** — from config labels, registry notes, or memory; not independently verified.
- **[H] Hypothesis** — reasoned; needs the qualification experiments to confirm.

---

## 1. Provider inventory & classification

### 1.1 Gateway-disabled providers (`disabled: true`, 14 total)

| # | Config name | base-url | Exposed models (alias → upstream name) | Key state | Primary classification | Secondary labels |
|---|-------------|----------|----------------------------------------|-----------|------------------------|------------------|
| 1 | `koskon 12rpm` | api.koskon.online/v1 | gemma 4 koskon → gemma-4-31b-it:free; **coder flash koskon → koskon-coder-flash**; **nemo 3 ulrta koskon → nemotron-3-ultra-550b-a55b:free**; semo super koskon → nemotron-3.5-super-vl:free; nemo light koskon → nemotron-3.5-lightning:free | present, value unverified | **DISABLED_BUT_POTENTIALLY_VIABLE → READY_FOR_TEMPORARY_QUALIFICATION (rank 1)** | CREDENTIAL_STATE_UNKNOWN |
| 2 | `wowrouter 1000rmp` | api.wowrouter.org/v1 | moonshotai/kimi-k3.1-pro:free; openrouter/free; meta/muse-ember-1.1:free; nvidia/nemotron-3-ultra-550b-a55b:free; z-ai/glm-latest:free | present | **DISABLED_BUT_POTENTIALLY_VIABLE → READY (rank 2, 3-model subset)** | MODEL_IDENTIFIER_UNVERIFIED (kimi, glm-latest) |
| 3 | `fmodelin` (freemodel.in) | freemodel.in/v1 | claude haiku 5.5 fmodelin 1m-c → claude-haiku-5.5; astra 6.2 fmodelin → gpt-6.2-astra; glm fmodelin 1m-c → glm-5.3-flash; grok 4.7 fmodelin → grok-4.7 | present | **DISABLED_WITH_KNOWN_BLOCKER** [U: "credit finished", 2M tokens/month, 30rpm] | CREDENTIAL_STATE_UNKNOWN (credit state stale, unverified) |
| 4 | `apinex` | api.apinex.bond/v1 | glm apinex → free/glm-5.3-flash; g flash apinex → free/gemini-3.8-flash; luna apinex → free/gpt-6-luna; kimi apinex → free/kimi-k3; mini apinex → free/minimax-m3; muse apinex → free/muse-spark-1.3; qwen apinex → free/qwen-3.8-max | present | **DISABLED_BUT_POTENTIALLY_VIABLE → READY (rank 3, 3-model subset)** | MODEL_IDENTIFIER_UNVERIFIED (all — no prior evidence), ENDPOINT_UNVERIFIED |
| 5 | `electronhub ✅ 5rpm` | api.electronhub.ai/v1 | 10 raw IDs incl. gpt-6-luna:free, gpt-oss-120b:free, qwen3-coder-30-a3b-instruct:free, minimax-m3.1-flash:free, hermes-4-70b:free, google/gemma-4-26b-a4b-it:free | present | **DISABLED_BUT_POTENTIALLY_VIABLE (rank 4, conditional)** | ENDPOINT_UNVERIFIED, duplicate model IDs (see §3.3) |
| 6 | `agent router` | agentrouter.org/v1 (+codex CLI user-agent headers) | deepseek agent router → deepseek-v4.1-flash | present | **DISABLED_BUT_POTENTIALLY_VIABLE (deprioritized)** | overlaps enabled provider `vaaya` model "deep vaaya" (deepseek/deepseek-v4.1-flash:free) [V: both in catalog/config] |
| 7 | `megaseek 10rpm` | api.megaseek.dev/v1 | deepseek-v4.1-flash | present | **DISABLED_BUT_POTENTIALLY_VIABLE (deprioritized)** | same deepseek-v4.1-flash overlap as #6 |
| 8 | `llmtr …` | llmtr.com/v1 | nemo ultra coding llmtr → nvidia/nemotron-3-ultra-550b-a55b; nemo super coding llmtr → nvidia/nemotron-3.5-super-vl-free | present | **DISABLED_BUT_POTENTIALLY_VIABLE (rank 5, conditional)** | MODEL_IDENTIFIER_UNVERIFIED (nemo-ultra entry lacks the `:free` suffix used by every other route — [V: config diff]; possible paid/non-free upstream), known flaky [U: config label "rate limit offen cause by provider servers"] |
| 9 | `kudo 128k-c` (api.kado.so) | api.kado.so/v1 | deepsick web → kado; deepsick coding light → kado-overflow | present | **DISABLED_BUT_POTENTIALLY_VIABLE (rank 5, conditional)** | MODEL_IDENTIFIER_UNVERIFIED (upstream names "kado"/"kado-overflow" undocumented), config dependency: global `requests.payload.override` injects `safety_identifier` for these model names (§3.1) |
| 10 | `tokenrouter` | api.tokenrouter.com/v1 | tr-nemotron-free → nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free | present | **DISABLED_BUT_POTENTIALLY_VIABLE (rank 6, optional)** | low model value [H: 30B nano omni], CREDENTIAL_STATE_UNKNOWN; repairs a stale Hermes static-model reference ("tr-nemotron-free" [V: E:\hermes\config.yaml line 43, absent from live catalog]) |
| 11 | `anyapi` | api.anyapi.ai/v1 | google/gemma-4-26b-a4b-it:free; nvidia/nemotron-3-ultra-550b-a55b:free | present | **DISABLED_BUT_POTENTIALLY_VIABLE (rank 6, prefix-only)** | duplicate model IDs with enabled `vaaya` (gemma) and disabled `wowrouter` (nemo ultra) — enable only with `prefix` isolation |
| 12 | `bazaarlink 20rpm` | api.bazaarlink.ai/v1 | stealth/glyph-cluster:free | present | **OBSOLETE_OR_UNSUPPORTED (no evidence of distinctness) → NOT recommended** | [V: identical raw ID already exposed live via enabled `xkiro`; zero marginal value while xkiro is enabled]; MODEL_IDENTIFIER_UNVERIFIED |
| 13 | `runcomputer` | api.runcomputer.id/v1 | **(no models configured)** | present (rc_live…) | **CONFIGURATION_INCOMPLETE** | cannot be qualified as-is; enabling would add no catalog entries and could trigger upstream model-list fetch [H] |
| 14 | `pirouter` | api.pirouter.ai/v1 | openai/gpt-6.2-sol-free; openai/gpt-6.3-astra-free | present | **DISABLED_WITH_KNOWN_BLOCKER — PERMANENT (user-retired 2026-12-17)** | registry `removed: true, retirement_reason: user_removed_poor_coding_performance` [V: registry.json]; standing policy: do not reintroduce |

**Credential status:** all 14 disabled providers have API-key values present in the config — **no missing credentials**. Validity/expiration of those keys is unknown for all 14 (CREDENTIAL_STATE_UNKNOWN applies to every disabled provider; first request of each batch settles it, and per mission constraints that request is made by the user, not by this audit).

### 1.2 Gateway-enabled providers (for reference; not activation targets)

20 openai-compatibility entries enabled [V: config read]: oxygen, aether, uno, see lion (sealion), agens, vaaya, orc, merkium, cohere, negaia, aihubmix, requesty, inferway, nararouter, opentyphoon, malibu, beatapi, xkiro, cheapllm, pollinations. Plus protocol providers: codex section (agent-router, gpt xi, astra xi), claude section (xi), gemini (1 entry), and 3 OAuth providers via `auths/`.

Notable enabled-but-blocked findings [V: today's error logs]:
- **astra xi** (codex protocol, api.xingchiapi.com): `auth_unavailable … last upstream error: billing_service_error` at 2026-12-25 11:51 → upstream billing/credit exhausted. Classification: **DISABLED_WITH_KNOWN_BLOCKER at upstream level** despite `disabled: false`.
- **sealion documenting chat** (27B): `auth_unavailable … stream error: INTERNAL_ERROR` at 00:54 (sealion coding is unaffected; 200s throughout the day [V: main.log]).
- **gpt xi** and **agent-router** (codex section): models suppressed — both carry `excluded-models: ["*"]`, and neither "sol xi" nor "tr-deepseek-free agent-router" appears in the live catalog [V: catalog diff]. The 12:32:06 hot-reload log shows `codex[2].excluded-models: updated (1 -> 0 entries)` — i.e., the user removed the suppression from **astra xi** only today.
- **claude "xi"**: also `excluded-models: ["*"]` → no claude model live [V: catalog].
- **OAuth state** [V: auth-file non-secret fields]: codex-free `disabled:false`, expiry 2027-01-01 (≈1 week); copilot `disabled:false`, **token expires 2026-12-25T23:29:47Z (tonight)**; xai `disabled:false`, **token expires 2026-12-25T14:49:06Z (≈5 h)**, `expires_in: 21600`. Hermes routing policy disables codex/xai/copilot models by user choice (reserved/excluded quotas) — registry `usage_mode: disabled`; these are *routing-disabled*, not gateway-disabled.

### 1.3 Registry-level disabled models of enabled providers (context only)

Registry `usage_mode: disabled` for codex-oauth (13), xai-oauth (12), gemini-oauth (4), orc, agens, merkium, aether, freeai, copilot-oauth [V: registry.json] — these reflect Hermes routing choices, not gateway availability. Their gateway entries remain enabled and their models are live in the catalog. No action in this mission except the token-expiry note in §1.2.

---

## 2. Verified facts vs hypotheses

### Verified in this session [V]
1. Gateway is live: `/v1/models` → HTTP 200, **79 models exposed** (queried 12:53 local; local gateway call, no upstream traffic).
2. **Hot-reload is active**: main.log 12:32:06 — "config changes detected … config successfully reloaded, triggering client reload". Flipping `disabled` flags is applied without process restart.
3. All 5 koskon alias names and all 5 wowrouter raw IDs are **absent** from the live catalog; all 14 disabled providers' models absent except where duplicated by enabled providers (`stealth/glyph-cluster:free` via xkiro; `google/gemma-4-26b-a4b-it:free` via vaaya).
4. `D:\cliproxy\config.yaml` mtime 12:32 today (user edit, matched by reload log); koskon entry is `disabled: true`.
5. **Three of four Hermes agentic routes are broken at gateway level**: `E:\hermes\config.yaml` model_map options `fast-code` (coder flash koskon), `deep-debug`/`deep-reasoning` (nemo 3 ulrta koskon) route through the gateway to models that do not exist while koskon is disabled. The registry lists all 5 koskon models as `usage_mode: "active"`, so hook/registry validation passes — the failure surfaces only at the LLM call.
6. `E:\hermes\config.yaml` declares pre_tool_call hook `python E:\hermes\router\hooks\pre_tool_call_enforce.py` (`fail_closed: true`, matchers delegate_task/ask_model_once); **`E:\hermes\router` (and therefore the hook script) does not exist on disk** [V: `E:\hermes\router` directory absent]. Consequence [H]: delegate_task/ask_model_once calls that execute the hook fail-closed until the script is restored or the hook entry removed. (Separate defect from the mission; reported, not fixed — Hermes config is not editable here by me.)
7. Registry benchmark evidence (2026-12-17, pre-existing): coder flash koskon 7/7 coding in 2.7 s, tool-calling **verified**; nemo 3 ultra koskon 7/7 coding, 2/2 debugging, 4/4 review, tool-calling **verified**; wowrouter nemo-ultra 7/7 in 5.7 s (same upstream model, faster than koskon route); wowrouter muse-ember 7/7 in 18.9 s; openrouter/free smoke OK ×3; wowrouter kimi-k3.1-pro & glm-latest → **empty responses** (reasoning-token exhaustion; known fix: larger max_tokens per model-routing-policy skill).
8. Error semantics observed today: 401/402/429/500 classes exist; gateway wraps upstream failures as `internal_server_error` with `auth_unavailable: … last upstream error: <X>` (billing, stream INTERNAL_ERROR, …).
9. OAuth file state flags (§1.2). No disabled provider lacks a key value.
10. `config.example.yaml` documents: `disabled` (per provider), `prefix` (force `prefix/model` targeting), per-key `weight`, per-provider `request-retry: 0`, `excluded-models` semantics.

### Hypotheses to test [H]
- H1: koskon key is still valid; shared pool holds 12 RPM / 400 k tokens/day (registry says `quota_scope_verified: false` — 400 k/day is a dashboard claim, not verified).
- H2: wowrouter's "1000rpm" label is a per-key free-tier cap with unknown daily token limit; expect 429s at unknown thresholds.
- H3: fmodelin credits: "credit finished" label is stale — credits may have reset (2M tokens/month claim).
- H4: apinex `free/…` models share one daily quota per key (7 models, one key).
- H5: llmtr's `nvidia/nemotron-3-ultra-550b-a55b` (no `:free`) resolves to the same upstream family but through a possibly paid/non-free path — unknown.
- H6: electronhub's `qwen3-coder-30-a3b-instruct:free` is the only genuinely new coding model in its list; the rest duplicate enabled providers.
- H7: gateway treats duplicate raw model IDs across enabled providers as multiple backends (round-robin/failover) — undocumented; untested; therefore prefix isolation is used for any batch that would create a duplicate.
- H8: gemini-oauth 3.6/3.8 "5 rpm" models remain ~85–100 s latency (phase1d evidence); not a target, noted for context.

---

## 3. Configuration dependencies, conflicts, side effects

### 3.1 Global payload overrides (kado)
`requests.payload.override` (config lines 13–19) targets model names `kado`/`kado-overflow` with `safety_identifier: "sim_user_59448cbc"`. While kudo is disabled this rule is inert. Enabling kudo **activates** the override globally for any client (incl. Hermes) calling those model names. Other override rule (gpt-6-sol/gpt-6-luna/gpt-6.1-terra `reasoning_effort: "none"`) affects codex/luna models regardless of this mission. *Decision needed: keep override or scope it before kudo test.*

### 3.2 Hermes-side references that break or heal with gateway state
- **Broken now [V]:** model_map `fast-code`, `deep-debug`, `deep-reasoning` → koskon models (absent from catalog). Re-enabling koskon (Batch 0) repairs all three without any Hermes change.
- **Stale static list [V]:** `E:\hermes\config.yaml` `providers.cli-proxy.models` contains `tr-nemotron-free` (needs tokenrouter), `gpt6.2-sol`, `gpt6.2-astra`, `luna 6`, `copilot/fusion-standard` etc. — several names match no live catalog entry. After any batch: run `sync_models.py` + refresh desktop model discovery.
- **Hook script missing [V]:** §2.6 — independent defect; note it does not affect the gateway but does affect delegation tooling.
- **Registry drift:** koskon & wowrouter-nemo entries say `usage_mode: "active"` while the gateway has them off; `sync_models.py` reconciles from the live catalog, so a batch end-state (enable/rollback) must be followed by a sync to keep registry truth consistent.

### 3.3 Duplicate-model conflicts (raw IDs, enabled-vs-disabled)
| Raw model ID | Enabled provider (live) | Disabled providers that would duplicate |
|---|---|---|
| `google/gemma-4-26b-a4b-it:free` | vaaya [V: live catalog] | anyapi, electronhub |
| `stealth/glyph-cluster:free` | xkiro [V: live catalog] | bazaarlink |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | (none live) | anyapi, wowrouter (both disabled — cross-duplication only if both enabled) |
Existing alias collision (live, pre-existing): `luna 6 oAuth` maps **both** codex `gpt-6-luna` and copilot `copilot/gpt-6-luna-decisions` [V: config lines 46–52] — one catalog entry, backend choice [H]. Flag for separate cleanup.
**Mitigation used in this plan:** batches that introduce duplicates run with `prefix:` isolation; duplicate-free batches (koskon, wowrouter, fmodelin, apinex) run without prefix so catalog names stay stable.

### 3.4 Quota/cost constraints (verified vs user-reported)
| Provider | Claimed limit | Source |
|---|---|---|
| koskon | 12 RPM shared credential; 400 k tokens/day UTC | [U] dashboard, `quota_scope_verified: false`; 429s observed during 2026-12-17 benchmark [V: registry benchmark field] |
| wowrouter | "1000rmp" | [U] config label |
| uno | 1 RPM/model (strict) | [V] registry + verified usage; not a target |
| fmodelin | 30 rpm, 2M tokens/month, "credit finished" | [U] config label |
| electronhub | "5rpm" | [U] config label |
| megaseek / bazaarlink | "10rpm" / "20rpm" | [U] config labels |
| sealion | 10 RPM | [U label] + [V: main-model in use all day at low RPM without 429s] |
No provider is paid/billed locally; cost constraint is quota burn + upstream instability, not money. |

### 3.5 Side effects of hot-reload
Any provider flip is visible to **every** local client of `127.0.0.1:8317` (Hermes Desktop, any script holding the gateway key). Batch windows should be short; catalog re-listing by desktop discovery is user-initiated.

---

## 4. Ranked activation shortlist (smallest high-potential set)

| Rank | Batch | Provider | Models in scope | Why now | Gate |
|------|-------|----------|-----------------|---------|-----|
| **1** | B0 | **koskon** (repair, no prefix) | coder flash, nemo 3 ultra, nemo light, semo super, gemma 4 | Repairs 3 live Hermes agentic routes [V: §2.5]; strongest benchmark evidence (7/7 + verified tool-calling); fast (2.7 s coding) | key validity (first smoke) |
| **2** | B1 | **wowrouter** (subset) | nvidia/nemotron-3-ultra-550b-a55b:free; meta/muse-ember-1.1:free; openrouter/free | Independent second path to the same 550B model as the deep-debug route [V: registry] + best high-volume coding model (muse-ember 7/7); openrouter/free = dynamic fallback [V: smoke ×3] | none (key present) |
| **3** | B2 | **fmodelin** (conditional) | claude-haiku-5.5 first, then gpt-6.2-astra | Only haiku-class model in the whole pool [V: catalog]; 1M-c claim | **credit check first** (H3): if credit still dead, keep disabled and relabel |
| **4** | B3 | **apinex** (subset) | glm apinex, kimi apinex, qwen apinex | Zero-evidence breadth play; 7 free models, one key; highest-coding-relevance 3 | connectivity unknown → full classification protocol |
| 5 | B4 (optional) | electronhub (prefix) / llmtr / tokenrouter / anyapi (prefix) / kudo | qwen3-coder-30-a3b-instruct:free only; llmtr nemo-ultra (verify `:free` variant); tr-nemotron-free; —; kado | Marginal value only; run after B0–B3 and only if the user wants breadth | H5/H6; §3.1 kado override decision |
| — | Excluded | pirouter, bazaarlink, runcomputer | — | Pirouter: permanent user-retirement policy [V]. Bazaarlink: zero marginal value (xkiro duplicate) [V]. Runcomputer: config incomplete [V]. | — |
| — | Deprioritized | agent router, megaseek | deepseek-v4.1-flash | Duplication of enabled "deep vaaya" [V]; revisit only if deep vaaya proves weak | — |

**Execution order rule:** one batch at a time; each batch ends with catalog diff + registry sync + decision record (keep / rollback). Never run two batches concurrently.

---

## 5. Reversible procedures, test plans, cleanup

Common pre-step per batch (user-executed; nothing here modifies the live config):
0. `cp D:\cliproxy\config.yaml D:\cliproxy\config.yaml.bak-<YYYYMMDD-HHMM>` (timestamped backup).
1. Apply the batch's snippet (file: `docs/qualification-snippets.yaml`, same repo) to the matching entry — a one-word flip plus any noted additions.
2. Save; confirm `main.log` line "config successfully reloaded" within seconds (hot-reload [V: §2.2]). If a new provider does not appear in catalog, fall back to a gateway restart (last resort; brief interruption of all in-flight sessions).
3. Verify: `GET /v1/models` delta vs. the 79-model baseline (count + exact names listed per batch below).
4. Run the batch test plan (§5.x). All requests go through the gateway with the normal Hermes key — **user-executed** per mission constraints (no provider requests from this audit).
5. Record results in registry notes / routing ledger (status, latency, usage block, error class).
6. Decide: keep enabled (promote registry `usage_mode` as earned) or rollback.
7. Rollback = flip `disabled: true` back, save, confirm reload + catalog −N, re-run `sync_models.py`.

### B0 — koskon (repair batch)
- **Change:** `disabled: false` on the koskon entry only. No prefix (catalog names must remain `coder flash koskon`, `nemo 3 ulrta koskon`, … for model_map).
- **Expected catalog delta:** +5 (gemma 4 koskon, coder flash koskon, nemo 3 ulrta koskon, semo super koskon, nemo light koskon).
- **Test plan (~9 requests, serial, ≤12 RPM shared pool):**
  1. Connectivity: 1 smoke per model (5 reqs) — expect non-empty `content`; record HTTP class, latency, `usage` block.
  2. Structured responses: ask for strict-JSON output (coder flash, nemo 3 ultra) — check parseability.
  3. Tool calling: 2-tool probe on coder flash + nemo 3 ultra (2 reqs) — confirms the model_map route claims [V-registered, re-verify live].
  4. Coding quality: 2 problems from the existing 7/7 coding suite via the repo benchmark harness.
  5. Error semantics: 1 deliberate over-context or 429-observation request; classify per adapter mapping (401→REJECTED/PROVIDER, 402/403→QUOTA, 429→FAILED/QUOTA+Retry-After, 5xx→PROVIDER).
  - Budget: ≈9–12 k tokens typical + reasoning overhead; well under the [U] 400 k/day. Watch for [V-prior] infrastructure-429 (gemma 4 was the 429 model on 2026-12-17).
- **Risks:** shared-credential contention (only koskon traffic — safe); 429s at 12 RPM [U]; daily token cap unknown precision [U].
- **Cleanup:** flip back; catalog −5; `sync_models.py`; model_map routes re-broken (acceptable; document the decision).

### B1 — wowrouter (3-model subset)
- **Change:** `disabled: false` on wowrouter entry. No prefix (its raw IDs don't collide with any live ID [V: catalog diff]).
- **Catalog delta:** +5 possible; qualify only: `nvidia/nemotron-3-ultra-550b-a55b:free`, `meta/muse-ember-1.1:free`, `openrouter/free`.
- **Test plan (~7 reqs):** smoke ×3; tool probe on muse-ember; 2 coding suite problems on nemo-ultra; 1 openrouter/free smoke ×2 (attribution unknown — log `actual` model if reported). Optionally later: kimi-k3.1-pro / glm-latest with `max_tokens ≥ 4000` to clear the known reasoning-token exhaustion [V: registry + skill note] — only after core 7 pass.
- **Risks:** unknown daily cap behind "1000rpm" [U]; openrouter/free non-deterministic model [V: registry].
- **Cleanup:** flip back; catalog −5; sync.

### B2 — fmodelin (credit-gated)
- **Gate:** user checks freemodel.in dashboard/credits first (no request from this audit). If credit is dead → keep disabled, update config label with date, skip.
- **Change if active:** `disabled: false`. No prefix (4 alias names unique).
- **Catalog delta:** +4 (claude haiku 5.5 fmodelin 1m-c, astra 6.2 fmodelin, glm fmodelin 1m-c, grok 4.7 fmodelin).
- **Test plan (~4 reqs):** haiku-5.5 smoke + tool probe; haiku-5.5 on 1 coding suite problem; gpt-6.2-astra smoke; glm-5.3-flash (skip if apinex already covered GLM). 30 rpm [U] — trivial.
- **Risks:** quota unknown within 2M/month pool [U]; haiku-5.5 may be the single highest-value model discovered — if it passes, promote to one-shot/second-opinion tier and document.
- **Cleanup:** flip back; sync.

### B3 — apinex (3-model subset)
- **Change:** `disabled: false`. Aliases are unique (… apinex). No prefix.
- **Catalog delta:** +7 (qualify 3: glm apinex, kimi apinex, qwen apinex).
- **Test plan (~6–8 reqs):** full first-contact classification per model — connectivity, structured JSON, tool probe, 1 coding problem, error semantics; serial pacing (shared-key daily cap unknown [H4]).
- **Risks:** zero prior evidence [V: no registry entries]; free tiers may have low RPD; key age unknown.
- **Cleanup:** flip back; sync.

### B4 — optional breadth (electronhub / llmtr / tokenrouter / anyapi / kudo)
- electronhub: **prefix-isolate** (`prefix: eh`) to avoid the live `google/gemma-4-26b-a4b-it:free` duplicate [V: §3.3]; qualify only `qwen3-coder-30-a3b-instruct:free` (H6) via `eh/qwen3-coder-30-a3b-instruct:free`.
- llmtr: verify which upstream the non-`:free` nemo-ultra name hits (H5) — one smoke with full usage block; known server-side flakiness [U] → retry-free, single attempt.
- tokenrouter: optional; repairs the stale Hermes reference; 1 smoke.
- anyapi: prefix-only (duplicates live vaaya gemma-4-26b [V]).
- kudo: requires §3.1 decision on the `safety_identifier` override first; upstream model identities unverified.
- Excluded everywhere: pirouter (policy), bazaarlink (duplicate), runcomputer (incomplete).

---

## 6. Cleanup & rollback (global)

- Per-batch rollback is a single flag flip + save (hot-reload [V]) + catalog re-verification; backup file from step 0 exists for every batch.
- After the whole campaign: re-run `sync_models.py` (registry ↔ live catalog reconciliation), refresh Hermes desktop model discovery, and update this document's decision log (keep/rollback per batch with evidence links).
- Restore pre-campaign state exactly: all 14 flags back to `true`, no prefixes added, overrides untouched, `D:\cliproxy\config.yaml` mtime diff = flag flips only.
- Standing notes (independent of batches): copilot token expires tonight 23:29Z and xai token ~14:49Z [V: auth files] — re-auth flows will be needed regardless of this campaign; astra xi is billing-blocked upstream [V]; the missing hook script (§2.6) is a separate tracked defect.

## 7. Open decisions for the user
1. Confirm batch order B0→B1→B2→B3 (or any subset) and who executes the gateway requests (user manually, or an authorized follow-up mission).
2. B2 credit check (fmodelin) — dashboard access needed before that batch.
3. kudo override policy (§3.1) if B4 ever includes kado.
4. `luna 6 oAuth` alias collision cleanup (codex vs copilot) — pre-existing, separate.
5. Koskon end-state if B0 passes: promote `fast-code/deep-debug/deep-reasoning` routes to permanent agentic status (registry + model_map are already in place — only the gateway flag stands between them and working routes).
