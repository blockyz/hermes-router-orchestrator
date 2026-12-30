# Latest CLI-only implementation checkpoint

[Current CLI checkpoint](CLI_COMPLETION_CHECKPOINT_2026-12-29.md): approved-project live CLI delivery SUCCEEDED (Run c0beab564ee0c7800eb0b1bbf1b600c6a12efdad48e0093eeb789691f5806001); authentication is working. Latest full suite: 924 tests plus 3 subtests passed in 245.51s, zero JUnit failures/errors. Ruff and configured Mypy63 passed. Exact-child join normalization and a capacity-release race have focused regressions; no admission rule was relaxed. Broad acceptance and publication remain incomplete. No Desktop testing. Sections below are historical snapshots, not current instructions or verdicts.

# Latest bounded continuation — 2026-12-29

See [route review and Main-last repair](PROVIDER_REVIEW_2026-12-29.md). Seven serial route diagnostic POSTs completed: three accepted, four unsuccessful, zero uncertain sends; no retries. Public xKiro catalogue: 148 IDs / 29 :free. Main dual-mode grant regression failed before fix and now passes; full repository suite excluding generated data: 904 passed plus 3 subtests. Ruff/Mypy/diff checks pass. Earlier claims below remain historical; no global registry activation, deployment or publication by this continuation.

# Product-completion mission authority · current

The owner now authorizes implementation, debugging, local execution and publication to origin/master. Canonical checkout only: X:/hermes-router-orchestrator. Create all new artifacts beneath this checkout; do not create external workspaces. Desktop UI waived; CLI is acceptance surface. Current selected model remains Main; simple tasks must use it directly, complex tasks must use eligible modes, >=5 RPM Agentic, pooled admission, safe parallelism, waiting, classified bounded recovery, eligible fallback then session Main, and per-task history. Preserve credentials/protected and permanently retired providers. Publication does not imply product acceptance. Resume by reconciling existing effects; no ambiguous replay.

# In-place acceptance checkpoint · 2026-12-29

## Authority and preservation

Current user authorizes product completion, in-place production Hermes Desktop testing and real quota use; no isolated Desktop required. No Git publication requested. Preserve current session model, credentials, protected/retired routes and unrelated sessions. Conservative initial live envelope: at most 3 managed Worker physical sends, serial, free unprotected routes only; no ambiguous replay. Additional scenarios need a checkpoint and reviewed remaining budget. This is a local test ceiling, not an assertion of provider headroom.

Repository X:/hermes-router-orchestrator; branch mission/router-operational-value-and-right-sizing; upstream origin/mission/router-operational-value-and-right-sizing; HEAD 39132db2d2ceebcbc23abb3ca8c0de5e2d04c654. Pre-existing modification docs/Mission-Supersession-Checkpoint-2026-12-28.md retained untouched. Historical X:/P0-HOST-CORE-GATE/MISSION_STATE.md is absent; no historical runs replayed.

## Observed preflight

- Installed Hermes v1.1.2, WindowsApps package 2026.8665.2170.0. Real Desktop observed via Computer Use, Hermes PID 9528, window 983568. Existing mission session remains working.
- `hermes plugins doctor advanced-router-orc --ci`: exit 0; import and registration passed, 1 tool, 2 hooks. Existing installed plugin bytes differ from repository; no installation changes yet.
- Registry E:/hermes/skills/model-routing-policy/registry.json SHA256 c19d00a781c50a4e341094de154cd02de20d8baaafc3e9ce388e2be9b2aacae2. 66 records; one managed binding (sealion coding, AGENTIC), stale operator allocation. No fresh capacity inferred.
- Read-only E:/hermes/advanced-router-runtime/router.db: 2 CONSUMED reservations, no unresolved reservations; host_runs/managed_sends/pool_calls absent. No managed send made this mission.
- `hermes config get` nonsecret fields: model.default=luna 6 oAuth, provider=custom, base_url=http://127.0.0.1:8317/v1; key_env unset. This differs from historical status and fails existing launch's cli-proxy-only check. Current session UI model Sol Xi; do not replace it or equate with configured default.
- Delegation attempt was NOT executed: fail-closed shell hook points to absent E:/hermes/router/hooks/pre_tool_call_enforce.py. No child launched.
- Bundled venv/Scripts/python.exe execution denied (exit126); source files readable. Avoid changing WindowsApps ACLs.
- Affected pytest command timed out at 180s after progress only: NOT a passing suite. No replay of live effects involved.

## Verification milestone (current tree, 2026-12-29)

