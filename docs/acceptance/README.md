# Acceptance handoff · 25 December 2026

**Do not activate.** Local branch gates pass; two cross-component checks fail on the staged Product snapshot. They remain ordinary failing assertions, not xfails. A callable Python bridge is not Desktop deployment. No live inference, quota checks, credentials or live configuration changes, push, merge or Phase 4.

## Candidate and reproducibility

`X:/hro-acceptance`, `agent/powerful-model-system-acceptance`, from `e1c1540815bd740be42e38b4c322a209fb3d299d` (tree `82ef4e78944dd569895f3a9f74fb65a91e5f54ae`). Evidence milestone `57860e8be45e340ca5fa9eefe4ea0520bea4b42a`. Final identity via `git rev-parse HEAD HEAD^{tree}`. Worktree initially clean. Main already had the untracked scoring contract; two more untracked files appeared there during work (disabled-provider-recovery-and-qualification.md and qualification-snippets.yaml under docs). Not part of this branch.

P = disposable overlay only, **not** a commit or merge. From the isolated root, reproduce in an empty directory (Git Bash; use a fresh target, not the retained copy):

```bash
mkdir -p data/runtime/recheck
git archive HEAD | tar -x -C data/runtime/recheck
sha256sum data/runtime/product.diff
git apply --directory=data/runtime/recheck data/runtime/product.diff
cd data/runtime/recheck
python scripts/accept_local.py orchestrator/tests router/tests acceptance/product_checks.py
```

Local-only diff from `git -C X:/hermes-router-orchestrator-integration diff --cached --binary e1c1540`, SHA256 `18a1428df1d0c501f7d21802751ee4a988833d8088a7903d7fa9e5eef15787fc` (36 staged files). Verify before use. Actual run archived baseline, applied this diff in data/runtime/product and copied the branch Python additions/changes there. Product files absent on baseline stay absent. Future integrated checkout: run the last command directly, no overlay. Do not run product checks against baseline. No Sealion file edited. Full combined run preceded import sorting in the two optional checks; reran those after sorting, same results.

Windows Python 3.14.9; install dependencies from `.github/workflows/local-acceptance.yml`. Runner copies Python sources unchanged except **test-only** legacy absolute checkout literals, remapped into a fresh hermes-prefixed folder under data/runtime. Temporary DB/environment set before collection. First run in a neutral directory exposed `test_orchestrator.py::TestArtifactPathContainment.test_root_relative_valid` asserting the substring hermes; naming workaround, not a path correctness proof. Replace that assertion with root equality and remove hardcoded paths upstream. Do not use bare discovery in shared worktrees. CI workflow proposed, not run remotely; manual TLC and installed-registry gates remain separate.

| Gate | Branch | P |
|---|---|---|
| `python scripts/accept_local.py` (P uses explicit combined args above) | 569 passed, 3 additional subtests, exit 0 | 633 passed, 2 failed, 3 additional subtests, exit 1 |
| `python scripts/accept_local.py acceptance/product_checks.py` | not applicable | 12 passed, 2 failed, exit 1 |
| `acceptance/installed_registry.py` below | not applicable | 1 passed, exit 0 |
| Ruff / mypy / compileall | 0 / 0 (53 files) / 0 | 0 / 0 (60 files) / 0 |

No reported skips. Parameterized items included; generated examples and focused runs not added. [Branch](logs/base.txt), [P](logs/product.txt), [static, registry and focused output](logs/gates.txt); trailing spaces stripped. Static commands on both trees, in order:

```bash
python -m ruff check --config acceptance/ruff.toml orchestrator router wp2a_entry_point.py wp2a_fixture.py scripts/accept_local.py acceptance
python -m mypy --config-file mypy.ini orchestrator router wp2a_entry_point.py wp2a_fixture.py scripts/accept_local.py acceptance
python -m compileall -q orchestrator router wp2a_entry_point.py wp2a_fixture.py scripts/accept_local.py acceptance
```

Mypy uses project settings, not strict: untyped bodies and missing imports are not fully checked. Explicit first-party module classification avoids different lint results when Product modules are absent.

## Architecture, coverage and acceptance criteria

Read across each row for the responsible implementation and executable oracle. P-only tests live in the snapshot or explicit acceptance directory. The host supplies an already decomposed ParentRequest; no proof of natural-language decomposition or live dispatch.

