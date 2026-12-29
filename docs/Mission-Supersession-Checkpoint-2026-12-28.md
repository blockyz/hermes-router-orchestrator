# Mission Supersession Checkpoint · 2026-12-28

The previous mission — **Post-Registration Desktop Execution Gate** — is superseded.
This checkpoint preserves the verified state before transitioning to the new execution plan.
No deleted directories or external Candidate workspaces were recreated; no existing repository changes were reset, cleaned, overwritten, or discarded.

## Canonical repository (single source of truth)

- Root: `X:\hermes-router-orchestrator`
- Branch: `mission/router-operational-value-and-right-sizing` (3 ahead of origin)
- HEAD: `e94471b`, tree hash `f7500ea8b37f83756ea06f6f00b6f40228a9c854`
- Working tree: 23 modified (docs + `router/intelligence.py` + `skills/model-intelligence`), 19 untracked (Model Intelligence feature). Uncommitted — **preserved, not reset**.

## Verified test baseline (Python 3.14.9 · pytest 9.2.0 · Hypothesis 6.177.1)

- `desktop_router/` + `orchestrator/tests/test_runtime.py`: **77 passed** (43.09 s)
- `tests/test_dispatch_boundary.py` + `tests/test_host_delivery.py` + `tests/test_concurrency_subprocess.py`: **37 passed** (18.76 s)
- Dispatch fence (Priority 4): `ManagedTransport.post` opens `BEGIN IMMEDIATE`, fences `managed_sends` (`reservation` PRIMARY KEY), and requires a `RESERVED` reservation + active grant with `calls_used` in `1..max_calls`. Duplicate/parallel sends are rejected **before** any provider request. No live model requests were consumed.

## Superseded isolated-Desktop artifacts (confirmed absent — nothing to transfer)

- `X:\P0-HOST-CORE-GATE` (W): does **not** exist on this machine.
- Candidate `43f14b93f4133fd61b88f67fbbe054887dabab03`: not in git history, not on disk.
- PROJECT_STATUS.md referenced candidate `d63a15e8…` via `W/ROUTER_RUNTIME-1228.patch`; the continuation prompt referenced `43f14b93…`. Neither is present. **No evidence to transfer; nothing recreated.**

## Live Hermes environment (`E:\hermes`, default profile)

- Gateway: running, `code_version 1.1.2`, `served_profiles [default, hook-test]`.
- Plugin `advanced-router-orc`: installed at `E:\hermes\plugins\advanced-router-orc` and **enabled**.
- `config.yaml` model block: `default=sealion coding`, `provider=cli-proxy`, `base_url=http://127.0.0.1:8317/v1`, `key_env=HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY` — matches the plugin `launch()` gate exactly.
- Registry (`E:\hermes\skills\model-routing-policy\registry.json`): 66 models. `sealion coding`: provider=sealion, usage_mode=agentic, agentic=true, tool_calling=verified, verification_status=verified, shared_quota_group=sealion, rpm=10.
- CLIProxyAPI proxy: reachable; `/v1/models` returns 79 models incl. `sealion coding`. API key present in `E:\hermes\.env` (value not read).
- Router ledger (`E:\hermes\advanced-router-runtime\router.db`): pre-managed schema — has `catalog`, `grants`, `quota_reservations`; **lacks** `host_runs`, `managed_sends`, `pool_calls`. The managed gate has not run on this profile.

## Exact blocker for the managed path

The managed Router's main-model gate (`desktop_router/worker.py` + `router/registry.managed_evidence`) requires the registry entry to carry an operator-reviewed binding. The live `sealion coding` entry is missing:

| Required field | Current value | Status |
|---|---|---|
| `managed_worker` | absent | FAIL |
| `enabled` | absent | FAIL |
| `usage_mode` | `agentic` | FAIL (managed path requires `active`) |
| `verified_method` | absent | FAIL (requires `AGENTIC`) |
| `verified_capability` | absent | FAIL (requires `ROUTINE_CODING`) |
| `evidence_source` | absent | FAIL (requires nonempty string) |
| `route_name` | `sealion-coding` | FAIL (worker requires `route_name == model_id` = `sealion coding`) |

Without these, the managed path returns `BLOCKED` ("No authorized route with current capacity and verified binding").

## Managed binding applied (user-approved, 2026-12-28)

Backup: `.backup/registry.json.pre-managed-binding-20261228-071853` (51,750 bytes).
Live registry modified to add the operator-reviewed managed binding for `sealion coding`:

| Field | Value |
|---|---|
| `managed_worker` | `true` |
| `enabled` | `true` |
| `usage_mode` | `active` |
| `verified_method` | `AGENTIC` |
| `verified_capability` | `ROUTINE_CODING` |
| `evidence_source` | `local-benchmark:2026-12-17T23:46:25Z` |
| `route_name` | `sealion coding` |
| `tool_calling` | `true` (bool; was the string `verified`) |
| `capacity` | fresh operator allocation (rpm=10, concurrency=4, remaining=10, window 60s) |

Modified live registry SHA256: `7195b65d…` (full hash in git log of this edit).

## Controlled verification (no live model calls)

A controlled managed workspace run against the **real** registry (mock wire, temp ledger) confirmed the full managed path:
- `managed_evidence()` returns `CapabilityEvidence(ROUTINE_CODING, AGENTIC)`.
- Scheduler discovers and selects `sealion coding` (AGENTIC/coding).
- Grant issued, `managed_sends` fenced, `pool_calls` recorded, `quota_reservations` created.
- `adapter_invoked=True`, `invocation_outcome=COMPLETED_SUCCESSFULLY`, `settlement=CONSUMED`.
- Full test suite still green: `desktop_router/` + `orchestrator/tests/test_runtime.py` = **77 passed**; `desktop_router/test_workspace.py` = **19 passed**.

## Exact next executable step

Submit one bounded natural-language task through `/advanced-router-orc` in a new test session in the running Hermes, with a **workspace contract** (task_class=coding, AGENTIC), `recover:true`, and the `--allow-main` prefix. Refresh the `capacity.observed_at` on `sealion coding` immediately before the send (300 s freshness window). Trace it Host → Scheduler → Admission → Worker → Tool → SQLite ledger → Desktop reply.
