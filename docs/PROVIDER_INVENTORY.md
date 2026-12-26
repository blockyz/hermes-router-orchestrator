# Route inventory and evidence contract

The source is the **existing** active profile `skills/model-routing-policy/registry.json` (`models` in approved order), not this table. `router/registry.py` projects the catalog, capability evidence and access policy into SQLite. `desktop_router/worker.py` intersects managed bindings with the local proxy list and user restrictions, fingerprints inventory/config and provisions run grants. Scheduler joins catalog, evidence and policy by unique model ID and checks the current liveness projection (300 s TTL), capability, adapter, tools, lifecycle and internal pool slots. Grant consumption rechecks the binding at dispatch. Internal admission is never evidence of upstream quota.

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