| Boundary | Authority and flow | Executed evidence / required behavior |
|---|---|---|
| Ingress → DAG | P host.register → RequestRuntime.execute → OperationalMultiProviderSlice.execute_parent_request → dag | test_host_scope, test_dependencies, test_invalid_graph: caller isolation, immutable input, accepted prerequisite before dependent, conflict stops before reservation |
| Contract → selection | integration.SchedulerAdapter → router.scheduler.Scheduler.schedule | test_real_scheduler_integration, test_shared_quota_and_incompatible_candidate, test_one: selected model matches wire; incompatible pool/capabilities cannot substitute |
| Capacity → dispatch | Scheduler resource transactions via SchedulerReservationAPI → lifecycle claim → protected adapter/grants | test_last_slot: nine unknown holds, one running, second denied; one call, one grant use. test_pre_dispatch reserve and expiry: no call/use, no active hold. Claim fails below |
| Execution → acceptance | CliProxyApiAdapter → lifecycle → acceptance → task outputs/results | test_runtime.test_recovery: definitive quota rejection, bounded alternative, rejection against original criteria, auth, timeout/server unknown without blind retry. test_failed_settlement: consumed update abort leaves UNKNOWN. test_duplicate and test_replay_under_changed_route: no second side effect |
| Recovery | P router/recovery.py authorizes alternative Scheduler; pinned continuation is not fallback | test_recovery, test_tools: objective, provenance, grant, tool result, argument validation, revoked/unknown/repeated tool, cancellation and iteration stop. No interpreter/model judge |
| Budgets | slice checks deadlines and usage between steps | test_deadline_before_start no dispatch; test_terminal_boundaries host cancellation after start still consumed; missing usage cancels next task, malformed total unknown; test_grant_bound 0–3 calls exact, no active leakage. Cooperative deadlines, no hard input cap |
| Artifact ownership | P artifacts.relative/materialize → accepted output map | artifact_flow, boundaries, parent-path property and second-write OSError rollback. No proof against concurrent directory replacement; trust fresh private parent, consume accepted IDs only. Host owns directory retention and removal |
| Accounting/reporting | accounting.TokenUsage → AccountableTotal → aggregation; separate runtime usage map | test_system_boundary and test_aggregation, test_reporting, test_result_integrity: actual/estimate/unknown partition, rejection and incomplete evidence. Not a meter of upstream retries |

Suite inventory: 25 baseline test modules. Unit/property layer includes state, JSON, routing policy and reporting. Historical helper tests overlap (classification and fallback shape do not establish a dispatch); test_multiprocess implements its own SQL, and WP2A patches cannot alone establish the runtime. Integration adds real SQLite, transaction begin/SQL/commit/rollback/close injection, grant races, migration, durable keys, hook subprocess. Local E2E uses actual repository components and loopback mock HTTP. Hypothesis exercises policy, idempotency/capacity, contract selection, JSON, typed tools, mixed accounting and path rejection. Not exhaustive concurrency, crash, filesystem or network coverage.

Correction: TokenUsage accepted booleans, fractions, NaN and arbitrary status, or raised TypeError on text. Six failing cases before repair, now typed AccountingValidationError; valid status strings normalize, UNKNOWN keeps None. Together with the new approval race and aggregate property, eight focused items passed. No change to Scheduler or Product usage parser.

## Trusted integration contract

P `host.register(registry, resolve)` stores active requests by request ID, **not** caller. Use one private binding per authenticated principal/session; never share that closure globally or accept identity in arguments. For a shared process supply an authenticated dispatcher selecting a private binding outside model control. Only `{request_id: string}` crosses the tool boundary. Trusted approval UI/service stores immutable parent, run, tools, adapter factory, artifact root and grant references first, then `ApprovalInbox(private_db, principal, session).issue(request_id, run_id, expiry_unix_seconds)`. SQLite ≥3.35, private local file, trusted clock. Denial = no issuance. On resolution redeem atomically under BEGIN IMMEDIATE; expiry checked after lock. None means deny. Load by returned unique run, verify binding, construct fresh runtime and return `(runtime, parent)`. Commit before returning; failure afterwards spends approval, never restore or auto-retry. Unique keys/tombstones must survive restart. Six simultaneous clients yielded one winner. Grant consumption remains separate. Bind returned cancel callback only to that session; pending approval withdrawal, cancellation during resolution, identity middleware and crash reconciliation require host work. Do not rely on cancellation as an authorization check.

Inspected bundled `tools/registry.py` register:781 and dispatch:1020–1043. No literal run_approved_request in bundled Python search. Registry kwargs are not a trusted identity by themselves. Exercised a fresh real ToolRegistry with P host, actual approval store, scheduler and loopback adapter: denied absent ticket, executed once, refused replay. This is not a deployed plugin. From P with installed package available, isolated dependencies used after bundled binary import failed:

```bash
python -m pip install --target X:/hro-acceptance/data/runtime/deps pydantic==2.14.4 ruamel.yaml==0.18.16
HERMES_HOME=X:/hro-acceptance/data/runtime/product/data/runtime/host HERMES_ROUTER_DB=X:/hro-acceptance/data/runtime/product/data/runtime/host/test.db PYTHONPATH="X:/hro-acceptance/data/runtime/deps;C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8563.939.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent/" python -B -m pytest -q acceptance/installed_registry.py --tb=short
```

