# Mission 2 — installed Python staging verified, not Desktop activation

Branch `mission/staging-integration-readiness`. After fetch, local and remote previous mission head e29a63e625ff748945f5dee19afad671e019ecb1 tree 85e5722aa39685bfdebda299f2739c63e0fea604, parent 68422730e49e351024a2a2bc4beb26d2923cf26d tree d2bc2aacf9beae190506e500f6a262a75dbcb804. Tested implementation 159d13786bb6a9f9b28e055f93ec5c7be2154aa8 tree 9be413b700931ef6640b325a6e9fd0c73e3a666e. Evidence-only child: `git log -1 --format='%H %T'` at delivery. Main e1c1540815bd740be42e38b4c322a209fb3d299d.

## Repeat from X:/hermes-staging/workspace (Git Bash, Windows, Python 3.14)

```bash
mkdir -p ../tests ../tmp
export TMPDIR=X:/hermes-staging/tmp TEMP=X:/hermes-staging/tmp TMP=X:/hermes-staging/tmp HERMES_HOME=X:/hermes-staging/tests PYTHONDONTWRITEBYTECODE=1; export HERMES_ROUTER_DB=X:/hermes-staging/tests/router.db NO_PROXY="*";
python staging/launch.py "C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj/app/resources/agent-payload"
```

Use matching installed package path if updated. Launcher creates a fresh sibling run; do not run host.py directly or with optimizations. [Commands, exit codes and diagnostics](commands.log) include verification from this checkout: 151 focused, 725 full plus three subtests (overlap, not additive), Ruff, Mypy (69 files under existing policy), compileall. No hosted CI or TLC rerun: no change to formal models or dispatch state machine.

## Scope and trust

Final run `X:\hermes-staging\run-kjzuylii`: home/config.yaml (JSON subset), staging-only command consent, profile, tmp, logs and one subdirectory per case. [Success bundle](success.json) includes explicit paths, exact synthetic options, provider file, publication and handler JSON. No live config import. Trusted private fresh directories, single writer, immutable inputs during a request, trusted host/principal and local catalog; no protection against malicious local writers. No discovery or provider health claim. Publish from explicit bound inputs, replace atomically, re-publish after changes; never reuse aged evidence (300 s). wp2a_fixture initializes/migrates fresh databases. Each case uses one candidate model and its own approval.db and router.db. No cross-case shared eligibility.

The installed ToolRegistry does not automatically invoke hooks. The host registers stage_request, calls the installed pre-tool dispatcher with a host-owned delegate_task envelope, then dispatches run_approved_request through a private installed registry only if allowed. No native delegation, main inference or standalone ask_model_once execution. Both matchers run the candidate script; missing script separately blocked. Installed manager rejects overlapping callbacks, so serialize that step and race the two redemptions after it. NORMAL grants are consumed by protected dispatch, not twice. RESERVED controls are hook-only, one scoped single-use grant per run, not proof of arbitrary multi-grant replay deduplication. Main exemptions and unrelated calls checked for no block/modification.

## Observations

[27 cases](matrix.json), [eight received requests](http.jsonl), [eight socket connections](network.jsonl) only to 127.0.0.1:44192. Python audit guard restricts staging process and hook socket destinations; not OS packet capture. [Receipt](receipt.jsonl) checks committed marker and grant before response. [PRAGMA observations](db.jsonl): PID, main file, grant counters, reservation rows; runtime host 9132 and hook 14676 both saw success:success consumed with one grant. SQLite instrumentation wraps real connects without changing decisions. Matrix reservation columns: status, dispatch time, key, actual_usage, accounting_confidence. Approval is spent flag; [] means absent. Null means not available, not zero. Runtime reports 15 actual tokens for success; quota rows independently retain null/UNKNOWN, not a billing ledger.

Success, concurrent and stream passed. Invalid completed tool output and wrong content rejected after execution. Conversation.prepare validates the entire authorized batch before continuation and rejects duplicate IDs, bad schemas and incompatible finish reasons. Cancellation during HTTP stops further work, not completed settlement. Timeout after receipt (expected WinError 10053 on delayed server write) and unfinished stream retain UNKNOWN_OUTCOME with fence, no fallback or replay HTTP. Reconcile explicitly only with authoritative evidence. Claim abort, invalid grant and zero output allowance released without dispatch; other denials sent nothing.

## External synchronization

Read-only source `E:/hermes/skills/model-routing-policy/scripts/sync_models.py` (normalized LF SHA256 43ce3cfe38728e10f657c6daad3b30789cf9a2b1dfbb56a988683b50edbed3bd). Copy to a disposable scripts/ directory; from its parent `git apply --check X:/hermes-staging/workspace/staging/external.patch` then `git apply X:/hermes-staging/workspace/staging/external.patch`. Both succeeded under X:/hermes-staging/external. Put checkout on PYTHONPATH, bind fresh staging inputs, use only patched eligible_routes with an explicit registry and disposable writer. The external check in commands.log extracts only those two functions from the patched copy with a failing test writer; update run path on reproduction. No production execution. Do not invoke legacy main (discovery and registry mutation), activate backend or use live credentials. Patch propagates command errors, not transactional rollback of two CLI writes. Re-publish before admission after any approved config change.

## Boundaries

Installed hermes_cli/main_desktop.py:1906,1923–24 describes persisted profile and second launch focusing existing window. No proven separate Electron instance; did not launch. Bundled executable returned WinError 5, so used absolute Python in success.json with installed agent source and packages. Optional A2A native DLL registration and requests charset warnings in log; neither dependency was required for tested registry/hooks. No production activation, provider qualification, merge or Phase 4.
