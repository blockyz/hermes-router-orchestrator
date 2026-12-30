# Canonical CLI evidence — 2026-12-30

[Current explicit Skill evidence](SKILL_CLI_VERIFICATION.md) and [operator commands](CLI_OPERATOR_GUIDE.md) supersede all following historical results and recommendations. No cold Host refusal or native conversation restoration gate.

## Current synthetic CLI evidence

The historical audit below remains baseline-specific. Current mission added and executed a new public `hermes.exe`/Windows CMD synthetic acceptance runner with fresh plugin installation, real contained gateway and isolated Worker propagation. See [current CLI evidence](MISSION_CLI_EVIDENCE.md) for exact commands, Run IDs, sends, assertions, packaging parity and unexercised scenarios. This supersedes the historical statement that no offline public runner exists, but does not turn its old NOT RUN cases into PASS or establish live-provider qualification. Compatible plugin remains an accepted external prerequisite; no Host-owned replacement gate is required or implemented.

## Verdict and scope

**Public managed-chat acceptance: NOT RUN in this verification.** No existing public-chat acceptance was found that demonstrably confines inference to an offline synthetic transport. The existing public helper targets the local provider proxy; loopback address alone does not make it offline. No provider request, replay, installation, activation, credential lookup, or normal-profile/configuration change was performed. Product Complete is not established by this report.

**Measured now:** retained ledger inspected read-only and unchanged; actual public CLI metadata commands exit 0; 11 focused offline tests pass. **Retained evidence:** the prior 967-case XML and installed Host output were inspected, not rerun or relabelled as current public CLI acceptance.

Source checkout: `X:/hermes-router-orchestrator`, branch `master`, upstream `origin/master`, HEAD **`1a8ce89492efba83ccb32bb8350fda8abbac2a23`** throughout this verification. Local tracking comparison returned `0 0` ahead/behind; no remote publication was attempted or independently revalidated here. A stale prunable worktree registration was observed and left untouched; no second checkout was used.

Disposable evidence directory (not a source checkout):

`E:/hermes/cache/scratch/canonical-cli-20261229T234812Z`

Verification began `2026-12-29T23:48:12Z` (2026-12-30 Iran local date). `preflight.json` records the pre-effect checkpoint, baseline, executable and ledger digest. `commands.json`, `source-hashes.json`, `baseline-source-match.json`, `artifact-hashes.json`, and `summary.json` retain machine-readable supporting evidence. Scratch artifacts are subject to cache expiry; essential results and hashes are retained below.

Parallel canonical-documentation edits appeared during this work. They were preserved and not edited by this verifier. This report is bound to the named source/test files, not a claim that the concurrently changing whole tree passed a release gate. Only this document is owned by this task.

## Retained mission state and effects

Read `note.md`, `docs/PROJECT_STATUS.md`, the dated CLI completion checkpoint, CLI operator guide, release crosswalk, verification plan, product-validation protocol and ignored `data/verification/resume-1230` checkpoints/output. The former `X:/P0-HOST-CORE-GATE/MISSION_STATE.md` is absent; no state was fabricated there. Current canonical guidance now resumes from `note.md` instead.

Read-only SQLite URI used:

`file:///X:/hermes-router-orchestrator/data/runtime/hermes/advanced-router-runtime/router.db?mode=ro`

The connection also set `PRAGMA query_only=ON`. `PRAGMA database_list` resolved `main` to that exact checkout-contained ledger. Queries selected reservation status/counts, logical identifiers, null-report identifiers, the known failed report's finite outcome fields and delivery count; no credentials, raw context or unrelated chat content were exported.

| Observation | Measured result |
|---|---|
| `quota_reservations` by status | 16 `CONSUMED`, 1 `UNKNOWN_OUTCOME` |
| `host_runs` | 17 rows, 1 null report |
| Unresolved reservation | `4533d46b-e4f` |
| Unresolved Run | `32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff` |
| Recorded dispatch timestamp | `2026-12-29T21:26:12Z` |
| Known failed report | `FAILED`, parent not accepted, one model call, `UNKNOWN_OUTCOME` settlement |
| Delivery rows for that Run | 0 |
| Null-report Run, retained untouched | `c59e44310c16cf06ac722e312b82d30e2344fe42bdd4f6bc0d3aac33758c1b8c` |
| Ledger SHA256 before and after all checks | `9a79c7e192e5a75dbbcf14f08d0e08e98a3273ff79cec9d4c0f5e24ed9e3b723` |

