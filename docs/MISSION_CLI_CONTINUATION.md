# Public CLI continuation acceptance — 2026-12-30

## Verdict

**Product Complete remains NO-GO.** Seven additional public CLI scenarios passed. Cold disabled/missing/incompatible plugin refusal **FAILED**: the actual public command made one ordinary completion and returned `17`, exit 0, instead of a dependency diagnostic. This is an external Host/plugin prerequisite blocker, not a provider-access limitation. No replacement Host gate/plugin was implemented.

Canonical source: `X:/hermes-router-orchestrator`, `master`, intake HEAD `2f1e2c9824935adc1403efbcda8c5f1ca450e7b1`. No commit, push, profile synchronization, default installation changes or production activation performed by this task.

## Executed evidence

Latest retained run: `data/verification/cli-continuation-03`.

```
python3 -m ruff check scripts/offline_cli_acceptance.py scripts/offline_cli_scenarios.py scripts/offline_cli_guard.py desktop_router/test_offline_cli_continuation.py
python3 -B -m pytest -q desktop_router/test_offline_cli_continuation.py --junitxml=data/verification/cli-continuation-unit.xml
python3 -B scripts/offline_cli_acceptance.py --extended --output X:/hermes-router-orchestrator/data/verification/cli-continuation-03
```

Ruff PASS. Unit regression: **3 passed, 0.83 s**, exit 0. Actual harness exit **1**, deliberately retaining three failed cold refusal scenarios. Scenario-level totals: **14 PASS / 3 FAIL** (7 public managed cases, 3 supplemental standalone MI operations, 4 dependency metadata diagnostics, 3 cold failures). These are not 17 independent model-quality samples. There are 62 detailed Boolean checks: 53 true, 9 false; metadata checks are separate. Recorded subprocess durations total 170.810 s; four gateway startup waits add 100 s, with additional teardown/fixture overhead. Exact individual durations and full CMD command lines are in `commands.json`, SHA256 `d7586b688da0e67cd583f99bdf876027d12c534f2e07538512fa6cf412b6dedb`.

Public executable:
`C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/bin/hermes.exe`.

Each command executes via `cmd.exe /d /s /c`, against an actual installed sessions-only gateway in a newly installed disposable home. The public positive shape is:

```
hermes.exe chat --provider custom --base-url http://127.0.0.1:55099/v1 -m "sol xi" -t advanced_router --ignore-rules --max-turns 4 --run-budget 200 -Q -q "/advanced-router-orc --allow-main Return 17 only"
```

The fixture supplies typed contracts and synthetic replies. This proves installed protocol/enforcement behavior, not native reasoning/decomposition quality or live-provider qualification. Existing simple Main/direct/dependency/parallel/Main-last tests remain in the original default harness and were not rerun in this focused extended run.

## Requirement-to-evidence trace

