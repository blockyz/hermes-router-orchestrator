# Engineering evidence • 25 December 2026

**Independent snapshots, not system acceptance. No activation recommendation.** All three start from `e1c1540815bd740be42e38b4c322a209fb3d299d` (tree `82ef4e78944dd569895f3a9f74fb65a91e5f54ae`). The public baseline already carries legacy machine paths; it was not rewritten. Only new deltas are packaged. Source worktrees and original commits stay local: author/committer identity and personal temp paths cannot be published. For the exact publication HEAD/tree use `git rev-parse HEAD HEAD^{tree}` on the relevant branch. The audit branch adds only this index after its pinned bundle, avoiding a self-referential hash.

### [integration/powerful-model](https://github.com/blockyz/hermes-router-orchestrator/blob/c710ffc3e1b6774ca36e9585156e066e1db4a66c/docs/engineering-evidence/SHA256SUMS)

- source: `cf68453d5ce1efcff0fa544462924bdcf29906cd`
- sourceTree: `40aea95dfc5c208cc177a7ec90f6fc35cfd2e3e3`
- bundle: `c710ffc3e1b6774ca36e9585156e066e1db4a66c`
- bundleTree: `a590fe1387275afe3945ff84668344c9eb87a87e`
- manifest: `747189fcc2d70e5392778895f48a2b71e8cee5cd87729cf55fbd5931478c904e`

### [agent/powerful-model-system-acceptance](https://github.com/blockyz/hermes-router-orchestrator/blob/31f0f5874080aeb6e9f32ce2c21b6b39842688ad/docs/engineering-evidence/SHA256SUMS)

- source: `31f0f5874080aeb6e9f32ce2c21b6b39842688ad`
- sourceTree: `d143a6e5acdfac505a8735a6d5b8dbd78ef811f5`
- bundle: `31f0f5874080aeb6e9f32ce2c21b6b39842688ad`
- bundleTree: `d143a6e5acdfac505a8735a6d5b8dbd78ef811f5`
- manifest: `fe9e98a62a9af0221bce4aa768a10bd832ecfe7acfd85ce28ec14c9a4c371b07`

### [audit/agnes-provider-liveness](https://github.com/blockyz/hermes-router-orchestrator/blob/f37c643a25311ab462771ebd5f2b850447624d32/docs/engineering-evidence/SHA256SUMS)

- source: `30b769bbc73c96e45bfda2ca97ec1ecca520ce2a`
- sourceTree: `8b4c71ef496e43cb7c66f8a61c72b20bcaaaae6b`
- bundle: `f37c643a25311ab462771ebd5f2b850447624d32`
- bundleTree: `a39a4c2627004c20edd0585a70c9472ceef84129`
- manifest: `540bd07595515e91ea935c8110b4e226d8e488d140fcc7df51488c7fc6f55b32`

Each link opens the **complete path and SHA-256 inventory** of the delta including evidence. In a clean checkout use `git -c core.autocrlf=false` when cloning and `sha256sum -c docs/engineering-evidence/SHA256SUMS` from root. `source.sha256` compares original and delivered bytes. For the entire tree use `git ls-tree -r HEAD`. Below, E = `docs/engineering-evidence/` on the specified branch; all runs are historical Windows captures. Publication checked hashes, patch applicability, counts and Git objects only. No new engineering tests. Where only excerpts or worktree results exist the exact execution tree is unknown; no totals are additive. No skips or extra subtests reported unless stated. Static and model checks have no pytest counts.

## Sealion — Product integration

`integration/powerful-model` original `68cbc9d873f367e5e2cf6c236d3945365176711f`, tree `40aea95dfc5c208cc177a7ec90f6fc35cfd2e3e3`. Identical 37-file delta and source tree. E/integration.patch = `b89c15edf2835311b158390fa9d34d0d33feee3d7bbe79d506ec5683f2552bb4`. See `docs/request-runtime.md`, `orchestrator/{runtime,host,operational_slice,cliproxy_adapter}.py`, `router/{scheduler,grants}.py`, `orchestrator/tests/test_integration_findings.py`: deadline vs cancellation, missing final usage, output limit before grant consumption, sequential host replay, exclusive adapter ownership. No fixes in publication.

Exact historical commands and shell exits: **E/commands.json**. Captured terminal tails, not complete streams. Pre-commit integration worktree: E/focused.txt 19 passed and E/pre-lint.txt 632 passed + 3 subtests before lint cleanup; E/pytest.txt final 632 passed + 3 subtests; E/ruff.txt clean, E/mypy.txt 54 files (untyped-body limitation). All report underlying exit 0. No matching compileall output or JUnit XML located. E/routing.txt and E/other-models.txt record exits 0 for the four shared models below; E/tlc/ has their logs with account paths masked. Earlier baseline results in `router/formal/results/` are not this run.

## Powerful Model — independent acceptance and inventory

