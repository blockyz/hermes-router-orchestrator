# Public Hermes CLI synthetic acceptance — 2026-12-30

## Outcome and authority boundary

**PARTIALLY VERIFIED product acceptance; synthetic public CLI execution works.** Actual installed `hermes.exe` was invoked through Windows `cmd.exe`, with a new checkout-contained home and the repository external plugin installed/enabled. No Host-owned replacement managed authority was built. No Desktop/UI, default `E:/hermes` profile, retained `data/runtime/hermes`, credentials or real Provider inference were used or changed. Scoring implementation was not changed or qualified by this task. Product Complete is **NOT ESTABLISHED** by these checks.

Intake: canonical `X:/hermes-router-orchestrator`, `master`, upstream `origin/master`, HEAD `9e537b4ef7df43755a20bd68620fb78cf0e1cddd`. No commit/push by this task. Other concurrent task changes are outside this report.

## Final merged-source rerun and lint repair

After recovery/scoring work was merged, repaired only these CLI harness files: restored sorted `Path` imports, removed unused imports, converted keyword-only `dict(...)` constructors to equivalent literals, and made subprocess `check` explicit. The two `dict(response, ...)` calls intentionally remain shallow-copy-plus-overrides, not empty literals. No lint suppressions or runtime changes were added. The normal gateway tree stop keeps `check=True` to require successful cleanup; emergency-finally stop uses `check=False` and records its result.

Executed final commands:

```text
python3 -m ruff check scripts/offline_cli_acceptance.py scripts/offline_cli_guard.py tests/test_offline_cli_acceptance.py
python3 -B -m pytest -q -p no:cacheprovider tests/test_offline_cli_acceptance.py desktop_router/test_cli_acceptance.py --basetemp=E:/hermes/cache/scratch/mission-cli-merged-tests --junitxml=data/verification/mission-cli-merged-focused.xml
python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/mission-cli-merged-parity
```

Results: lint **All checks passed**, focused **5 passed in 1.20 s**, final complete public-CLI harness **exit 0 / all 11 assertions passed**. New evidence is `data/verification/mission-cli-merged-parity/`; prior `mission-cli-final` evidence below remains valid historical execution, not the final merged-source binding. Final run has 24 command records, **145.636 s** summed command durations plus the separate 25-second gateway startup wait. **44 packaged files matched source at install AND an independent post-run hash comparison found zero mismatches against the current merged checkout.** SQLite integrity is `ok`. Containment counts remain 33 process guards, 5 Worker wrappers, 4 Python probes, 12 redirected connections, 8 blocked DNS and 53 blocked native spawns. Ordinary/auto-direct/managed/dependency/parallel/fallback outputs remained exactly as in the table below, including the expected denied exit 1. No new live qualification is inferred.

Final merged-source Run IDs:

|Case|Run / status|
|---|---|
|Auto-direct|`f0b27cc7878d91ff9f0a2a178272a9736c37728bdbed87ff4a55fd53fbdb1d01` / UNVERIFIED|
|Managed|`3bda8d06fb32a04e4576b652d84b223d8b0c47de1021a27e9d3098ebcd4dac5b` / SUCCEEDED|
|Dependency join|`04e82ce8e35c4d63d3428dc835fe7c2462959a1abea3df09dc6db520171db3f7` / SUCCEEDED|
|Parallel|`fddd8e34427ff5591631ee24404bf69ca8b66cba0989db8d7676ce0e01392f28` / SUCCEEDED|
|Fallback|`0a38fe111e66ee3834c85832fc31afbeb1323160cfc562b0ec4624b5f981ee73` / SUCCEEDED|
|Denied|`a9eeb8452c01761490ab11b3314b079da17674874654288612c51e4372bda0d0` / BLOCKED|

Parent still owns full regression and publication; Product Complete is not claimed here.

## Reproduction and evidence

Executed from the canonical root:

```text
python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/mission-cli-final
```

Harness exit **0**. It refuses an existing output directory or output outside canonical `data/verification`. A rerun requires a NEW output directory (omit `--output` for a unique one).