The retained `hybrid-cli-observation.json` records CLI exit 1, `MANAGED_EXECUTION_UNKNOWN`, first-send timeout after 100.095141 seconds, dependent task blocked and no accepted output. Current ledger inspection agrees with the retained uncertainty; it does **not** establish upstream completion or permission to settle/retry. **Replay remains prohibited; next action is authoritative reconciliation without replay.** A `CONSUMED` row proves local settlement, not accepted content or provider billing. This read-only pass does not prove that every historical Host inference is reconciled, nor that no unrelated process exists; no new inference was launched here.

## Actual entrypoints and why the existing acceptance was not sent

| Surface | Source trace | Evidence boundary |
|---|---|---|
| Public CLI | Installed `hermes.EXE` → `hermes_cli/main.py`; `cmd_chat` at lines 1392–1418 distinguishes gateway launch and classic CLI. Lines 1477 onward import `cli.main`. The installed source explicitly describes classic `-q/-Q` as gateway-backed. | Actual launcher metadata ran; chat/gateway inference did not. A direct Python agent call cannot prove this path. |
| Existing public acceptance provisioning | `scripts/cli_acceptance.py:11–27` copies the invoking environment and targets `127.0.0.1:8317`; `:30–56` writes settings and copies plugin/runtime files into fixed `data/runtime/hermes`. | Not executed. It is provisioning for a real local proxy, not a self-contained offline acceptance scenario, and would overwrite retained test-home files. |
| Provisioning regression | `desktop_router/test_cli_acceptance.py:7–29` substitutes `subprocess.run`, redirects `HOME` to a fresh pytest directory and asserts retry/recovery bounds and installed file bytes. | Fresh PASS proves the provisioning contract under mocks, not execution of `hermes config set` or public managed chat. |
| Installed Python Host harness | `desktop_router/host_smoke.py:9–43` installs into a temporary home and invokes `scripts/host_delivery_probe.py`; probe `:24–31`, `:94–96`, `:130–147`, `:323–328`, `:387` patches socket/HTTP/Worker boundaries and invokes `AIAgent.run_conversation` directly. | Retained output inspected only. Scripted Host contracts/responses and synthetic Worker transport are not native public CLI planning or live providers. Not rerun because this task forbids installation/config changes. |
| Restart harness | `scripts/isolated_sessions.py:9–15` runs the same direct Host probe in fresh processes for available/resume. | Source inspection only. Not a public CLI restart proof. |

Safe current path is the measured metadata commands and existing synthetic tests below. A new public managed-chat acceptance would require an already reviewed harness that encloses **all** Host/gateway/Worker/fallback egress, uses a wholly new disposable home/database/session/turn identity, starts no existing proxy, supplies only synthetic routes/capacity, and verifies CLI stdout plus durable acceptance/delivery. No such existing public-chat runner was found among the repository scripts/tests inspected. Implementing one or permitting isolated installation is outside this file-only task; no weaker direct-agent result is substituted.

## Fresh commands and measured results

Installed executable and runtime resolved on this machine:

```text
PAYLOAD=C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload
HERMES=$PAYLOAD/bin/hermes.EXE
HOST_PYTHON=$PAYLOAD/tools/python-3.14.9+20261021-win32-x64/python.exe
SOURCE=$PAYLOAD/hermes-agent
DEPS=$PAYLOAD/venv/Lib/site-packages
EVIDENCE=E:/hermes/cache/scratch/canonical-cli-20261229T234812Z
```

