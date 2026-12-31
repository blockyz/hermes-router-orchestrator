# Execution ownership and timeout audit — 2027-01-01

Baseline `03495d73574f310031d70592d74cfaae468217ea`, master, canonical `X:/hermes-router-orchestrator`. Source audit and controlled local component tests only. **No runtime repair, native execution deadline, replacement retry mechanism, forced termination, proxy, fork, shadow execution or live inference was introduced.** The current owner correction supersedes contrary historical instructions. [Contract](PRODUCT_CONTRACT.md) · [checkpoint](../note.md).

## Verdict and scope

The registered native lane already calls public launch/wait/result without a Router execution timeout. Legacy direct-HTTP execution still has Router-owned execution deadlines, subprocess timeouts and a Router-executed retry schedule. They violate the target ownership if treated as the general Hermes-managed execution path; their historical tests do not prove native ownership. Do not conflate the paths or delete all clocks indiscriminately.

The previous settlement finding needs refinement, not blind reaffirmation: a bounded public wait is observation-only; native child inactivity and heartbeat-staleness controls are Hermes-owned. With Router deadlines absent and the default native inactivity cap disabled, a controlled component test still reproduced a native FAILED/ready result before the inner worker closed. Native code has a meaningful independent internal deferred-cleanup completion boundary, but the audited public lifecycle facade does not expose it as an independent completion receipt. Local worker exit, provider send settlement, retry exhaustion and replay safety remain different facts.

Installed-source prefix for native references: Windows bundle `NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent/`. Conclusions apply to this build, not every Hermes version.

## 1. Router execution deadlines and other clock inventory

| Source at baseline | Clock | Classification/effect |
|---|---|---|
| `desktop_router/__init__.py:383–392` | 395 s | Legacy Worker `subprocess.run(timeout=395)`; Python kills/waits for that subprocess on expiry. Not observation and not proof upstream work terminated. Handler :289–298 returns UNKNOWN/no replay. |
| `desktop_router/worker.py:618–625,738–741` | 110 s; 360 s large project | Router-supplied parent `ResourceConstraints.max_duration_s`. Generic contract default itself is None (`orchestrator/contracts.py:107–112`). |
| `desktop_router/worker.py:658–668` | 360 s remaining project window | Legacy ProjectWire raises TimeoutError after elapsed window and clamps POST timeout to remaining time; review payload additionally clamped to 100 s. |
| `desktop_router/worker.py:672–677,251–260` | 100/150 s | Legacy inference HTTPConnection transport timeout, not Hermes native lifecycle setting. |
| `orchestrator/cliproxy_adapter.py:304–323,338–340,270–290` | default 120 s | Legacy transport timeout, preserved by adapter fork, passed to urlopen; ambiguous timeout becomes ProviderTimeoutError. |
| `desktop_router/project.py:176–202` | 20 s per command | Optional project check subprocess execution timeout; kills that subprocess, rejects candidate check. Not native observation. |
| `desktop_router/workspace.py:231–246` | 5 s per case | Optional workspace fixture runner execution timeout. Not native child lifecycle. |
| `desktop_router/delivery.py:196–197,278–283,305–343` | 480 s | Legacy held-output delivery deadline; prevents direct answer/receipt delivery after expiry. Native lane bypasses this gate (:497–504). |
| `desktop_router/__init__.py:186–194,208–217,234–241`; `delivery.py:489–495,517–519` | 300 s | Legacy pre-dispatch activation/authorization lease; deny stale authorization, not termination permission. Native activation has infinity expiry (:173–176). |
| `desktop_router/worker.py:239–249` | 5 s | Inventory GET transport timeout, no model execution. |
| `desktop_router/delivery.py:28,324` | 1 s | SQLite lock waits; failed visibility/delivery remains UNKNOWN, not settled execution. |

