# CLI operator guide

See [current status](PROJECT_STATUS.md), [CLI evidence](CANONICAL_CLI_EVIDENCE.md) and [release gates](RELEASE_GATES_2026-12-30.md). Source commands below use the canonical checkout `X:/hermes-router-orchestrator`; the installed operator console described below does not require that checkout. No Desktop restart or test is needed. Do not copy credentials into commands or files.

## Mandatory acceptance surface

Use native Windows Hermes CLI through CMD/PowerShell only. Hermes Desktop is not the acceptance interface. Docker and WSL are not required, must not be introduced as prerequisites, and do not replace the Windows CLI evidence. The puzzle-brick project is only a Skill test fixture: implement its changes exclusively through explicit `/advanced-router-orc`, never by direct Main/subagent edits. The target is successful user delivery via native Hermes planning/tools/retry and Scheduler-qualified fallback, without Router-invented request, permission, token or workspace restrictions. See [current owner decisions](../note.md) and [native integration status](NATIVE_OWNERSHIP_GAPS.md) before using historical fixture commands below.

## Current native-path demo (synthetic, not live acceptance)

From the canonical checkout run `python3 scripts/native_cli_acceptance.py --review --controls`. A compatible bundled Windows Hermes installation is required. The runner creates a fresh disposable home under `data/verification`, exercises real `hermes.exe` through CMD with contained synthetic transports and retains commands/results/SQLite snapshots. It does not dispatch to live providers or change the normal profile. Python containment is not an OS sandbox. Inspect `result.json`: caller delivery can pass while semantic acceptance remains UNVERIFIED and settlement UNKNOWN. See [native checkpoint](NATIVE_INTEGRATION_CHECKPOINT.md).

For an already prepared qualified native route, the command shape is `hermes.exe chat -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Explain the supplied code and identify its edge cases."`. Unlike the synthetic runner, this may consume provider quota. Installation, route evidence, access and capacity must already be configured. Public native intake currently supports one AGENTIC Task; ONE_SHOT/HYBRID and authoritative recovery receipt integration remain open. The legacy commands and fixture controls below must not be read as general native request limits.

## Explicit Windows CLI use (legacy fixture lane)

Use `hermes.exe chat -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --auto Return 17 only"` in the intended home. `-s` explicitly loads the Skill; literal one-shot `-q` alone is not a reliable Skill loader. If `advanced_router_run` cannot be resolved, the Skill names `advanced-router-orc` and stops. Ask for installation or enablement if desired. This is a model instruction, not a Host interceptor. No additional installation test is required.

For local read-only history prefer `hermes.exe chat -s model-intelligence -t code_execution` and enter `/model-intelligence evidence_review MODEL_ID`, reviewing the local Python operation before approval. Default unattended policy may refuse Python. Do not relax your normal profile. Only in a trusted, already authorized environment use `hermes.exe chat -s model-intelligence -t code_execution -Q -q "/model-intelligence evidence_review MODEL_ID"`. Replace MODEL_ID with the recorded identifier. Group rows by recorded Provider and Task; look up the Run for admission, acceptance and usage. Do not paste credentials or private reports into prompts. The Skill uses local Python; no operator privileges. Normal Hermes inference may be needed to follow either Skill.

## Fresh offline synthetic public CLI acceptance

`python3 -B scripts/offline_cli_acceptance.py` and `python3 -B scripts/offline_cli_acceptance.py --extended`

This creates a new unique home under canonical `data/verification`, installs/enables the external plugin, starts the real installed gateway, and invokes actual `hermes.exe` through Windows CMD. Host/gateway/Worker Python transports are confined to controlled fixture endpoints; unapproved subprocesses are blocked; the extended MI test permits the contained local Python kernel and installed Worker. It does not use the default profile, retained test home, real provider credentials or real provider inference. This is not an OS sandbox. The runner refuses an existing output directory; inspect [exact evidence and limitations](MISSION_CLI_EVIDENCE.md) before use. Synthetic acceptance establishes plumbing only, not model reasoning quality or upstream capacity.

## Repository-contained acceptance installation

`python3 scripts/cli_acceptance.py`

