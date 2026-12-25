# Koskon Route Mismatch — Verification, Boundary, and B0 Preparation

**Date:** 2026-12-25 (13:00–13:40 local) · **Status:** investigation + preparation only — B0 NOT executed, live configuration unchanged
**Companion evidence:** `docs/disabled-provider-recovery-and-qualification.md` (provider shortlist), `router/liveness.py`, `orchestrator/tests/test_route_liveness.py` + `orchestrator/tests/fixtures/live_catalog_20261225.json`

---

## 1. Task 1 — Koskon route mismatch, independently verified (exact mapping)

Verified against **four independent layers** this session; the mismatch is real and confirmed at every layer:

| Layer | Source (exact path) | `fast-code` | `deep-debug` | `deep-reasoning` | `sealion-coding` (control) |
|---|---|---|---|---|---|
| **L1 Hermes route** | `E:\hermes\config.yaml` `delegation.backends.model_map.options` (mtime 12-24 06:50) | `model: coder flash koskon` | `model: nemo 3 ulrta koskon` | `model: nemo 3 ulrta koskon` | `model: sealion coding` |
| **L2 routing registry** | `E:\hermes\skills\model-routing-policy\registry.json` (updated 12-18, last_sync 12-17) | `usage_mode: "active"`, `removed: false`, benchmark 7/7 coding 2.7 s, tool-calling **verified** | `usage_mode: "active"`, 7/7 coding + 2/2 debug + 4/4 review, tool-calling **verified** | same as deep-debug | `usage_mode: "agentic"`, verified baseline |
| **L3 CLIProxyAPI live catalog** | `GET http://127.0.0.1:8317/v1/models` (2026-12-25 12:53, 79 models; snapshot `E:/hermes/cache/scratch/models_live2.json`) | **ABSENT** — provider `koskon 12rpm` (`api.koskon.online/v1`) is `disabled: true` in `D:\cliproxy\config.yaml` (line 214) | **ABSENT** | **ABSENT** | PRESENT (`sealion coding`) |
| **L4 runtime enforcement registry** | `X:\hermes-router-orchestrator\data\router.db` (SQLite, mtime 12-23 15:48) | **NO ROW** — DB contains exactly 1 catalog row (`sealion-coding`) | **NO ROW** | **NO ROW** | PRESENT (catalog AVAILABLE/live/retired=0, access_policy NORMAL, 1 grant) |

**Conclusion:** three of four agentic routes are dead-end: L1 says "active", L2 says "active", but L3 has no such model (provider disabled) and L4 has no such model (runtime registry was reset on 12-23 to the sealion-coding baseline only). Dispatch of `fast-code`/`deep-debug`/`deep-reasoning` can fail at **both** the enforcement hook ("not found in registry") and, even if the registry were seeded, at the LLM call (gateway model-missing 404-class).

The 5 koskon models that would appear when the provider is enabled (verified in §4): `gemma 4 koskon`, `coder flash koskon`, `nemo 3 ulrta koskon`, `semo super koskon`, `nemo light koskon` — all 5 exist in the pre-reset source registry `X:\hermes-router-orchestrator\router\data\router.db` (66 rows, mtime 12-22 11:00) with `AVAILABLE/live=1/retired=0` and policy `NORMAL`.

## 2. Task 2 — The precise validation boundary, regression test, proposed correction

**Boundary (root cause):** `E:\hermes\config.yaml` `model_map.options` is a **static snapshot** with no dispatch-time cross-check against the CLIProxyAPI live catalog. The *only* reconciliation mechanism is `E:\hermes\skills\model-routing-policy\scripts\sync_models.py` (`sync()` L123-129: model absent from live catalog ⇒ `removed: true, usage_mode: "disabled"`; `eligible_routes()` L134-153: only `usage_mode in (agentic, hybrid)` and not-removed produce options; `set_model_map()` rewrites the config). It is **on-demand/manual** and was **not run** after the koskon provider was disabled (registry `last_sync: 2026-12-17`, koskon entries still `usage_mode: "active"` — a non-enum value that `eligible_routes()` would *exclude anyway*, i.e. the options were hand-maintained and never invalidated).