Legacy parent deadline is computed in `orchestrator/operational_slice.py:1150–1156`, inherited by parallel engines (:1191–1200). `is_cancelled()` converts elapsed time to `cancel("deadline exceeded")` (:170–175), setting TIMEOUT (:149–168), cancelling pending tasks (:1211–1218), stopping tools/continuations/recovery waits (:741–749,827–849) and setting parent CANCELLED (:1298–1305). It does not forcibly stop an already-blocked adapter; subprocess and socket bounds are separate.

Admission clocks must remain distinct: reservation TTL defaults to 300 s (`router/scheduler.py:617–630`) and only permits expiration of unclaimed work. Dispatched/UNKNOWN exposure remains counted (:543–559); claim rejects expired unclaimed intent but retains dispatched records (:878–888). Grant expiry (`router/grants.py:22–36`, Worker 3/7 minutes at :648), 300 s snapshot freshness (`router/liveness.py:22–30,58–60`), rolling capacity windows (`router/capacity.py:60–76,106–133`) and cooldown denial are not elapsed execution failure/settlement. Expired grants may deny fresh effects, never retroactively settle a running send.

Harness clocks, not product guarantees: `scripts/native_cli_acceptance.py:44–56` waits up to 120 s for gateway readiness before chat; :354–375 bounds command processes at 90 s; :464–468 forcibly tears down the owned test gateway. `scripts/offline_cli_acceptance.py:168–182,283–350` has 90 s command bounds, 20 s waits and test teardown. Staging uses 20/25 s subprocess bounds and 0.2/3 s synthetic transport waits; barriers/joins/queues have finite test watchdogs. CI job is 10 minutes. These can interrupt a test and must never be credited as authoritative product execution termination or settlement. This audit did not use those harnesses to kill real managed work.

## 2. Router timeout propagation into Hermes

No Router execution timeout is passed by the registered native path:

`desktop_router/__init__.py:243–264` → `native_entry.py:22–34` → `native_runtime.py:21–131` → `native_bridge.py:218–287`.

The launch mapping (:226–230) has goal/context/role/provider/model/parent/correlation/metadata only. `service.wait(handle)` (:237) receives no timeout. The native branch runs in-process, not through the legacy 395-second Worker subprocess. Public handler calls execute_native, not execute_native_recovery, and supplies no settlement/exhaustion callbacks. The older opt-in unregistered `native.py` adapter also omits launch timeout (:221–224) and calls unbounded wait (:274–285).

Native facade rejects per-launch execution timeout (`agent/subagent_lifecycle.py:228`). Native `delegation.child_timeout_seconds` is Hermes config, default None, and a configured positive value is an inactivity window (minimum 30 s), reset by activity (`agent/subagents/config.py:27–30,186–201`; `child_run.py:1111–1147`). Router must not override or disable native controls to manufacture completion.

## 3–6. Timeout-driven failure, release, cancellation, retry and fallback

- **Failure:** Legacy transport timeout becomes UNKNOWN invocation/error_class timeout (`cliproxy_adapter.py:646–652`), held via lifecycle :684–700/:772–788. Legacy outer response can say status failed while execution_outcome is unknown (`operational_slice.py:1046–1068`): diagnostic conflation, not independently proven execution failure. Legacy delivery wrapper sets failed on UNKNOWN/UNAVAILABLE (`delivery.py:564–576`). Native visibility exceptions durably become UNKNOWN (`native_bridge.py:278–287`), not FAILED/exhausted.
- **Capacity release:** No connected timeout-to-release chain found. Native runtime consumes only SUCCEEDED/FAILED plus independent SETTLED, otherwise holds UNKNOWN_OUTCOME (`native_runtime.py:121–128`). Legacy release sites require typed pre-dispatch/rejected-before-start evidence (`orchestrator/lifecycle.py:555–559,603–607,662–666,848–857`). Scheduler release of locally created unclaimed reservations (:843–850) is not release of ambiguous dispatched work.
- **Cancellation:** Legacy parent elapsed deadline invokes cooperative Router cancellation as above. Legacy 395 s subprocess and fixture check timeouts kill their subprocesses. No timeout-triggered native service.cancel caller found. `native.py:335–339` is explicit cooperative cancel and its repository caller is a test, not a timeout handler.
- **Retry:** Legacy native_retry_schedule imports Hermes helpers and serializes delays (`__init__.py:323–341,376–377`), but Router recovery schedules same-route 500/503 attempts (`router/recovery.py:49–72`) and operational_slice itself sleeps/repeats (:736–755,853–869). This is a Router retry engine, not Hermes ownership; elapsed parent deadline can preempt it. An ambiguous transport timeout has no definitive HTTP status and does not enter this recovery path.
- **Fallback:** No connected timeout-triggered native fallback found. Native recovery component requires FAILED + SETTLED + independently CONFIRMED exhaustion and bound ledger evidence (:174–207), and is not invoked by public handler. Legacy recovery requires definitive status/evidence (`router/recovery.py:9–46`), excluding ambiguous timeout. `scheduler.py:1010,1027–1028` timeout fallback metadata is not proof of an authorized operational caller.