`agent/powerful-model-system-acceptance` original `252ea5a3922eaebd4758527404c5dda49dde657a`, tree `fb40237f1a3ac23d17037292f640db37f32bd9ba`. Five TLC log temp prefixes masked. GitHub denied workflow creation. `.github/workflows/local-acceptance.yml` is preserved byte-for-byte as `docs/engineering-evidence/local-acceptance.yml.txt` (inactive); read dependencies there. Source and bundle share one snapshot. [Handoff and exact commands](https://github.com/blockyz/hermes-router-orchestrator/blob/31f0f5874080aeb6e9f32ce2c21b6b39842688ad/docs/acceptance/README.md) • [Model Intelligence](https://github.com/blockyz/hermes-router-orchestrator/blob/31f0f5874080aeb6e9f32ce2c21b6b39842688ad/docs/acceptance/intelligence.md) • [assertions](https://github.com/blockyz/hermes-router-orchestrator/blob/31f0f5874080aeb6e9f32ce2c21b6b39842688ad/acceptance/product_checks.py). Evidence milestone `57860e8be45e340ca5fa9eefe4ea0520bea4b42a`, not proof of execution on committed HEAD. Use **E/product.diff** in place of the private `data/runtime/product.diff` in the handoff. SHA-256 `18a1428df1d0c501f7d21802751ee4a988833d8088a7903d7fa9e5eef15787fc`, 36 files. P = staged overlay plus acceptance changes, **not** final integration. Combined run preceded optional-check import sorting. Use disposable directories and the supplied runner, not shared runtime paths.

Under `docs/acceptance/logs/`: `base.txt` — `python scripts/accept_local.py`, 569 passed + 3 subtests, exit 0. P `product.txt` — `python scripts/accept_local.py orchestrator/tests router/tests acceptance/product_checks.py`, 633 passed + 3 subtests, 2 failed, exit 1. `gates.txt` — P `python scripts/accept_local.py acceptance/product_checks.py`, 12 passed, 2 failed, exit 1; installed ToolRegistry one passed, exit 0 (requires local bundled dependencies); both trees Ruff, mypy and compileall exit 0 per handoff. See handoff Candidate and Trusted integration sections for full environment and commands. Original logs have trailing spaces stripped. Matrices A–D, gateway.csv and observations.json are historical, not live qualification.

**F01** `test_partial_stream`: interrupted stream settles CONSUMED without terminal proof. **F02** `test_pre_dispatch[claim]`: failed dispatch claim leaves active reservation. Ordinary failures preserved. Neither resolved nor reclassified by Sealion's green suite. ApprovalInbox and accounting changes belong to acceptance only.

Formal: `router/formal/<name>.tla` and `.cfg`: `candidate_authorization_lifecycle`, `contract_preserving_fallback`, `resource_reservation_safety`, `routing_eligibility` on both branches; `DispatchFence` on acceptance only. `docs/acceptance/logs/<name>.txt` and E/tlc-command.txt (five exits 0). Bounded models, not runtime proof. No claim that minimal examples were executed.

## Agnes — route liveness and deployment forensics

Untracked files from baseline checkout, no original agent commit. [Disabled inventory](../disabled-provider-recovery-and-qualification.md) • [placeholder snippets](../qualification-snippets.yaml) • [mapping, hook dependencies and B0 rollback plan](../koskon-route-mismatch-and-b0-preparation.md). Read annotations as historical agent assessments, not current verification. `router/liveness.py`, `orchestrator/tests/test_route_liveness.py`, `orchestrator/tests/fixtures/live_catalog_20261225.json`. E/commands.json and E/liveness.txt: 8 passed, pipeline exit 0 (pytest exit not captured separately); one replay skips without the original local config. Do not provision secrets to run it.

* E/routing.txt → registry.txt → models_live2.json and fixture-check.txt → runtime-db.txt. Three agentic options point to two missing aliases. E/historical-db.txt contains five older Koskon rows. **Path discrepancy:** the original query inspected `data/runtime/router.db`, not the report's `data/router.db`. Dec 23 15:48:52 is file mtime, not proof of reset time, cause or production deployment. One catalog row in that capture. E/inventory.txt is a line-based presence extract (20 enabled, 14 disabled compatibility entries, not credential validity). See inventory for exclusions and duplicate aliases.
* E/hook.txt: Dec 23 exit 2 and Dec 24 fail-closed registrations from agent.log.1 and agent.log. Old `E:/hermes/router/hooks/pre_tool_call_enforce.py` vs repository `router/hooks/pre_tool_call_enforce.py`. Current enforcement unknown.
* E/iso_catalog_T{0,1,2}.json, probe-T{0,1,2}.txt, reload.txt: isolated 8318, PID 14928 at each observation, 53 → 58 → 53, original set restored. Not proof of uninterrupted atomicity or provider health. Historical mutating commands excluded; see companion §4 for controlled method. B0 inference **not executed**. No migration, activation or hook repair here.

## Review matrix

|Area|Evidence boundary / status|
|---|---|
|Repository integration|Three independent deltas; no combined build|
|Unit tests|Historical suite totals above, no isolated unit count|
|Integration tests|19 focused integration cases; P has two failures|
|End-to-end tests|Local controlled boundaries only|
|Fault injection|F01 and F02 open on P|
|Accounting|Validation changed on acceptance; interrupted settlement open|
|Grants|Limit ordering covered on integration; reservation cleanup not established|
|Approvals|Separate replay and inbox changes, not tested together|
|Formal verification|4 and 5 bounded runs; shared models overlap|
|Model Intelligence|Static inventories, no new benchmarks|
|Provider inventory|Presence only, historical|
|Route Liveness|8 historical passes; not wired into dispatch by publication|
|Hook deployment|Historical block, current path and registration unverified|
|Hermes Desktop integration|Bridge and ToolRegistry test only, no deployed end-to-end evidence|
|Live Provider qualification|Not run; isolated catalog reload is not inference|
|Operational blockers|Resolve F01/F02 applicability, verify hook and authoritative DB, reconcile route/catalog drift before qualification|

## Exclusions

No raw Hermes, gateway or isolated config, .env, keys, OAuth files, auth directories or credential values (secrets). No SQLite files, WAL/SHM, backups, grants, state/session stores, full agent/gateway logs, request dumps or runtime shadow data (private state/payloads). Only selected tool output, structural fields and log excerpts. No personal author metadata or unmasked user temp paths in new files. No caches, TLC state directories, disposable overlay checkout, installed dependencies or unrelated scoring draft (generated, duplicate or out of scope). Sources retain relevant operational path literals. No provider action, release, merge or Phase 4.