The runtime enforcement layer (`data/router.db`) is a **separate snapshot** (last populated 12-22, reset 12-23) with no automatic resync from either the routing registry or the live catalog.

**Regression test (prepared, additive — no shared production files modified):**
- `router/liveness.py` — pure, deterministic liveness check: `parse_model_map_options()` (replicates the hook's manual YAML semantics, incl. multi-word model values), `load_catalog_ids()`, `stale_routes()` (states `LIVE / STALE_DISABLED / UNRESOLVED / UNKNOWN`; fail-closed on empty catalog), `dead_route_options()`.
- `orchestrator/tests/test_route_liveness.py` — 8 tests incl. **live replay** of the real `E:\hermes\config.yaml` against the checked-in 79-id catalog fixture.
- **Result this session: 8/8 PASSED** (Python 3.14.9, pytest 9.2.0; two bugs found & fixed in `liveness.py` during the run: space-bearing model names truncated by `\S+`, and dict-input handling in `load_catalog_ids`).
- The failing-state assertion pinned by the tests: `{fast-code, deep-debug, deep-reasoning} = dead`, `sealion-coding = live`; and the post-B0 state (`catalog + 5 koskon ids`) asserts `dead = ∅`.

**Proposed architecture-compliant correction (NOT wired — additive module only, owner to authorize):**
1. Evaluate `liveness.stale_routes()` at the enforcement-hook boundary before grant resolution (fail-closed: stale ⇒ block with "route stale — provider disabled, run sync").
2. Have `sync_models.py` run the same check after catalog fetch and, on stale routes found, refuse to mark them active (the missing inverse guard).
3. Both are new call sites in router-owned code; no shared production file was modified in this session.

## 3. Task 3 — Missing pre_tool_call enforcement hook

- **Runtime config reference (exact):** `E:\hermes\config.yaml` L157-167 — two `hooks.pre_tool_call` entries, both `command: python E:/hermes/router/hooks/pre_tool_call_enforce.py`, `timeout: 10`, `fail_closed: true`, matchers `delegate_task` and `ask_model_once`. Live runtime registration confirmed in `E:\hermes\logs\agent.log` L221-228 (2026-12-24 23:38 & 23:41: "shell hook registered: pre_tool_call -> … fail_closed=True").
- **Target path existence:** `E:\hermes\router\` **does not exist on disk**. The canonical script lives in the repo: `X:\hermes-router-orchestrator\router\hooks\pre_tool_call_enforce.py` (self-contained: defaults `ROUTER_DB` to `<repo>/data/router.db`; imports `grants` from repo `router/`). A Dec-23 legacy copy of the *E: tree* is preserved at `X:\hermes-router-orchestrator\.backup\legacy-snapshots\E-hermes-router-20261223\` — so the E: tree existed until ~Dec 23 and was removed without updating the hook config (migration to the X: repo left a dangling reference).
- **Loading behavior (verified semantics):** the hook runner executes the command; `python` failing to open the script exits **code 2** (not a hook verdict), and the runner treats exit 2 as **block** — observed: `agent.log.1` L27672-27673 (2026-12-23 19:25:37): `shell hook exited 2 — blocking (event=pre_tool_call command=python E:/hermes/router/hooks/…): python: can't open file 'E:\\hermes\\router\\hooks\\pre_tool_call_enforce.py': [Errno 2] No such file or directory` → `Tool delegate_task returned error (0.22s): {"error": "python: can't open file …"}` (`errors.log.1` L11714).
- **Actual error evidence:** the block above is the only delegate_task failure on record since 12-23 19:25; no delegate_task/ask_model_once calls since (agent.log current), i.e. **today's state = every option-carrying delegate_task/ask_model_once would fail-closed at the hook**, independently of the Koskon mismatch.
- **Compliance:** fail-closed enforcement was NOT bypassed, disabled, or re-pointed in this session. Repair (owner decision, two options): (a) restore `E:\hermes\router\` (copy from the legacy snapshot — but note the snapshot hook is the Dec-18 generation without model_map resolution; prefer the repo version), or (b) update the two hook `command`s to `python X:/hermes-router-orchestrator/router/hooks/pre_tool_call_enforce.py` **and** provide `HERMES_CONFIG=E:/hermes/config.yaml` in the hook environment (required — without it the model_map parser yields an empty map and options resolve to themselves ⇒ "Route 'fast-code' not found in registry" blocks; see `pre_tool_call_enforce.py` L43, L75-78). Option (b) is the minimal, canonical-path repair.

## 4. Task 4 — Hot-reload proof (controlled before/after, no restart)

Run on an **isolated instance** (same binary `D:\cliproxy\cli-proxy-api.exe` v8.1.18/4b6f627dd, config copy in `E:\hermes\cache\scratch\cliproxy-iso\`, port **8318**, empty OAuth auth dir ⇒ 0 auth entries, no upstream OAuth involvement; the **live** 8317 instance and `D:\cliproxy\config.yaml` were never touched — live config sha256 unchanged `8d40d84d…` before/after):

| Step | Catalog (`GET 127.0.0.1:8318/v1/models`) | PID | Log evidence (`cliproxy-iso/auths/logs/main.log`) |
|---|---|---|---|
| T0 (start, koskon `disabled: true`) | **53 models**, koskon: **0** | 14928 | startup: "25 clients (… 20 OpenAI-compat)" |
| flip koskon `disabled: false` (single controlled change) | **58 models**, +exactly `gemma 4 koskon, coder flash koskon, nemo 3 ulrta koskon, nemo light koskon, semo super koskon`, −0 | **14928 (unchanged)** | 13:25:47 "config changes detected … successfully reloaded, triggering client reload"; "26 clients (… 21 OpenAI-compat)" |
| flip back `disabled: true` | **53 models**, −exactly the same 5, +0 | **14928 (unchanged)** | second "successfully reloaded"; "25 clients (… 20 OpenAI-compat)" |

Snapshots: `E:\hermes\cache\scratch\iso_catalog_T0.json / _T1.json / _T2.json`. **Answer: YES — a controlled `disabled` change is applied by hot reload without restart; bidirectionally, atomically (±5 models, zero collateral delta), gateway client-count log lines corroborate.** The live 8317 gateway shares the same code path (its own 12:32:06 reload log), so B0's single-line flip will hot-apply the same way.

## 5. Task 5 — B0 execution plan (strictly limited Koskon qualification; prepared, NOT executed)

**Scope lock:** B0 touches exactly one provider (`koskon 12rpm`) and its registry rows. **B1–B3 (wowrouter/fmodelin/apinex) are preserved as-is and NOT executed** (§6). No provider inference runs until the owner authorizes step B4.

**Prerequisites (owner decision, no inference involved):**
- **P1 — hook repair** (§3 option b): repoint the two `pre_tool_call` entries to the canonical repo hook + `HERMES_CONFIG=E:/hermes/config.yaml`. Without P1, option-carrying delegation stays fail-closed regardless of B0.
- **P2 — runtime registry seeding:** the reset `data/router.db` (1 row) lacks the 5 koskon models. Deterministic seed (no provider calls): copy the 5 rows `catalog` + 5 rows `access_policy` + 3 rows `capability_evidence` for `gemma 4 koskon / coder flash koskon / nemo 3 ulrta koskon / semo super koskon / nemo light koskon` from `router/data/router.db` (12-22 snapshot; all `AVAILABLE/live/retired=0`/`NORMAL`) into `data/router.db` with `INSERT … SELECT` guarded by `NOT EXISTS` (idempotent). Sealion-coding rows untouched.

**B-steps (owner-authorized; each step has a check gate):**
- **B1 — enable provider:** in `D:\cliproxy\config.yaml` set the koskon block's `disabled: true → false` (single line; backup first: `copy config.yaml config.yaml.bak-<ts>`). Gate: 8317 main.log "successfully reloaded"; live catalog re-probe ⇒ 79→84, +the 5 names, −0.
- **B2 — P2 seed** runtime DB. Gate: `SELECT COUNT(*) FROM catalog` = 6; all 5 koskon `AVAILABLE/NORMAL`; sealion-coding row byte-identical (pre-hash the row).
- **B3 — P1 hook repair.** Gate: `delegate_task` dry-call with `option=sealion-coding` passes hook without grant consumption; `option=fast-code` now resolves to `coder flash koskon` and is **allowed** (not "not found in registry").
- **B4 — qualification suite (≤12 requests, one shared 12 RPM koskon pool, 400k tokens/day cap ⇒ hard stop at first 429):**
  5× connectivity smoke (one per koskon model, tiny prompt, structured JSON answer) · 2× tool-calling probe (`coder flash koskon`, `nemo 3 ulrta koskon` — re-verify the L2 "verified" claims) · 3× coding suite problems from the existing 7/7 suite (keep ≤4 k tokens each) · 2× error-semantics checks (one deliberately over-context prompt → context-overflow class; one malformed-structure request → 400 class).
  Record per request: HTTP class, latency, usage block, error mapping (per `orchestrator/cliproxy_adapter.py` categories). No retry beyond one on 429-with-Retry-After.
- **B5 — post-B0 housekeeping:** update `registry.json` koskon entries (`usage_mode: active → agentic` for the 2 tool-verified models, or leave for the scoring pass), run `sync_models.py` so the L1/L2 layers reconcile with L3, re-run `orchestrator/tests/test_route_liveness.py` (fixture re-capture ⇒ expect `dead = ∅`), refresh the desktop model list.
- **Rollback (any B1-B4 failure or quota depletion):** flip `disabled: true` back (hot-applied, §4), delete the 5 seeded rows, re-run liveness tests (expect 3-stale state), keep `config.yaml.bak` until B5 completes. Live config returns to sha256 `8d40d84d…`.

**B0 budget summary:** ≤12 upstream requests total, expected token draw ≈ 40-80 k of the 400 k/day koskon pool; zero requests to any other provider.

## 6. Task 6 — All other provider states preserved

- Live config **unchanged**: `D:\cliproxy\config.yaml` sha256 `8d40d84d3cef0bd8516f0939f5900363849e5b8988a35dda5ee8ed63823947a0` (mtime 12-25 12:32:06, i.e. the user's own pre-mission edit) — identical hash at 12:32, after the isolated experiment (13:25-13:35), and at this document's writing.
- Live catalog **unchanged**: 79 models at 12:53 and 13:35; koskon absent; all other disabled flags as found: 14 disabled openai-compat entries (tokenrouter, runcomputer, agent-router-oc, llmtr, kudo, pirouter, apinex, anyapi, koskon, wowrouter, fmodelin, electronhub, megaseek, bazaarlink) + codex[0]/codex[1] model suppression via `excluded-models: ["*"]` (agent-router, gpt xi) + claude "xi" suppression; 20 enabled openai-compat entries; OAuth codex/copilot/xai auth files untouched (no refresh, no re-auth).
- Isolated instance (8318) **killed**; port freed; only the live gateway (PID of 8317 process untouched) remains.
- No B1–B3 preparation artifacts beyond the pre-existing shortlist document.

## 7. Task 7 — Credential-presence reconciliation (presence/absence only; no values recorded or exposed)

Source of record: `D:\cliproxy\config.yaml` @ sha256 `8d40d84d…`, mtime **2026-12-25 12:32:06**.

- `api-keys.openai-compatibility`: **34/34 entries have 1/1 `api-key` value present** (all 20 enabled + all 14 disabled, incl. koskon 1/1). No entry missing credentials.
- `api-keys.codex`: 3/3 present (agent-router, gpt xi, astra xi). `api-keys.gemini`: 1/1 present. `api-keys.claude`: 1/1 present (xi). `interactions`: empty (n/a).
- OAuth (`D:\cliproxy\auths\`): 3/3 files present — codex (type=codex, disabled=false, expiry 2027-01-01), copilot (type=copilot, disabled=false, **token expired-field 2026-12-25T23:29:47Z — expires tonight**), xai (type=xai, disabled=false, **expiry 2026-12-25T14:49:06Z — ≈5 h**, `expires_in: 21600` → short-lived, will need refresh).
- Hermes-side gateway key: `E:/hermes/.env` `HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY` present (used for local catalog probes only; value never printed).
- **Verdict: no missing credentials; two OAuth tokens are near/near-past expiry (time-boxed, independent of B0).**

## 8. Task 8 — Evidence package

**Baseline:** branch `dev` @ commit `e1c1540` ("Phase 3 Finalization… 561 tests pass"), worktree clean except pre-existing untracked additions; no commits/pushes in this session.

| Item | Value / path |
|---|---|
| Live gateway config | `D:\cliproxy\config.yaml` — sha256 `8d40d84d3cef0bd8516f0939f5900363849e5b8988a35dda5ee8ed63823947a0`, mtime 2026-12-25 12:32:06 (unchanged all session) |
| Live catalog snapshots | `E:\hermes\cache\scratch\models_live2.json` (79 ids, 12:53) + re-probe 13:35 (79 ids) |
| Isolated hot-reload evidence | `E:\hermes\cache\scratch\iso_catalog_T0.json` (53) / `_T1.json` (58) / `_T2.json` (53); PID 14928 stable; `cliproxy-iso\auths\logs\main.log` reload lines 13:25:47; client-count 25→26→25 |
| Regression tests | `router/liveness.py` + `orchestrator/tests/test_route_liveness.py` + fixture `orchestrator/tests/fixtures/live_catalog_20261225.json` (79 ids == live catalog, verified this session) — **8/8 PASSED** |
| Runtime registry state | `data/router.db` 1 catalog row (sealion-coding; mtime 12-23 15:48) vs source `router/data/router.db` 66 rows (mtime 12-22 11:00, 5 koskon rows AVAILABLE/NORMAL) |
| Hook evidence | `E:\hermes\logs\agent.log.1` L27672-27673; `E:\hermes\logs\errors.log.1` L11714; `errors.log.2` L10751/10782; `gateway.log` L1395/1397/1424/1448; registration `agent.log` L221-228 (12-24 23:38/23:41) |
| Pre-B0 docs | `docs/disabled-provider-recovery-and-qualification.md`, `docs/qualification-snippets.yaml`, this file |

**Unresolved / open issues (owner):**
1. **P1 hook path** — `E:\hermes\router\hooks\pre_tool_call_enforce.py` missing; delegation tools fail-closed until repaired (§3 option b preferred). Not fixed here (would modify shared production config).
2. **P2 runtime DB reset** — `data/router.db` lost all non-sealion rows on 12-23; seeding prepared (§5 P2), not executed.
3. **Registry drift** — `registry.json` koskon `usage_mode: "active"` is non-enum and stale vs gateway state; `sync_models.py` not run since 12-17. B5 step reconciles.
4. **copilot/xai OAuth token expiry** (today 23:29Z / 14:49Z) — refresh decision outside this mission.
5. **B0 execution** — B1–B5 await explicit authorization; B4 is the only inference step (≤12 reqs).
6. astra xi upstream billing error + sealion-27B `auth_unavailable` (today's error logs) — noted, out of B0 scope.
