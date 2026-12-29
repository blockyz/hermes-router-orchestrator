# Initial static documentary assessment — 2026-12-30

## Owner decision and phase boundary

The owner authorizes initial assessment from supplied documentation without provider tests. Accept supplied claims as documentary assumptions, not measured account entitlement. Keep the list and scores frozen after ordinary requests: retain execution reports only. Reassessment is explicit and on demand, never per-request learning or automatic promotion. No inference tests or model-list API requests were made for this assessment.

## Scores and ordering

All 27 supplied providers are retained, including incomplete entries. The numeric score below measures **documentation coverage only**, not model quality: 20 points each for a supplied numeric rate, supplied quota statement, numeric context bound, model list, and tool documentation. Missing fields remain explicit; no invented quality score, statistical reliability or model-specific capability is substituted. Provider-level limits cannot establish coding/debugging/coordinator quality. The existing v1.0 quality rubric remains unchanged. This scoped score/list is separate from Scheduler ranking and activation.

|Provider|Coverage /100|Documentary rate screen|Published/supplied RPM|Models|
|---|---:|---|---|---|
|AIHubMix|80|DOCUMENTED_RATE_CANDIDATE|5 (per model)|41-44 free models (with -free suffix)|
|Agnes AI|80|DOCUMENTED_RATE_CANDIDATE|30 (dynamic based on server capacity)|4 models (e.g., Agnes-3)|
|BazaarLink|80|DOCUMENTED_RATE_CANDIDATE|10 (without top-up), 20 (with top-up)|5 free models (Qwen, DeepSeek, Nemotron)|
|Cohere|80|DOCUMENTED_RATE_CANDIDATE|20 (per model)|Command A+, Command A, Embed, Rerank|
|MegaSeek|80|DOCUMENTED_RATE_CANDIDATE|10|deepseek-v4.1-flash, Qwen4 35B A3B|
|Merkium|80|DOCUMENTED_RATE_CANDIDATE|30|Ganymede, MiniMax, etc.|
|NaraRouter|80|DOCUMENTED_RATE_CANDIDATE|30|Hermes, Mistral, Grok, Agnes, Claude-compatible|
|OpenTyphoon|80|DOCUMENTED_RATE_CANDIDATE|15 - 200 (varies by model)|Typhoon 2, Typhoon 2.1|
|OrcaRouter|80|DOCUMENTED_RATE_CANDIDATE|50 (Hacker tier)|200+ models (with free suffix)|
|Requesty|80|DOCUMENTED_RATE_CANDIDATE|20|~12 free open-source LLMs|
|Sea-Lion|80|DOCUMENTED_RATE_CANDIDATE|1,000|SEA-LION v5, Qwen-SEA-LION-OCR-4B|
|UnoRouter|80|BELOW_MINIMUM|~1 (per model, per user)|14 models (e.g., deepseek-v4-flash:free)|
|Vaaya|80|DOCUMENTED_RATE_CANDIDATE|30|6 models (DeepSeek, GPT-OSS)|
|APInex|60|RATE_UNRESOLVED|Variable (high)|23+ free models|
|AetherComputee|60|DOCUMENTED_RATE_CANDIDATE|5|5 models (GLM, Claude Fable, DeepSeek V4.1 Flash)|
|AnyAPI|60|RATE_UNRESOLVED|~20|400+ models (free tier access requires login)|
|ElectronHub|60|DOCUMENTED_RATE_CANDIDATE|5|10 open-source models|
|FreeModel.in|60|DOCUMENTED_RATE_CANDIDATE|30|29-30 open-source models|
|Koskon|60|DOCUMENTED_RATE_CANDIDATE|12|5 models|
|NagaAI|60|DOCUMENTED_RATE_CANDIDATE|10|15+ free models|
|PiRouter|60|EXCLUDED|200 (Free Pool), 100 (specific models)|Rotating free models|
|Pollinations|60|BELOW_MINIMUM|20 (per account for zero-price models) / ~1 per 45s per IP (anonymous)|OpenAI, Claude, Gemini, Flux (via aliases)|
|WowRouter|60|DOCUMENTED_RATE_CANDIDATE|1,000 (user noted)|5 models|
|BeatAPI|40|RATE_UNRESOLVED|Per-minute rate limits apply (varies by model)|Hunyuan HY4.1 Flash, Kimi K3.2 Flash (Free tier)|
|Inferway|40|RATE_UNRESOLVED|Varies by model|Qwen series, NVFP4 (Zero Data Retention)|
|Malibu|40|RATE_UNRESOLVED|Not explicitly published|Uncensored & frontier models|
|Xkiro|40|RATE_UNRESOLVED|Standard (undocumented specific number)|6+ free-tier models|