## 7. Does removing Router deadlines change the blocker?

Yes, it changes the diagnosis for legacy execution: Router deadline/termination/retry behavior is a repository ownership defect, not an upstream prerequisite. It must not be hidden behind the SDK receipt request. No legacy deadline removal was performed in this investigation, so no corrected legacy runtime acceptance is claimed.

For the already deadline-free registered native path, removing a nonexistent Router execution deadline does not repair public completion visibility. The new controlled no-deadline native test establishes a narrower independent counterexample below. Earlier claims must distinguish observation timeout from native heartbeat termination and internal worker closure from provider-wide settlement. The upstream issue is a request, not proof that all useful completion observation is impossible.

## 8. Can Hermes report failure with its worker unfinished?

**Yes, in the inspected component path without a Router deadline.** Native heartbeat cadence is 30 s; stale idle/in-tool thresholds are 15/40 frozen cycles (450/1200 s; `child_run.py:36–46,398–434`). Native stale event wakes wait, signals cooperative stop and allows a grace (:1194–1226). Executor shutdown does not wait; timeout returns with close_deferred (:1239–1244,1286–1303). Spawn propagates entry and defers cleanup (`spawn.py:516–518,543–544`); public lifecycle maps timeout to FAILED/ready and stores immutable result (`subagent_lifecycle.py:426–448`).

Controlled probe used verbatim installed AST methods with explicit synthetic import/child/parent boundaries; invoked native heartbeat ticks directly to accelerate staleness. Default child timeout resolver returned None. Native thresholds and two-second grace were unchanged. It did not run a real 450-second timer, model, network request or CLI conversation.

```text
OBSERVATION state=RUNNING completed=false timed_out=true ready=false future_done=false reconnected=true
DEFAULT_WAIT observer_done=false worker_done=false
TEST observation_timeout_nonterminal PASS
NATIVE_STALE state=FAILED completed=true wait_timed_out=false ready=true error=TIMEOUT
             native_timeout_seconds=450 close_deferred=true inner_worker_done=false
             child_finished=false child_closed=false stop_requests=2 elapsed_seconds=2.489
AFTER_REAL_COMPLETION inner_worker_done=true child_finished=true child_closed=true
                      public_state=FAILED same_result_hash=true reconnect=true
TEST default_native_stale_early_terminal PASS
MISSING_HANDLE wait_state=UNKNOWN wait_completed=true result_ready=false
               result_error=UNKNOWN_HANDLE connected=false reconnect_diagnostic=RECONNECT_UNAVAILABLE
SUMMARY 2 component tests PASS
```