These are literal resolved paths, not inferred installation locations. Metadata commands were launched with `subprocess.run`, `cwd=EVIDENCE`, capture of stdout/stderr and a 60-second timeout. Environment inheritance was restricted to `SYSTEMROOT`, `WINDIR`, `PATH`, `COMSPEC`, `PATHEXT`; `HERMES_HOME`, `HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, `TEMP`, `TMP`, `TMPDIR` were set to fresh `EVIDENCE/metadata-home`; `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`, and `PYTHONPATH=SOURCE;DEPS` were explicit. No provider key/proxy variables were copied.

```text
"$HERMES" --version
"$HERMES" chat --help
```

Both exited **0**, stderr empty. Version output: Hermes Agent **v1.1.2 stable**, Python **3.14.9**, OpenAI SDK **2.54.0**. Help returned 7,173 characters of usage. Raw output: `public-version.stdout/.stderr`, `public-chat-help.stdout/.stderr`.

Limitation: installed `_startup_fast.py:293–303` shows `--version` can perform a passive update check. These metadata commands are **not an egress-containment test**; no packet/socket audit was taken. They submitted no model objective and prove no provider dispatch, managed acceptance, or gateway readiness. No claim of zero metadata network activity is made.

Focused offline command, run from the canonical checkout using the terminal's existing Python (POSIX environment assignment syntax through Git Bash):

```bash
HERMES_HOME='E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/tests-home' HERMES_ROUTER_DB='E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/tests-home/router.db' TEMP='E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/tests-home' TMP='E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/tests-home' TMPDIR='E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/tests-home' python3 -B -m pytest -q -p no:cacheprovider --tb=short --basetemp=E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/pytest-temp --junitxml=E:/hermes/cache/scratch/canonical-cli-20261229T234812Z/focused.xml desktop_router/test_cli_acceptance.py tests/test_run_diagnostics.py
```

**Exit 0: 11 passed in 7.85 seconds.** Independent XML parsing: 11 unique `(classname,name)` identities, zero failures/errors. XML SHA256: `2a25feccdbec6cad9743b18e6bac607516d9d2443c18f5b5c7588356b50bb9ec`.

Interpreter actually used by that successful command: `E:/hermes/tools/python-3.14.9+20261021-win32-x64/python3.exe`, Python 3.14.9, pytest 9.2.0. One provisioning regression plus ten diagnostic parametrized cases; diagnostic subprocesses use `-IB`, synthetic SQLite reports and before/after database hashes. Coverage includes finite terminal statuses, actual `unknown-outcome` vocabulary, UNKNOWN fencing despite terminal labels, missing evidence and no raw private payload in diagnostics. This is not a whole-suite, provider or public-chat result.

Two preceding focused attempts under bundled `HOST_PYTHON` failed **exit 1, `No module named pytest`**, including retry with explicit installed dependencies. These failures are retained in `focused.stdout/.stderr`, `focused-retry.stdout/.stderr`, `commands.json`; no packages were installed. The existing terminal Python successfully exercised the same two test files. Its successful result is recorded in `focused-terminal-result.json` and the XML, not attributed to bundled Python.

## Baseline binding and retained evidence

The seven inspected script/test source files have baseline-identical contents; `desktop_router/host_smoke.py` and `desktop_router/install.py` differ only in checkout CRLF versus Git LF bytes. Selected raw working-file SHA256 values:

| File | SHA256 |
|---|---|
| `scripts/cli_acceptance.py` | `82fa2ecef7499532a0953224bdfbc0e086a3fa3babf21eed4228278e3c4c77ad` |
| `scripts/host_delivery_probe.py` | `7ddbcf74b4b558e6f2c0d18b2e2625034adb5267e852b1425e392bd63827f079` |
| `desktop_router/test_cli_acceptance.py` | `b6d497bfee768356479338dbbace2807465642e36315d7805249b1d23ce45da6` |
| `tests/test_run_diagnostics.py` | `0eaeca62380d3143491f851dff3757ac79c916a9c22b6b650ec25ea08c06f38d` |
| Installed `hermes_cli/main.py` | `2498dc2563e4a7fb8aa6f3936c8e6774a52488ab706ba66e12bf9469527608bb` |

Retained `data/verification/resume-1230/master-final.xml` was independently parsed now: **967 unique cases, 0 failures, 0 errors**, SHA256 `ebbf74d96e615f9b1aed28cf43f59608da697677447c50fb32f0ca6bff868eff`. Its associated checkpoint reports three additional subtests and 247.98 seconds; those quantities are retained historical runner claims, not 970 independently counted XML cases or a fresh run. The checkpoint binds that release to implementation `d461934c3d31da99ac0ec25e2f7492a664ecb9ae`; current HEAD adds documentation closure. Retained `master-installed-host.txt` contains synthetic discovery, nested-call, success, fallback, denial, UNKNOWN, ordinary-session and removal results plus a deprecated SessionDB warning. That text is direct installed Python Host evidence, not public `hermes chat` evidence.

No live fallback/overlap/hybrid success, upstream available capacity, model quality score, production readiness or numerical reliability confidence is inferred. Owner-accepted provider-access limitations remain separate from deterministic implementation validation. No commit/push was performed by this task.