Evidence: `data/verification/mission-cli-final/`:
- `commands.json`: exact executable/CMD strings, individual exits and elapsed times; 24 records including gateway PID/start. Summed measured command durations **164.519 s**, excluding the explicit 25-second gateway startup wait and shutdown overhead.
- `*.stdout`, `*.stderr`: unmodified captured command outputs.
- `parity.json`: **44 source/package files byte-equal** at install time, with SHA256, including plugin/runtime modules, invocation skill, MI skill/worker and trusted operator console. No installer change was necessary.
- `http.json`: controlled endpoint request observations (only synthetic prompts/tool payloads; no authorization headers); model identities distinguish Main planner versus tool-free Worker calls. Model-less auxiliary POSTs are retained, not hidden in inference totals.
- `containment.jsonl`: process IDs, guarded startup, blocked DNS/native processes and Worker redirect records.
- `*-ledger.json`: read-only full SQLite table snapshots after each case, including host Runs, Tasks, Attempts/receipts, grants, sends, task history and settlements.
- `verified-summary.json`: independently reconstructed case IDs, outcomes, selected routes and accounting. SQLite `integrity_check=ok`.

Public launcher used (installed dependency, unchanged):

```text
C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/bin/hermes.exe
```

The current bundled public CLI is a **gateway client**, unlike the older retained direct-Host evidence. The harness starts the real gateway explicitly, rather than mocking that ownership boundary:

```text
cmd.exe /d /s /c ""<above hermes.exe>" gateway run --sessions-only --listen 127.0.0.1:<fresh-gateway-port>"
```

The gateway and CLI both receive the fresh `HERMES_HOME`, clean environment and containment injection. The gateway process tree is terminated before dependency controls; no persistent service/task is installed. `--sessions-only` avoids messaging/cron execution. Gateway startup source remains the installed dependency, not an alternate source checkout.

Representative exact successful managed public command (full quoted form in `commands.json`):

```text
cmd.exe /d /s /c ""C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj\app\resources\agent-payload\bin\hermes.exe" chat --provider custom --base-url http://127.0.0.1:63347/v1 -m "sol xi" -t advanced_router --ignore-rules --max-turns 4 --run-budget 200 -Q -q "/advanced-router-orc --allow-main Return 17 only""
```

The endpoint emits explicitly **synthetic** OpenAI-compatible streaming planner tool calls and Worker responses. The generic natural-language prompt deliberately does not prove model planning quality; graphs, criteria and outputs are fixture-authored. `sol xi` is the isolated test session Main, not a change to another session or universal default. Synthetic token usage numbers exercise accounting semantics, not actual model billing.

## Seven public chat controls: all asserted outputs/exits passed

|Case|Exit / duration|Observed result / inference calls|Durable Run|
|---|---|---|---|
|Ordinary|0 / 11.711 s|`17\n`; one Main call, zero Workers; no managed ledger before managed use|ordinary session only|
|Auto-direct|0 / 10.640 s|`17\n`; one Main call, zero Workers; durable `main_direct`, status **UNVERIFIED**, usage UNKNOWN (not independently accepted Worker output)|`a0f2bcc8b9e87122137a8ef12af1568611e875bc6c57b71805339eca087411bd`|
|Managed ONE_SHOT|0 / 14.034 s|`17\n`; Main → Specialist `z`; SUCCEEDED, accepted, CONSUMED, fixture usage 11 input + 7 output|`3bff312fd37af8b028c9585f2abc29bb6b462aec4fdd14ab503c086afcea2db5`|
|Dependency join|0 / 12.376 s|`ALPHA\nBETA\n`; Main + two `z` sends; beta depends on alpha; accepted join; 36 fixture tokens|`49315acddf1bed5506b86bc7d38c302698172adc64d898b1f53f94f1d01f0d84`|
|Parallel-safe text branches|0 / 12.003 s|same accepted join; logical width 2; two independently admitted `z` sends; not measured physical overlap|`9e3d4e80f75db422f9bddba884e3813785865fcfd46c48ae6f8257d23175aed1`|
|503 → authorized Main last|0 / 12.769 s|`z` 503 retained/CONSUMED, then `sol xi` Main-worker success/CONSUMED under unchanged exact criterion. Overall usage UNKNOWN, known successful 18 tokens retained, failed usage not zeroed|`511f4b517d45325d646b0aa78e679341542af8c0fd21428c6167d40c93666bbc`|
|Denied Provider intersection|1 / 12.571 s|`MANAGED_EXECUTION_UNAVAILABLE\n`; one Main planner call, **zero Worker inference**; BLOCKED|`725453adffdd18d4ba64308ff8d939c6ee42efa0228ca47e66c3667c429d8950`|