Probe command: `python3 E:/hermes/cache/scratch/native_wait_component_probe.py`, exit 0. Initial harness run failed from a missing dataclass binding; corrected scratch probe passed. Retained probe source: `scripts/audit_native_wait_component_probe.py` (same test boundaries; supplemental only). Installed SHA256: lifecycle `2510d026388d5a6641e1f17efb3da804e55dd360c89b3657b91e350a33c70c61`; child-run `1b2f862c74a58ea81b27eb851dda5e73bd1295dd03fbb2a4943bfb219dae3a6b`.

## 9. Supported public completion observation, without Router deadline

| API | What is established |
|---|---|
| status | Lifecycle registry snapshot (`subagent_lifecycle.py:325–330`), not inner worker closure. |
| wait without timeout | Defaults to unbounded observation of outer lifecycle future (:332–344). No Router deadline needed. |
| bounded wait | Returns completed=false/timed_out=true without cancellation/state mutation. Observation interval is allowed, not failure evidence. |
| result | NOT_READY until result exists, then stored immutable result (:364–369), no deferred-worker completion field (:114–127). |
| reconnect | Process-local handle/parent validation and registry presence/state (:371–401), not a join on inner worker. Missing-handle wait can say completed=true with UNKNOWN; not completion proof. |

Native internal completion distinction **does exist**: deferred callback closes resources, records durable stop, marks resumability and settles late costs (`child_run.py:1408–1429`); registry child remains stopping until resumable (`registry.py:106–150`), durable stop is after closure (`resumable.py:463–492`), continuation refuses stopping child (`continuation.py:48–50`). These are local cleanup facts. The inspected public lifecycle facade does not expose them as an independent bound receipt; absence from public live-list is insufficient because active entry removal precedes deferred closure (`child_run.py:1393`; `registry.py:294–299`). No private registry inspection is proposed as a production workaround.

Thus public terminal wrapper completion can be observed without a Router deadline; independently authoritative actual worker closure for every outcome, whole-attempt send/effect settlement and retry exhaustion are **not established by those public flags**. This is narrower than saying Hermes has no completion distinction.

## Controlled repository tests and limits

No runtime sources changed during these checks (only parent documentation). Generic stale markers from concurrent workspace documentation do not imply runtime changes; tests are reused rather than duplicated.

Executed with `PYTHONDONTWRITEBYTECODE=1 python3 -B -m pytest -q -p no:cacheprovider --basetemp=E:/hermes/cache/scratch/<unique-audit-directory>` plus:

| Target/filter | Result |
|---|---|
| `desktop_router/test_native_bridge.py -k 'unknown_no_replay or terminal_states_never_authorize_fallback or success_intent_before_launch'` | 11 passed, 61 deselected, 12.70 s |
| `desktop_router/test_native_lifecycle.py -k 'visibility_failure or cancel_does_not_release or wait_failure_can_be_reconciled or late_wait_failure'` | 7 passed, 57 deselected, 6.89 s |
| `desktop_router/test_native_runtime.py tests/test_native_qualified_recovery.py -k 'unknown_result_holds or all_unsettled_terminal or uncertified_failure'` | 8 passed, 44 deselected, 14.85 s |

**26 component regressions passed**, plus two installed-AST component probes. Not 28 public CLI scenarios. Initial Python 3.12 command lacked pytest; broad python3 shard hit 180 s tool watchdog and has no full-suite verdict. Focused commands above completed. No new public CMD operational acceptance, live provider qualification, formula audit or production activation. Frozen scoring math and 15 principles unchanged. Product Complete NO.

## Next repair boundaries

1. Keep native observation non-destructive and reservations fenced; add explicit observation-status projection only if needed, never translate elapsed time into failure/fallback.
2. Treat legacy deadline/retry/tool controls as a separate migration repair; removing timeout parameters alone does not turn its custom HTTP engine into Hermes ownership. Do not introduce a replacement engine.
3. Seek a supported public independent local completion/settlement/exhaustion seam using the native internal distinctions now identified; retest any offered seam under native stale/late-completion cases, not just ordinary success. Preserve UNKNOWN and zero unsafe replay until established.