This calls the installed `hermes config set` CLI and copies the candidate plugin/runtime and invocation skill to `data/runtime/hermes`. It deliberately selects SeaLion/local proxy for **this test home only**, bounds Host retries to one, disables outage recovery and fallback models. It does not provision registry evidence, capacity, project approval or credentials. It overwrites that test home's candidate files. Do not run against an active request. The bundled Windows layout is checked; unsupported installations stop rather than guess.

Set `HERMES_HOME` to the absolute checkout path `X:/hermes-router-orchestrator/data/runtime/hermes` in the invoking shell. Obtain the matching installed Hermes Python/dependencies through the tested `scripts.cli_acceptance.host_environment()` helper; simply changing HERMES_HOME does not reproduce its Python environment on every Windows install.

The tested public command shape is:

`hermes chat --provider custom --base-url http://127.0.0.1:8317/v1 -m "sealion coding" -t advanced_router -s advanced-router-orc --max-turns 4 --run-budget 200 -Q -q "/advanced-router-orc --allow-main --auto Return 17 only"`

Credentials must already be available through the authorized process environment/provider resolver. Do not paste tokens into arguments. Do not use `--ignore-rules` for Skill tests: it skips preloading. A failed/unknown Run must be reconciled, not resent.

## Other explicitly selected homes

`desktop_router/install.py` requires HERMES_HOME, refuses existing plugin/skill installations unless explicitly passed `--sync`, and copies the plugin, runtime, invocation skill and model-intelligence skill. `python3 desktop_router/install.py` is a file installation only; enable using `hermes plugins enable advanced-router-orc` with the **same explicit home**. It does not select Main, create approvals or certify routes. Back up and review an existing installation before any authorized sync. Do not change the user's normal profile implicitly.

## Registry and capacity are separate gates

The selected home's `skills/model-routing-policy/registry.json` must contain reviewed exact proxy aliases, active access policy, managed method/capability evidence and shared quota groups. AGENTIC requires tool capability and at least five effective RPM. A one-shot answer is not Agentic qualification. Disabled, protected and retired routes remain excluded; never turn exploratory diagnostic scores into approvals.

Fresh operator snapshot allocations must reflect a separately authorized local call envelope, with a source, observed timestamp, remaining calls, RPM and concurrency. Snapshot evidence expires after 300 seconds; cold CLI startup can outlast it. An explicitly reviewed `allocation_type:"rolling-local"` is instead a standing local rate/concurrency policy, not a claim of remaining upstream quota; current route/config projection and atomic ledger limits are still required. Never refresh an active request's allocation or use a new alias to escape uncertainty. Provider headroom is UNKNOWN unless independently observed. Shared groups coordinate aliases, not unrelated clients outside this ledger.

## Historical approved-project fixture controls — not native product policy

The following numbers and check_fix/project rules describe only the retained legacy fixture implementation. They are defects/adapter limits, not recommended production settings, native defaults or universal acceptance requirements. Do not use them to constrain the general native lane.

For large approved projects use `--run-budget 500` and verify the Gateway has loaded the synced plugin before dispatch. The managed window is 360 seconds (150 per large writer call, 100 for smaller siblings), subprocess 395, grant TTL 420, Host turn 480. These are ceilings, not capacity grants. After sync, restart the gateway when idle; do not interrupt a live session. Never replay an uncertain send.

Native Main retries remain Hermes-owned. On explicit managed turns `native_api` correlates observed API attempts by run and hashed request ID, separately from Worker task history. Missing tokens are NULL. Observer hooks cannot authorize a send or guarantee visibility into transport-internal retries. The Worker still uses a single-send transport, not Hermes native retry. `recover:true` enables same-run Scheduler fallback on eligible definitive failures, not retry of unknown effects. Operator projects remain a separate check boundary, not automatic inheritance of native directory rights.

For existing approved files the checked candidate can mix full file strings with arrays of `[old,new]` pairs. Each nonempty `old` must match exactly once after prior pairs in the same file. Every round starts from the immutable initial snapshot. Hashing, staged checks and final verification use the expanded files. This does not extend path or execution authority.