The fallback fixture includes `a`, but Scheduler rejects it as `unknown_execution_mode` under actual provider/method policy. Therefore this is proven **qualified Specialist exhaustion → Main last**, not a fabricated `z→a→Main` chain or a next-Specialist success. All route-capacity/evidence entries explicitly say synthetic fixture; they are not live qualification.

## External dependency diagnostics

Executed through the same actual public executable/CMD, on the fresh home, with gateway stopped before mutations. Four diagnostic assertions passed (11 total assertions including seven chats):

- `hermes.exe plugins list --no-bundled --plain`: exit 0, `enabled user 1.0.0 advanced-router-orc`.
- `hermes.exe plugins disable advanced-router-orc --force`, followed by list: both exit 0, list says `disabled`. Re-enable exit 0.
- Temporarily move only the disposable plugin outside the discovery directory; `plugins info advanced-router-orc`: exit 1, `No plugin named 'advanced-router-orc'...`.
- Temporarily replace only the disposable plugin registration with an explicit synthetic API-error exception; `plugins doctor <fresh-plugin-path> --ci`: exit 1, `ERROR: Plugin registration failed: SYNTHETIC_INCOMPATIBLE_PLUGIN_API`, zero tools/hooks. Original bytes restored afterward.

These are **dependency diagnostics**, not alternate managed dispatch authority or proof that missing-plugin chat is fail-closed. The incompatible test simulates an API/registration failure, not a real installed version conflict. No cold missing-plugin chat is credited.

## Egress containment and limits

`scripts/offline_cli_guard.py` is a test-only Python transport guard, not product code, a security sandbox or an OS firewall. It is injected by disposable `sitecustomize` before Hermes imports; `asyncio` is preloaded first to avoid the bundled interpreter's partial-import interaction. The actual public EXE remains the ingress. Host and gateway sockets permit only exact synthetic HTTP/gateway ports and stdlib private socketpairs. Real `127.0.0.1:8317` is **never allowed**: Worker connections to that fixed production address are rewritten to our controlled fixture port. All other connects/DNS/datagrams/native subprocesses are rejected. Isolated `-IB worker.py` cannot discard the guard: the test wrapper explicitly installs it before running the unchanged installed Worker. Selected isolated Python capability probes are similarly wrapped. No arbitrary shell/native tool execution is exercised.

Observed final run: **33 guarded process starts, 5 contained Worker subprocesses, 4 contained Python probes, 12 redirected Worker inventory/inference connections, 8 blocked external DNS attempts, 53 blocked native subprocess attempts**. DNS attempts to `hermes-agent.nousresearch.com` and `hermes-assets.nousresearch.com` were blocked. Socket-level rules also reject unrelated loopback endpoints; merely using loopback was not treated as offline. No real Provider traffic was sent. This claim is scoped to the exercised Python transports and blocked native spawns, not malicious native-library bypass resistance.

## Focused regression

```text
python3 -B -m pytest -q -p no:cacheprovider tests/test_offline_cli_acceptance.py --basetemp=E:/hermes/cache/scratch/offline-cli-focused-1230 --junitxml=data/verification/offline-cli-f3bbc22e8a39/focused-final.xml
```