Validate next in a separately approved staging Desktop: install a trusted backend registration, enable only the intended toolset, bind two authenticated sessions, issue one ticket, check cross-session denial and simultaneous redemption, cancel before/during execution, restart and confirm no replay. Verify displayed status, accepted artifacts and database state with local adapter before any separately authorized provider test.

## Formal results

From `router/formal`, for each stem below: `E:/tools/temurin-21/bin/java.exe -XX:+UseParallelGC -jar E:/tools/tlaplus/tla2tools.jar -config $m.cfg $m.tla`. All exit 0; TLC 2026.12.16.022133. Logs in `logs/<stem>.txt`.

| Stem | generated / distinct / depth | enabled properties |
|---|---|---|
|DispatchFence|8668 / 3159 / 22|Capacity Bounded, UnknownFence|
|candidate_authorization_lifecycle|183 / 49 / 7|TypeOK, EligibleCandidatesValid, RegistrationNotEligible, ActivationRequiresAuthorization, RetiredNotEligible|
|contract_preserving_fallback|317 / 90 / 9|TypeOK, CapabilityImmutable, ModeImmutable, SelectedModelSatisfiesContract, FallbackPreservesContract, FallbackCountBoundedByFailures, FallbackChangesModel|
|resource_reservation_safety|14361 / 4617 / 9|TypeOK, CapacityRespected, ActiveReservationBounded, ValidStateTransitions, ActiveCountConservation|
|routing_eligibility|8041 / 1152 / 9|TypeOK, SelectedModelEligible, NoUnauthorizedSelected, RegistrationNotEligibility|

DispatchFence uses three requests and two shared slots. One definitive rejection enables one further send; ambiguity occupies a slot until authoritative reconciliation, then forbids further sends. Terminal stutter; no progress guarantee. Existing candidate, resource and eligibility configs disable deadlock checking for documented terminal states; fallback enables it. Minimal syntax experiments and alternate test configs excluded. Abstract models omit concrete SQL, wall clock, host races, priority partitions and full criteria payloads. Not Python proofs.

## Release dependencies in order

1. **High, Sealion** `test_partial_stream`: HTTP 200 content delta then EOF without terminal evidence. One grant and call, parent FAILED but CONSUMED. P cliproxy_adapter.py:356–409,547–577 returns completed invocation even without termination. Distinguish receipt from execution completion. Require valid terminal evidence; propagate ambiguous truncation as UNKNOWN through lifecycle, retain hold and prohibit fallback until reconciliation. If a protocol explicitly makes partial delivery definitive for accounting, require that evidence and separate incomplete execution status. No such rule established here.
2. **High, Sealion** `test_pre_dispatch[claim]`: abort UPDATE OF dispatched_at after reservation, no call or grant use, FAILED yet RESERVED instead of RELEASED. P lifecycle.py:535 and scheduler.py:653 onward. Hold may age out, not permanent. Add transactional compare-and-release only for a proven rolled-back own claim still RESERVED and unclaimed. Never release a concurrent winner or ambiguous commit. Rerun both failures and concurrent duplicate tests before integration.
3. **High, host owner** implement trusted binding, approval storage integration, cancellation, restart/reconciliation and safe retrieval as above. No Desktop session, external provisioning or provider consumption proven.
4. **Operational owner** reconcile [inventory and four matrices](intelligence.md), policy conflicts and absent qualification evidence. No advisory ranking authorizes a route. Run local and hosted gates against the final integrated hash, then obtain owner acceptance. Performance under real load, provider receipt, quotas and real-world quality remain unverified.

## Branch file manifest (relative to baseline)

Only `orchestrator/accounting.py` modifies an existing path. Other paths are additions.

```text
.github/workflows/local-acceptance.yml
acceptance/installed_registry.py
acceptance/product_checks.py
acceptance/ruff.toml
docs/acceptance/A.csv
docs/acceptance/B.csv
docs/acceptance/C.csv
docs/acceptance/D.csv
docs/acceptance/README.md
docs/acceptance/gateway.csv
docs/acceptance/intelligence.md
docs/acceptance/logs/DispatchFence.txt
docs/acceptance/logs/base.txt
docs/acceptance/logs/candidate_authorization_lifecycle.txt
docs/acceptance/logs/contract_preserving_fallback.txt
docs/acceptance/logs/gates.txt
docs/acceptance/logs/product.txt
docs/acceptance/logs/resource_reservation_safety.txt
docs/acceptance/logs/routing_eligibility.txt
docs/acceptance/observations.json
orchestrator/accounting.py
orchestrator/approvals.py
orchestrator/tests/test_system_boundary.py
router/formal/DispatchFence.cfg
router/formal/DispatchFence.tla
scripts/accept_local.py
```