Review the trusted home's `router-projects.json` before sending. Each project ID binds absolute root, existing editable paths, immutable inputs, absolute executable argv checks and explicit `execute_generated_code:true`. Optional `max_output_tokens` is a positive SQLite integer per physical call (default 1024), not a Task-wide target. The grant also respects lower trusted registry row and capacity `max_output_tokens` limits. For a definitive managed Agentic `length` before any tool, without partial calls, one fresh admission can continue on the same route within iteration and time limits. A definitive repeated truncation can enter opt-in qualified fallback with original inputs, never partial drafts. Unknown sends and active tool sessions cannot migrate. This executes generated code with user privileges; staging is **not a sandbox**. No secrets or production data. Multi-file delivery is not globally atomic.

For a new Windows project, authorize an **absent** absolute `root` below a trusted exclusive existing directory, `create_tree:true`, `execute_generated_code:true` and nonempty `checks` in the same operator manifest. Omit `allowed` and `inputs`. This grants creation of a complete tree, not edits to existing roots. Only use trusted checks and an external sandbox for untrusted execution: argv approval does not isolate scripts, ambient filesystem or network. Keep credentials and sensitive output out of the checks. Relative slash-separated UTF-8 files (64 KiB each, 256 KiB total) are staged, checked, then rechecked against the submitted final mapping. No hidden components, device names, tilde aliases or case collisions. Only submitted files are published via Windows no-replace directory rename, not check byproducts. A concurrent destination or policy change blocks delivery. This mode does not authorize deletion, renaming existing files or automatic registration.

The planner supplies `task` and `contract` only. `contract.tasks` contains exactly one criterion per child. Project children contain `workspace:{"project":"approved-id"}`, never `deliverable` as well. `recover`, `parallel` and `wait` belong inside `contract`. Only the literal --allow-main grants Main fallback permission, and normal eligibility still applies.

## Evidence and recovery

The active home's `advanced-router-runtime/router.db` records host_runs, task_history, reservations and managed receipts. Inspect using `/model-intelligence {"inspect_run":"<run_id>"}` or `{"latest_run":true}`. Inspection includes a finite-code `diagnostics` summary with counts, admission blockers and next action, without copying raw error text. `PROHIBITED_UNKNOWN_OUTCOME` / `RECONCILE_WITHOUT_REPLAY` means preserve exposure and obtain authoritative reconciliation; it never authorizes a resend. No accepted output is substituted for a failed managed turn. NULL report or uncertain dispatch means no replay. A CONSUMED reservation means local accounting, not accepted content. For the legacy project fixture only, delivery requires passed check_fix, matching final candidate, guarded file delivery and Host receipt validation; general native acceptance follows its Task criteria, not check_fix. Preserve rejected outputs and errors; do not grade them as successful transport alone.

## Installed trusted operator console

Both installers package the unchanged trusted console and its runtime. With the intended `HERMES_HOME` and compatible Hermes Python/dependencies, run `python3 -IB "$HERMES_HOME/plugins/advanced-router-orc/runtime/scripts/router_operator.py" <operation> <version_id>` in an interactive terminal. The installed console resolves its adjacent installed runtime; the source checkout is not required. From the canonical checkout, `python3 -IB scripts/router_operator.py <operation> <version_id>` remains supported. Supported operations are `approve_version`, `activate_version` and `rollback_to`. Review the displayed diff and type the exact requested confirmation. Never execute operator changes through chat/Skill input or pipe approval text to stdin. No activation is implied by installation or a passing test.

## Repeatable offline verification

Set TMPDIR/TEMP/TMP to a directory under checkout `data/verification`, then run:

`python3 -B -m pytest -q --ignore=data --tb=short`

`python3 -m ruff check desktop_router router orchestrator scripts/cli_acceptance.py scripts/host_delivery_probe.py`

`python3 -m mypy orchestrator router wp2a_entry_point.py wp2a_fixture.py`

`git diff --check`

Generated third-party tests under data are not repository tests. Controlled fixtures and green offline tests do not establish live provider reliability, >=5 measured RPM, balance, production activation or Product Complete.