Exit **0**, **4 passed in 1.60 s**: remote/unrelated-loopback and DNS blocking; `-IB` Worker guard propagation without PYTHONPATH; native subprocess blocking; clean environment/credential isolation. A final combined command also passed: `python3 -B -m pytest -q -p no:cacheprovider tests/test_offline_cli_acceptance.py desktop_router/test_cli_acceptance.py --basetemp=E:/hermes/cache/scratch/mission-cli-final-tests --junitxml=data/verification/mission-cli-final/focused.xml` → exit **0**, **5 passed in 2.16 s**. The earlier run had 1 failed / 3 passed because its deliberately empty Windows Worker environment omitted SYSTEMROOT and Winsock initialization failed; fixed to preserve only SYSTEMROOT/WINDIR as the real plugin does. Earlier XML remains retained as failure evidence. The first attempt also used pytest's default temp root; the successful explicit rerun uses the designated scratch path.

## Current publication-source result

After diagnosis of the retained failed parallel run, reservation consumption and pool-call completion now commit atomically. This eliminates the CONSUMED/unfinished interval without removing the UNKNOWN safeguard. New deterministic interleaving regression passes. `python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/atomic-publish-cli` exited **0**: all seven chat and four dependency assertions passed; 44 packaged files matched. Exact CMD commands, durations and Run records remain there. This supersedes all earlier source-binding claims below; the failed run remains historical evidence, not an unresolved current parallel failure. No live-provider evidence is implied.

## Historical parent reruns

Latest rerun after narrowing resumed-only UNKNOWN projection: `python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/product-publish-final-cli` returned **exit 1**, because parallel case returned exit 1 with only alpha sent; ordinary/direct/managed/dependency/fallback and dependency diagnostics retained expected exits. This is an unresolved public parallel acceptance regression/intermittency, not a PASS. Prior source snapshots' successful runs remain historical evidence. No failed/ambiguous Run was replayed. Product Complete stays NO-GO.

After the final UNKNOWN-report projection repair, parent reran `python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/product-mission-publish-cli` → **exit 0**. Seven chat cases and four dependency assertions passed again. This is the final publication-source CLI evidence; prior reruns remain historical receipts. All actual CMD commands/exits/durations are recorded in its `commands.json`. No live inference was used.

After the disk-artifact recovery repair, parent executed `python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/product-mission-final-cli` → **exit 0**. All seven chat scenarios and four dependency assertions passed again. Final-source fresh install parity: **44 files, all equal**. Actual synthetic endpoint was `127.0.0.1:24895`; exact CMD argv/exits/durations remain in that directory's `commands.json`, with stdout/stderr, HTTP observations and disposable ledger. This final rerun supersedes earlier parity snapshots for publication binding. No live-provider or expanded scenario credit is implied.

## Limitations / outstanding gates

- Not exercised here through public CLI: AGENTIC/HYBRID project mutation/check_fix, >=5 effective RPM floor, 1-RPM one-shot, bounded capacity wait/queue, next eligible Specialist success, unknown-outcome no-replay, actual process-crash/restart recovery, permission-denial matrix, MI numerical scoring/activation. Parent/component regressions must cover their own gates; do not infer them from this text-only CLI run.
- No live providers, sustainable throughput, quality/statistical qualification, operational account balance, production activation or physical parallel-overlap claim.
- Output/criteria are synthetic; this validates installed dispatch/acceptance/accounting plumbing, not real model reasoning quality.
- Full regression belongs to the parent after concurrent work is reconciled. Fresh installer parity binds the bytes copied at its execution, not later concurrent edits; final merged publication needs a fresh install verification if sources subsequently change.
- Earlier troubleshooting evidence directories `offline-cli-*` are retained: CMD quoting failures, bundled asyncio partial-import failure, service-manager blocking before explicitly started gateway, malformed initial JSON-vs-SSE fixture failures, disable-while-active refusal and a startup auxiliary request race. These are harness-development failures, not hidden product PASS results. Final run has correct SSE, explicit contained gateway, restored package and asserted diagnostics.

Created files: `scripts/offline_cli_acceptance.py`, `scripts/offline_cli_guard.py`, `tests/test_offline_cli_acceptance.py`, this report. No installer, installed runtime, shared note/status/index, scoring contract, Bible, production policy, credentials or retained execution ledger changed by this task.