| Case | Result | Observed behavior / Run |
|---|---|---|
| AGENTIC | PASS | `585aad7b508d7c86bd0a83c766d363519682dac3d454ea041d6f216194eff6e6`: tool call then continuation, two z sends, distinct consumed reservations, each exact dispatch marker independently visible at HTTP receipt; passed tool observation and verified file |
| HYBRID | PASS | `3d55ee0d28c97fc80e4146c4c51efa859bcb8dc4e707c438ca6633c577a783ca`: z tool/continuation followed by dependent ONE_SHOT a; three fresh admissions, verified workspace source and accepted outputs |
| 1 RPM ONE_SHOT | PASS | One z send, accepted `17`; independent synthetic pool prevents previous scenarios consuming its one-call window |
| 1 RPM AGENTIC | PASS | Exit 1, `MANAGED_EXECUTION_UNAVAILABLE`, zero physical Worker sends, parent unaccepted |
| Capacity queue/wait | PASS | `6a020831cd250a70124f93496284fa388ef36b945336ca6bfcd049a140e81df3`: two independent branches, graph width 2 and no dependencies preserved; concurrency-one pool serializes HTTP receipts by at least two seconds; accepted ordered ALPHA/BETA. Queue state itself is not durably exposed as an event |
| Next Specialist | PASS | `d28f6d1c1e52b0755064d71eb7ef47d1d4ad0e4ee22732f6db3c10bc85e315eb`: definitive z HTTP503 counted/CONSUMED, next qualified a succeeds; no Main send, two retained consumed reservations |
| UNKNOWN | PASS | `5651fe3eb0c7cbf849413d237ca4e100f9d858ab54b9aef0f1e7859351e4b8d3`: connection dropped after receipt, one z send, no fallback/retry, UNKNOWN_OUTCOME held; CLI exit1 `MANAGED_EXECUTION_UNKNOWN` |
| MI reopen | Supplemental PASS | Three new `python -IB` processes run the unchanged installed MI worker for inspect/inventory/evidence; no HTTP, registry and ledger bytes unchanged; exact UNKNOWN Run retained, replay `PROHIBITED_UNKNOWN_OUTCOME` |
| Cold disabled | FAIL | Fresh gateway, plugin disabled through CLI; ordinary inference made, output17/exit0 |
| Cold missing | FAIL | Fresh gateway, plugin directory absent but Skill retained; ordinary inference made, output17/exit0 |
| Cold incompatible | FAIL | Fresh gateway, disposable plugin import deliberately raises `SYNTHETIC_INCOMPATIBLE_PLUGIN_API`; ordinary inference made, output17/exit0 |

Cold actual command omits `-t advanced_router`: forcing a now-unknown toolset fails for toolset validation before the intended dependency boundary, so it cannot prove managed-command refusal. Cold commands preserve `/advanced-router-orc Return 17 only` and otherwise use the same explicit custom synthetic route. A valid synthetic ordinary answer makes silent substitution observable; no scripted refusal hides it. The no-inference/nonzero/prerequisite assertions remain false; they were not relaxed.

## Containment and integrity

Python socket/DNS/datagram/subprocess guard is installed before Hermes imports and propagated into isolated Workers. Exact production proxy endpoint is redirected to the ephemeral fixture; other destinations/native commands are denied. This is Python-level containment, **not an OS sandbox**. `/api/show` metadata is distinguished from `/chat/completions` inference and is never counted as Worker dispatch. Fresh gateway processes are stopped before dependency mutations and on exit. Only disposable installed bytes are changed for fault injection and restored afterward.

`parity.json`: **46 packaged files equal source**, independently rechecked 46/46 at closeout after peer runtime changes. Full HTTP bodies, exact receipts/dispatch snapshots, read-only ledger projections, stdout/stderr, guard events and gateway startup/shutdown evidence are retained beneath the latest evidence directory. A strengthened offline re-evaluation in `strengthened-recheck.json` confirms exact per-send reservation identity and `passed:true` tool observations, without generating additional model traffic.

Earlier failed pilots `cli-continuation-01` and `-02` remain intact. Pilot corrections: guard bootstrap needed a newline before compound Python statements; scenarios needed independent pool identities; metadata POSTs must not be counted as inference; multi-output Hybrid CLI delivery contains both accepted outputs rather than only the last output. These are harness fixes, not changes to runtime acceptance. Final expected outcomes remain strict.

## Changes and remaining gaps

Changed `scripts/offline_cli_acceptance.py` and test-only `scripts/offline_cli_guard.py`; added `scripts/offline_cli_scenarios.py`, `desktop_router/test_offline_cli_continuation.py`, and this report. No product Host/plugin/runtime source edited.

Public CLI **same-session forced-crash continuation/restart no-replay** and **MI invocation through actual public chat** remain NOT VERIFIED here. Standalone MI reopening the retained CLI ledger is reported separately and cannot replace those gates. Recovery child owns deterministic recovery changes; MI child owns scoring integration. No scoring-formula implementation was modified/audited by this harness task; no synthetic fixture is actual route qualification. Cold refusal requires the compatible external Host/plugin prerequisite to enforce it; repository-side substitution is forbidden by scope.