Full quota/context strings and missing dimensions are preserved in [JSON](provider-documentary-assessment-2026-12-30.json). The rate screen is only a preliminary >=5 RPM screen, not Agentic qualification or permission. Approximate rate remains approximate. A range uses the lowest documented tier, not the most favorable tier. Context is a claimed upper bound, not task-usable input.

## Initial workload shortlist (operator preferences, not empirical quality ranking)

|Scope|Initial preference/list|Reason and constraint|
|---|---|---|
|Session Main / coordination|sol xi; preserve current session assignment|Owner reports stable work on this project; no public documentation or numeric RPM. Historical alias mapping gpt-6.1-sol is configured, not upstream identity proof. Do not replace the current Main with a fixed SeaLion default.|
|Coding/iterative specialist candidate|sealion coding|Existing project check_fix/continuation and accepted CLI delivery evidence. Supplied provider 1000 RPM and 40000 TPM do not override the configured local 10 RPM limit or establish account headroom. Effective token budget can bind before request rate.|
|Fast/light candidate|g flash lite 15 rpm|Owner preference: generally better availability, 15 RPM. Existing inventory alias maps gemini-3.1-flash-lite; no new probe. Other Gemini routes remain conditional because owner reports congestion/outages. No blanket Gemini exclusion.|
|Coding ONE_SHOT shortlist|qwen/qwen4-35b-a3b-uncensored; glm orc; oss vaaya|Existing bounded diagnostic acceptance only; no new benchmark or automatic Agentic qualification.|
|Independent-capacity documentary candidates|MegaSeek; NaraRouter; Vaaya; Koskon; Requesty; OpenTyphoon|Supplied rate/quota indications justify initial review listing, not quality superiority. Shared/account/tier limits and exact aliases still apply.|
|One-shot/slow reserve candidate|UnoRouter|Approximately1 RPM/model/user; below5 RPM Agentic floor. Do not sum model rates as independent capacity without pool evidence.|
|Held/problematic routes|Agnes; auto ORC; GLM Uno; Nemotron diagnostic|Preserve prior incorrect output,402,503 and budget-truncation reports separately. Do not rewrite initial documentary facts or promote from one sample.|
|Excluded|PiRouter; FreeAI; XAI/Grok; reserved OAuth|PiRouter/FreeAI remain permanently retired despite inclusion in supplied material; no testing/reconnection. XAI scarce and reserved OAuth remain protected. Nara listing Grok is not permission.|

## Conflicts and incomplete facts

Earlier source resolution [register](Hermes-Provider-Route-Fact-Resolution-2026-12-27.md) is preserved alongside this supplied summary: AIHubMix may require top-up and share account limits rather than independent per-model quotas; Xkiro daily allowance is plan-dependent; Orca50 RPM is tier/workspace-dependent; Requesty20 RPM was not independently corroborated; BeatAPI pre-top-up may be1 RPM. Do not silently discard either source or apply the largest number. Account state is UNKNOWN. Current active provider enablement is not changed by this file.

No supplied provider entry documents full tool-result interpretation/iterative workflow behavior. Runtime adaptation therefore needs exact mapping and applicable tool/mode facts; documentation-only initial assessment is accepted without imposing a benchmark prerequisite, but an absent capability is not invented. Existing safety, access, shared-capacity and UNKNOWN fences remain.

## Hook recovery

Found eight historical hook files under E:/hermes/backups. Latest read: phase231-identity-fix-20261218T212155Z/pre_tool_call_enforce.py, SHA256 ba9316770f67d691be8dd1ed00853cf09746fb16eda1b65b80c129c632a1e8c4. It hardcodes a removed DB location and predates strict access/grant/liveness checks; it was not restored over newer code. Current configuration now points to the canonical checkout hook, unchanged fail_closed=true and tool matchers. Approval allowlist command migrated to the same exact path. Checkpoint/rollback values: data/verification/resume-1230/hook-repair-checkpoint.json. No Desktop reload/restart.

Hook purpose: enforce access/retirement and reserved-grant checks before explicitly selected delegation/one-shot routes; it is not the Scheduler and does not protect every model API request. Default session Main was already documented exempt. Its exemption incorrectly followed a required legacy DB lookup; reproduced two failures, repaired before that lookup, kept explicit route denial,17 relevant tests passed. A real independent-review child now launched through the repaired hook. Explicit alternate routes still require trusted registry/liveness/grants.
