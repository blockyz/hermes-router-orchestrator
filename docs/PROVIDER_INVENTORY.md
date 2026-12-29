[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Dated observations below are historical, not current route authority or acceptance.

# Route inventory and evidence contract

Latest requested diagnostics and contract-derived assessment: [2026-12-29 review](PROVIDER_REVIEW_2026-12-29.md) and [machine-readable snapshot](provider-assessment-2026-12-29.json). These do not automatically activate operational bindings.

The source is the **existing** active profile `skills/model-routing-policy/registry.json` (`models` in approved order), not this table. `router/registry.py` projects the catalog, capability evidence and access policy into SQLite. `desktop_router/worker.py` intersects managed bindings with the local proxy list and user restrictions, fingerprints inventory/config and provisions run grants. Scheduler joins catalog, evidence and policy by unique model ID and checks the current liveness projection (300 s TTL), capability, adapter, tools, lifecycle and internal pool slots. Grant consumption rechecks the binding at dispatch. Internal admission is never evidence of upstream quota.

## Operational evidence and missing information (2026-12-26)

OBSERVED in the active registry: 66 entries, 12 removed, zero passing `managed_evidence`, zero usable `allocations`. No provider inference or inventory request needed: listing an alias cannot cure either missing prerequisite. The old proxy count (79), 37 unmatched, five absent Koskon and access counts 44/26/9 are STALE, not current observations. Current availability, cooldown, shared credential independence, remaining tokens/requests, daily/monthly budgets, reset windows and proxy retry count are UNKNOWN for every group. No alias establishes upstream identity.

|Binding group|Evidence and gaps|Decision|
|---|---|---|
|Sealion coding|CONFIGURED 10 RPM, width 4; historical OBSERVED proxy-reported Qwen SEA-LION v5 and native delegation. Not VERIFIED for managed tool continuation, structured output or current capacity.|Block including legacy; no implicit Main allocation.|
|Six Uno aliases|CONFIGURED 1 RPM, width 1, one `uno-free` group; model scope CONFLICTING with shared restriction. DOCUMENTED mission ceiling: one total per minute. Exact upstream, agentic and tool reliability UNKNOWN.|One pool, serialized; no managed provider enablement.|
|Five active-mode Koskon rows|Historical task samples below; proxy presence STALE, credential/alias mapping and current tools UNKNOWN.|Block.|
|WowRouter active-mode row|Historical consultation only; current availability and structured reliability UNKNOWN.|Block.|
|OAuth, XAI, disabled, removed, unlisted or approval-only|Reserved/excluded or no verified permission; no qualification by inference.|No use.|

### Trusted allocation input (both transports)

Require explicit `enabled:true`, nonempty `evidence_source`, unique exact proxy ID (no alternate `route_name`), normal access and no exclusion/approval requirement. Apply the managed method checks below as well for plans. On each active alias `capacity` must have `source` (review reference), `observed_at` (integer Unix seconds, age under 300 s), `remaining` (positive integer **exclusive free request allocation after reserves and external traffic**), `rpm` and optional `concurrency` (positive integers, default serial). Never copy fixture budgets. Unknown identity must be grouped conservatively or withheld. Use a single stable pool and timestamp per related set. Conflicting provider pools are withheld; shared limits take minima before filtering. Declared `remaining_tokens`, `token_budget`, `tpm` or `cooldown_until` block rather than guess token escrow or reset. Withhold allocations for any other unresolved constraint. No discovery, reset or refresh service. A new timestamp requires new reviewed evidence; never refresh through a cooldown. Provider accounting remains UNKNOWN.

Optional operator `evaluation` on each competing binding: same reviewed `cohort` and rubric, `source`, `method`, `capability`, future Unix `valid_until`, integer `score` 0–100, optional `latency_ms` for ties. Only supply results applicable across that method and capability; no per-prompt judge. Missing or incomparable evaluations leave qualified routes in explicit inventory order. No claim that this finds the strongest model without comparable data.

## Repository evidence snapshot

|Provider / route ID|Recorded capability and method|Evidence and limits|
|---|---|---|
|Sealion / `sealion coding`|Routine coding, legacy AGENTIC adapter|Phase 1 sample count 7. Mission 5 [observed](../desktop_router/evidence/workspace.json) one local proxy response, not tool continuation. No current live check.|
|Koskon / `coder flash koskon`|Routine coding, AGENTIC|Phase 1, 7 samples. Current access and tools unknown.|
|Koskon / `nemo 3 ulrta koskon`|Debugging and architecture, AGENTIC|Phase 1, 7 samples. Those classes are not native managed contracts.|
|WowRouter / `nvidia/nemotron-3-ultra-550b-a55b:free`|Consultation, ONE_SHOT_TEXT|Phase 2.1, 3 samples. No current availability claim.|
|Reserved OAuth and disabled providers|Not available to this integration|No implicit grants, including for Main. No activation or qualification by this change.|

Historical IDs are not proof of current provider bindings. Actual aliases (`route_name`), upstream IDs (`upstream_model_id`), credentials' opaque pool names, tools, structured-output reliability, limits and verification date are unknown here unless recorded by the operator. Neither the default alias fallback in the catalog nor proxy model listing is an upstream identity guarantee. Static benchmark rows have unverified tools. Old results are history, not automatic eligibility. No live profile inventory is included.

## Opting an already verified worker into managed plans

Only for a trusted operator's existing normal-access, free, uniquely named local proxy route. Never enable a disabled or reserved provider to satisfy a plan. Preserve its exact `model_id` (also the configured `model.default` for Main); do not expose Main under extra aliases. Supply `provider` (`sealion`, `koskon`, `wowrouter`), `enabled:true`, `managed_worker:true`, `usage_mode:"active"`, `verification_status:"verified"`, nonempty `evidence_source` pointing to reviewed, dated evidence for **that actual binding**, and a stable nonsecret `shared_quota_group`. Use the identical pool for any common credential even across providers. One pool per provider in a plan. Never change pool identity while holds exist. A model ID must be unique. The `models` array is also operator preference order after filtering. The host config, not a tool argument, identifies Main. Treat the registry as trusted policy input.

One supported binding per ID: `verified_method:"ONE_SHOT"` with `verified_capability:"ONE_SHOT_TEXT"` for exact/CSV, or `verified_method:"AGENTIC"` with `verified_capability:"ROUTINE_CODING"` and `tool_calling:true` for iterative work. Require reviewed evidence of the concrete method, class and, for tools, validated call, observation, continuation and acceptance. Do not infer these fields from names or historical tests. For synthetic examples only, see `desktop_router/test_managed.py::route`. Managed plans may correctly block on a legacy-only installation. The existing single-task transport retains its narrower Sealion policy.

On a natural execution, retain redacted receipt, date, contract type, tool result, proxy-reported identity and acceptance. Review configuration changes and failures separately (access, quota, transport, invalid output, workspace); retire stale evidence before reuse. Refresh by explicit operator review only. No automatic promotion, scheduled probes or independent scoring input. Evidence freshness beyond the short-lived proxy/config check remains an operator responsibility.
