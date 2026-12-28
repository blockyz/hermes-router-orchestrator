[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Dated observations below are historical, not current route authority or acceptance.

# Provider Readiness Matrix

**Date:** 2026-12-24
**Registry version:** 1 (updated 2026-12-18T05:36:15Z)
**Provider endpoint:** `http://127.0.0.1:8317/v1` (CLIProxyAPI)
**Hermes provider:** `cli-proxy`
**Live model count:** 47
**Total catalog entries:** 66

## Active Models (13)

| Provider | Model ID | Route Name | Usage Mode | RPM | Concurrency | Tool Calling | Agentic | Verification | Quota Group | Rate Limit Scope |
|----------|----------|------------|------------|-----|-------------|--------------|---------|--------------|-------------|------------------|
| sealion | sealion coding | sealion coding | agentic | 10 | 4 | unverified | true | verified | sealion | model |
| uno | kimi uno | kimi uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| uno | luna uno | luna uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| uno | gemini 3.6 uno | gemini 3.6 uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| uno | 3 gemini uno | 3 gemini uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| uno | 6 gpt uno | 6 gpt uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| uno | glm uno | glm uno | oneshot | 1 | 1 | unverified | false | verified | uno-free | model |
| koskon | coder flash koskon | coder flash koskon | active | 12 | 1 | unverified | false | unverified | koskon-credential | provider |
| koskon | nemo 3 ulrta koskon | nemo 3 ulrta koskon | active | 12 | 1 | unverified | false | unverified | koskon-credential | provider |
| koskon | gemma 4 koskon | gemma 4 koskon | active | 12 | 1 | unverified | false | unverified | koskon-credential | provider |
| koskon | semo super koskon | semo super koskon | active | 12 | 1 | unverified | false | unverified | koskon-credential | provider |
| koskon | nemo light koskon | nemo light koskon | active | 12 | 1 | unverified | false | unverified | koskon-credential | provider |
| wowrouter | nvidia/nemotron-3-ultra-550b-a55b:free | nvidia/nemotron-3-ultra-550b-a55b:free | active | 1000 | unknown | unknown | false | unknown | unknown | unknown |

## Shared Quota Groups

| Quota Group | Models | Rate Limit Scope | Notes |
|-------------|--------|------------------|-------|
| sealion | sealion coding | model | Dedicated sealion credential. RPM 10, max_concurrency 4. |
| uno-free | kimi uno, luna uno, gemini 3.6 uno, 3 gemini uno, 6 gpt uno, glm uno | model | Shared free quota across all uno models. RPM 1 per model. |
| koskon-credential | coder flash koskon, nemo 3 ulrta koskon, gemma 4 koskon, semo super koskon, nemo light koskon | provider | Shared credential. RPM 12 per model. Daily token limit 400000. |
| unknown | nvidia/nemotron-3-ultra-550b-a55b:free | unknown | RPM 1000. Concurrency and quota group unknown. |

## Provider Status Summary

| Provider | Total Models | Active | Disabled | Status |
|----------|-------------|--------|----------|--------|
| sealion | 2 | 1 | 1 | ACTIVE |
| uno | 6 | 6 | 0 | ACTIVE |
| koskon | 5 | 5 | 0 | ACTIVE |
| wowrouter | 5 | 1 | 4 | ACTIVE |
| codex-oauth | 13 | 0 | 13 | DISABLED |
| xai-oauth | 12 | 0 | 12 | DISABLED |
| aether | 7 | 0 | 7 | DISABLED |
| gemini-oauth | 4 | 0 | 4 | DISABLED |
| orc | 3 | 0 | 3 | DISABLED |
| pirouter | 2 | 0 | 2 | DISABLED |
| agens | 2 | 0 | 2 | DISABLED |
| merkium | 2 | 0 | 2 | DISABLED |
| codex-xingchi | 1 | 0 | 1 | DISABLED |
| copilot-oauth | 1 | 0 | 1 | DISABLED |
| freeai | 1 | 0 | 1 | DISABLED |

## Adapter Compatibility

All active models are served through CLIProxyAPI at `http://127.0.0.1:8317/v1` using the OpenAI-compatible chat completions API. The `CLIProxyAPIAdapter` in `orchestrator/cliproxy_adapter.py` implements the `ExecutionAdapter` interface and handles:

- **Endpoint and request construction:** OpenAI-compatible `/v1/chat/completions`.
- **Model ID routing:** `model_id` from the registry is passed as the `model` field.
- **Authentication:** API key passed explicitly to the adapter, or read from the environment variable named by the adapter's `api_key_env` parameter (code default: `HERMES_PROVIDER_CLI_PROXY_API_KEY`). The live Hermes configuration stores the key under `HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY`; that name must be passed via `api_key_env` for production use. No secret values are stored in this document or logged by the adapter.
- **Timeout and cancellation:** Configurable timeout; cancellation via HTTP session close.
- **Streaming:** Supported via `stream: true` in the request.
- **Tool calling:** Tool-call data is preserved for reporting, but tool-calling capability is UNVERIFIED for all models. The supported runtime does not implement a complete tool-execution cycle (no tool registry, no schema source, no dispatch mechanism, no tool-result-to-model continuation path). A response containing `tool_calls` alone is not proof of successful tool execution; tool operations are not marked successful without actual execution and verification.
- **Usage extraction:** `usage` field from the response. ACTUAL accounting only when the provider returns a complete usage block (prompt/completion/total tokens); UNKNOWN when usage is absent or incomplete. The adapter never emits ESTIMATED usage and never converts missing usage to zero.
- **Error classification:** HTTP 401 → REJECTED_BEFORE_START/PROVIDER; HTTP 402/403 → REJECTED_BEFORE_START/QUOTA; HTTP 429 → FAILED/QUOTA (rate-limit classification, Retry-After recorded); HTTP 400 with context-overflow signature → FAILED/MODEL; other HTTP 4xx → FAILED/PROVIDER; HTTP 5xx → FAILED/PROVIDER; timeout → UNKNOWN/PROVIDER (request may or may not have been sent); network error before dispatch → REJECTED_BEFORE_START/PROVIDER.
- **429 / Retry-After:** The `Retry-After` header is parsed and recorded in the invocation evidence. The adapter does NOT retry and does NOT apply backoff: retrying after an ambiguous or rate-limited outcome is a transport-level recovery that this implementation deliberately does not perform (no blind retry). Any retry/failover is the Scheduler's task-level, contract-preserving fallback, which is a separate mechanism.
- **Resolved-model semantics:** `InvocationResult.resolved_model` is the model ID dispatched to the adapter (the Scheduler-selected route). It is not evidence of which model the Provider internally served; that is unknown unless the Provider reports it.
- **Context overflow:** Detected via context-overflow error signatures in HTTP 400 responses.

## Evidence Status

- **Verified:** Models with `verification_status: verified` have been confirmed to work through CLIProxyAPI.
- **Unverified:** Models with `verification_status: unverified` are registered but have not been confirmed through live testing.
- **Unknown:** Models with `verification_status: unknown` or `null` have no verification evidence.

## Remaining Integration Blockers

1. **Live provider validation:** Active models with `verification_status: unverified` (koskon models) require live provider calls to confirm tool calling and agentic capabilities. This requires separate user authorization and a defined test budget.
2. **wowrouter nvidia/nemotron-3-ultra-550b-a55b:free:** Concurrency and quota group are unknown. Requires live validation to determine capacity limits.
3. **uno models:** Tool calling is `unverified` for all uno models. If tool calling is required, these models need live validation.
4. **Disabled providers:** 12 providers are disabled. Re-enabling requires user authorization and provider configuration.

## Capacity Correctness

- **Shared credentials:** `koskon-credential` is shared across all 5 koskon models. RPM is per-model (12), but the daily token limit (400000) is shared across the quota group.
- **Model-specific limits:** `sealion coding` has model-specific limits (RPM 10, max_concurrency 4).
- **Rate limit scope:** `model` scope means limits are per-model; `provider` scope means limits are per-provider (shared across models in the provider).
- **Unknown limits:** `nvidia/nemotron-3-ultra-550b-a55b:free` has unknown concurrency and quota group. These remain UNKNOWN, not unlimited.