- `python3 -B -m pytest -q --tb=short --junitxml=data/verification/acceptance-1229-full.xml`: exit 0, 888 passed and 3 additional subtests passed, 254.71 seconds. XML independently counted: 888 unique testcase identities, zero failures/errors. SHA256 ab30f8302eda5a7ee73bbbd52d9213f07ec67acce7060dc305b831b9d23c0d05.
- `python3 -B -m pytest desktop_router -q --tb=short --junitxml=data/verification/acceptance-1229-desktop.xml`: exit 0, 79 passed. This subset is included in the full suite, not additional coverage counts.
- `python3 -m ruff check orchestrator router desktop_router wp2a_entry_point.py wp2a_fixture.py`: exit 0. Mypy on orchestrator/router/entrypoint/fixture: exit 0, 32 source files; configured check_untyped_defs=False, not a strict whole-product type proof. Compileall on these targets plus desktop_router and git diff --check: exit 0.
- Matching installed Python host can execute from execute_code: payload/tools/python-3.14.9+20261021-win32-x64/python.exe with verified agent source and venv site-packages in child PYTHONPATH. `desktop_router/host_smoke.py`: exit 0; available/review/fallback, startup refusal, ledger/gate corruption, denied/direct/delegate containment, parallel ordinary-session isolation, unknown and removed/plugin controls completed. Responses and Worker wire were controlled, not live provider or Desktop acceptance. Existing delivery probe emits SessionDB deprecation warning.
- Real Desktop remains visible, PID 9528/window 983568. No composer submission, activation, restart or production mutation performed.

## Live preflight blocker

Two authenticated metadata GETs to 127.0.0.1:8317/v1/models returned HTTP 401: supported bare-custom resolution (one GET) and named configured Local (127.0.0.1:8317) resolution (one GET). Current execution made two metadata GETs total, both 401. No inference POST was made. Credential values were never printed or retained in evidence. The historical HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY is absent through get_env_value. The named local provider has a different declared key_env; resolution produces a nonempty credential but the proxy rejects it. Nonempty credential resolution and five passing mock tests do not prove authentication works. Do not deploy this candidate or refresh capacity to get around the refusal.

## CLI continuation authority

User supplied local proxy authentication and waived Desktop UI testing; CLI acceptance is now the requested surface. Authenticated inventory GET returned 200 with 79 aliases including sealion coding. Do not persist or print the supplied key. Candidate launch now accepts an explicit process-local KEY only at the fixed local endpoint; new regression failed before repair and all six proxy-binding cases pass after repair. Initial live envelope remains one Host planning request plus at most three serial managed Worker sends. Use existing enabled SeaLion binding only, with a newly bounded operator allocation, not an asserted provider balance. Preserve registry bytes and restore after bounded test; no global config or Desktop reload.

## CLI pilot reconciliation

Pilot cli-acceptance-1229-1798553393: one actual Host API call, 3182 input/2698 output tokens reported, final MANAGED_EXECUTION_UNAVAILABLE; zero Worker reservations or host_runs, source unchanged, registry restored. This is failed live acceptance, not success. The installed Host exposes this tool deferred behind tool_search/tool_describe/tool_call; existing gate disallowed discovery. Added bounded metadata-only discovery (exact tool, at most two rounds before dispatch); eight new regression cases and all 88 desktop_router tests pass. Next fresh b pilot permits at most four Host iterations (including metadata) and three total Worker sends; no original identity replay. It uses candidate packaged bytes in the real CLI host process without changing installed Desktop files.

## Live closeout (not accepted)

Seven fresh CLI-host pilots used the installed AIAgent and real SeaLion through the proxy: 12 Host API calls reported total; all failed to deliver accepted work. Per-pilot raw results remain in data/verification/cli-live-1229*/host-result.json. Pilot c spent three Host calls after a diagnostic wrapper omitted functools.wraps and broke Host phase signature inspection; this is harness failure, not provider/product evidence. Pilot e successfully performed tool_describe and generated a task graph, but encoded calls as a JSON string; pilot f reached the registered handler and was rejected for top-level legacy workspace instead of tasks. Pilot g generated a tasks graph but did not reach Worker. The remaining nested deferred-call/hook boundary is unresolved; do not widen authority or continue quota-consuming retries without repairing it offline first. These are Python CLI-host integrations, NOT executions of the public hermes chat command.

There were zero managed Worker reservations/sends: production DB still has exactly two historical CONSUMED reservations and no host_runs/managed_sends/task_history tables. All seven test sources remain unchanged. Registry SHA256 restored to c19d00a781c50a4e341094de154cd02de20d8baaafc3e9ce388e2be9b2aacae2. Temporarily synced 35 installed plugin/runtime files for fresh CLI discovery; all restored against backup manifest in data/verification/cli-installed-backup. Existing Desktop was never reloaded/restarted. No secrets persisted by the test runner.

Final affected checks: 89 desktop_router tests passed in 38.18 seconds, Ruff passed, git diff --check passed. Earlier 888-test full run predates these discovery changes; do not claim a full final-tree pass. Changes are candidate-only, not active installation. The bounded discovery helper and nested string-envelope reader need installed-host controlled regression before another live attempt. Final acceptance: FAIL/INCOMPLETE, authentication now works but real managed execution does not.

## Next safe action

Reproduce deferred tool_describe → tool_call (list and JSON-string calls) → native pre_tool hook → registered handler in a network-denied installed Host. Assert one Worker launch and all negative controls before another provider send. Repair within that boundary, then verify through public hermes chat rather than equating a programmatic AIAgent harness with CLI command acceptance. General-purpose agentic work, cold-absence Host enforcement and operational Registry remain unfinished. Do not label the current product complete.
