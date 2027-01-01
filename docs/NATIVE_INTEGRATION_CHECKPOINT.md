# Native lifecycle integration checkpoint — 2027-01-01

## Continuation from 538096e — directional usage provenance

Interrupted work was reconciled from the actual dirty tree, not treated as a completed child report. `desktop_router/native_bridge.py` adds per-direction `input_tokens_status` / `output_tokens_status` and corresponding sources. New Attempts retain null counts, UNKNOWN statuses and `NATIVE_PUBLIC_USAGE_UNAVAILABLE`. Existing aggregate usage labels and counts are preserved; legacy rows without directional proof explicitly report `LEGACY_USAGE_PROVENANCE_UNAVAILABLE`. Read-only history supplies these defaults without migration; writable initialization performs additive migration under the existing transaction lock. No arbitrary result metadata is promoted to a receipt.

Read-only installed-source verification: bundled Hermes `agent/subagent_lifecycle.py:434` projects only `api_calls`; `agent/plugin_llm.py:52–54,377–398` defaults missing bounded-LLM token fields to zero. Neither establishes attributable whole-Attempt token provenance. No SDK/core/profile modification or private receipt adapter was introduced.

Traceability: `tests/test_native_usage_provenance.py` covers absent/default-zero/claimed-actual/partial/invalid metadata across four terminal states, legacy ACTUAL-zero and ESTIMATED counts preserved without directional inference, fresh-process byte-preserving reads, additive migration and missing-database noncreation. `tests/test_native_intelligence_history.py` checks the same fields through the public reporting worker and both fresh installer layouts with `python -IB`.

Verification: `python3 -m pytest -q desktop_router/test_native_bridge.py tests/test_native_usage_provenance.py tests/test_native_intelligence_history.py tests/test_native_qualified_recovery.py tests/test_native_acceptance_recovery.py tests/test_native_cli_acceptance.py tests/test_repository_onboarding.py tests/test_owner_contract.py --tb=short --junitxml=data/verification/native-usage-final.xml` — **171 passed in 22.39 s**, exit 0. Earlier focused bridge/provenance gate: 100 passed/7.60 s, not added to this count.

Fresh `python3 scripts/native_cli_acceptance.py --review --controls --requirements` — exit 0, evidence `data/verification/native-cli-ce9d5bdc50f2`. Public installed Windows CMD: default 10/10 (17.695 s), review 12/12 (10.828 s), requirements 13/13 (11.460 s), missing-proof 9/9 (10.774 s). Separate installed history API controls 9/9 (0.497 s). `result.json` was inspected and all checks were true; read-only SQL independently confirmed all three successful Attempts have null counts, UNKNOWN directional status and the new source. Exact public commands, installation hashes, retained snapshots and cleanup are in that evidence directory. Synthetic AGENTIC only: semantic acceptance UNVERIFIED, settlement UNKNOWN, live NOT_TESTED.

Scoring sources/formulas and the frozen contract/Bible are unchanged; the existing [numerical audit](SCORING_IMPLEMENTATION_AUDIT.md) remains authoritative. No new model scores, empirical confidence, full-suite/formal acceptance, deletion/archive or live-provider effects. PC2–PC7 remain open; Product Complete NO, 98% NOT_ESTABLISHED. Publication is tracked in note.md.


Baseline: `01b09277c721809caab32a5f7525099af0ed9734`, `master`, `X:/hermes-router-orchestrator`. Candidate remains unpublished until the contained public CLI result is reconciled. No production installation, route activation, core changes or provider inference is credited.

## Continuation from b70d2f1 — retained Attempt before route selection

Independent read-only review `deleg_6978e0a3` found that a repeated Job/Task/Attempt could raise `IdempotencyConflictError` after inventory drift: the old correlation belonged to worker, but fresh scheduling selected backup. Reproduced with one failed/one passed restart case (2.27 s). `execute_native` now checks the existing Scheduler reservation by immutable correlation before scheduling, returns a non-ready UNKNOWN retained-attempt diagnostic and never resumes fallback. A concurrent conflicting reservation is also fenced through the same diagnostic; Scheduler's atomic conflict checks remain intact.

Traceability: `desktop_router/test_native_runtime.py:test_retained_attempt_fenced_before_route_drift_launch` covers pre-existing and deterministic interleaved reservation identities, zero launch and zero pool-call rows; `tests/test_native_qualified_recovery.py:test_recovery_restart_does_not_replay_any_prior_attempt` covers unchanged and revoked route inventory after recovery, with unchanged reservation/history rows and no additional launches. The existing UNKNOWN replay assertion now expects the more precise UNKNOWN retained-attempt diagnostic, not capacity BLOCKED. Two initial new fixture controls used an unallocated pool and failed; corrected to the existing allocated pool without relaxing assertions.

Final affected command: `python3 -m pytest -q desktop_router tests/test_native_qualified_recovery.py tests/test_native_claim_revocation.py tests/test_native_intelligence_history.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py --tb=short --junitxml=data/verification/native-restart-drift-final.xml` — **501 passed in 126.52 s**, exit 0. Ruff on the three changed Python files passed. `python3 scripts/native_cli_acceptance.py --review --controls` — exit 0, fresh installed contained public CMD evidence `data/verification/native-cli-368e839d1685`: default 10/10 in 15.626 s, review 12/12 in 10.104 s, separate installed API controls 9/9 in 0.795 s, source parity 49/49. These synthetic CLI scenarios exercise existing AGENTIC delivery, not authoritative recovery receipts. Exact executable, full CMD commands, outputs, installation hashes and cleanup are retained in that directory.

Scoring mathematics and the 15-principle Bible have no changes; no new empirical scores or numerical audit. Full repository/formal gates were not rerun. No deletion/archive, production sync, default-profile/core/provider/site edits, live inference or old-Run replay. Authoritative settlement/exhaustion producer and ONE_SHOT/HYBRID/DAG/live acceptance remain unresolved; T2–T4/PC2–PC7 stay open, Product Complete NO and 98% NOT_ESTABLISHED. Publication identities are recorded in note.md.

## Continuation from 0c7b1b7 — qualified recovery component

`desktop_router/native_runtime.py:execute_native_recovery` now composes the existing native lifecycle with Scheduler-selected fallback **only** after independent SETTLED + CONFIRMED exhaustion evidence and durable CONSUMED launch accounting. It preserves the checked TaskContract, creates distinct Attempt/reservation identities, cumulatively excludes failed models/pools (including incoming exclusions), preserves the pinned Main and requires trusted Main permission; Main is last and never recursive. No native retry parameters or competing retry loop were added. Tests: `tests/test_native_qualified_recovery.py` (17 cases), including UNKNOWN/no certificate, consent, contract preservation, fresh reservation, restart no replay and pool rebinding.

**Not production integration:** this is a trusted application callable packaged inside the existing native_runtime module, not enabled by tool JSON or wired into the public handler. The inspected Host still lacks an authoritative settlement/exhaustion producer. It must not be populated from FAILED, hooks, model metadata or synthetic test evidence. PC2–PC7 remain open; this component does not close T2 or authorize live/site work.

Independent review `deleg_0fdda06e` identified Main identity loss (already repaired during review, with two RED controls) and non-cumulative incoming exclusions (reproduced RED: backup then wrongly worker; fixed with request-scoped model and pool exclusion). Conflicting Main and pool rebind controls also pass. Verification before the review exclusion repair: affected 491 tests/102.48 s and contained public CMD CLI `native-cli-b0515a897674`, default 10/10 in 15.650 s, review 12/12 in 10.039 s, separate API controls 9/9 in 0.748 s, exit 0. This remains synthetic AGENTIC delivery; acceptance UNVERIFIED, settlement UNKNOWN. Final post-review affected regression: **498 passed in 88.35 s**, Ruff clean and canonical links 16/181/0. Fresh same-code `python3 scripts/native_cli_acceptance.py --review --controls` exited 0, evidence `native-cli-384053510749`: default 10/10 in 14.445 s, review 12/12 in 10.411 s, separate API controls 9/9 in 0.383 s and source parity 49/49. This CLI does not execute the recovery callable. Publication is recorded in note.md. No live inference/core/profile/provider/site change. No scoring mathematics/Bible change; the existing numerical audit remains the formula crosswalk, not empirical qualification.

## Continuation from 0c5bcfd — API error metadata, not exhaustion

`Turn.record_api` now retains native `error.type`, classifier `reason`, exact boolean `retryable`, `max_retries` and API `started_at`/`ended_at` in the append-only `native_api_events` table. Additive migration holds one SQLite write lock; old rows retain NULL metadata and repeated request IDs remain separate events. Exception messages/payloads are omitted; class identifiers are bounded, classifier reasons are recognized codes, and invalid metadata remains NULL. The compatibility `native_api` projection is unchanged. These are **Main events associated with a retained Turn**, not universal native child telemetry. Native-lane/stream/auxiliary completeness is not established.

Installed Hermes 1.1.2 source inspection confirms `agent/api_request_hooks.py:163–197` emits the available error metadata and `agent/turn_api_error.py:167–180` fires it **before** recovery. Neither the error hook nor elapsed gaps establish actual backoff, Retry-After, exhaustion or settlement. No wait duration was fabricated. Native retry policy is unchanged.

Independent read-only investigation `deleg_11023339` / `sa-0-07e4b2ef` found no supported authoritative public producer for the existing evidence callbacks in the inspected build:

- `agent/subagent_lifecycle.py:115–127,416–448`: public result lacks settlement/exhaustion receipt; arbitrary exceptions also become FAILED.
- `agent/turn_api_error.py:438–477`: retry-budget handling can rebuild clients, activate native fallback or auto-recover before the final exit. `turn_recovery.py:1344–1372` does not export a distinct exhaustion certificate.
- Internal `turn_retry_receipt.py:127–143` resolves open episodes from turn outcome, so these summaries cannot certify independent exhaustion or all sends/effects.
- `chat_completion_helpers.py:3444–3467,3571–3594,3654–3701` performs internal reconnects; `stream_diag.py:374–435` reports logs/activity rather than public structured reconnect receipts. `turn_response_intake.py:116–163` observes the outer response.
- Private stream metering trailers (`chat_completion_stream_monitor.py:90–112,137–162`) and operation-specific `subagents/effect_fence.py:1–12,41–44` do not prove whole-attempt settlement; cleanup may be deferred (`subagents/child_run.py:569–599`).

Paths above are relative to the installed bundled `agent-payload/hermes-agent`; inspection was read-only, not source development or core modification. Production callbacks remain absent/UNKNOWN. The missing supported seam is an immutable exact-binding Host receipt after native recovery terminates, separately certifying exhaustion and reconciled send/effect coverage. No upstream issue was submitted and no private API/log parser was substituted.

Verification:

- New metadata test first failed `no such column: error_type`; then `python3 -m pytest -q desktop_router/test_native_telemetry.py desktop_router/test_discovery.py desktop_router/test_native_activation.py desktop_router/test_native_bridge.py desktop_router/test_native_runtime.py --tb=short --junitxml=data/verification/native-telemetry-regression.xml`: **126 passed in 19.04 s**, exit 0. Covers redaction, invalid/missing/false/zero metadata, legacy rows, repeated IDs and concurrent migration; no inferred receipt table. Ruff passed.
- `python3 scripts/native_cli_acceptance.py --review --controls`: **exit 1**, evidence `data/verification/native-cli-83e6c708b5a1`. Default **1/10** (only parity), connection failure/TIMEOUT **98.544 s**, no default child/ledger; review **12/12**, **26.180 s**; supplemental API **9/9**, **0.885 s**; parity **49/49**. Gateway logs show warm-up over 20 s and startup-status flush timeout; root cause of default failure is **UNRESOLVED**, not attributed to telemetry or dismissed as intermittent. Cleanup recorded exit 0.
- A fresh diagnostic rerun using the same command was interrupted by the parent tool's **300 s timeout / exit 124**, evidence `native-cli-fda5448d2c80`. Provisioning was slow; no completed native/review result is credited. Subsequent process listing showed no retained acceptance/Gateway child from that run (production processes were left untouched). This incomplete run is not PASS and the prior successful historical CLI cannot replace the current failed gate.

- Pre-harness-repair affected gate `python3 -m pytest -q desktop_router tests/test_native_cli_acceptance.py tests/test_installed_operator.py --tb=short --junitxml=data/verification/native-telemetry-final.xml`: **433 passed in 118.06 s**, exit 0; Ruff clean, canonical links **16 documents / 181 links / 0 errors**, diff whitespace check exit 0. Full suite/formal/scoring suite not rerun; frozen scoring/Bible untouched. This does not close the failed public CLI gate.

Harness repair after those failures: replaced the fixed 25-second sleep with bounded native gateway_state=running readiness for the exact disposable home, refusing exited processes and timeout before chat. Three new tests failed for missing readiness helpers, then 13 harness tests passed in 1.11 s. Fresh `python3 scripts/native_cli_acceptance.py --review --controls` with parent timeout 600 s exited 0, evidence `data/verification/native-cli-f0888f633d3e`: default 10/10 in 13.587 s, review 12/12 in 9.323 s, separate API controls 9/9 in 0.777 s, parity 49/49. Final same-source regression (same pytest command above, overwriting its XML with the final run): **436 passed in 108.10 s**, exit 0. Ruff, 16-document/181-link check and diff check passed. Earlier failures remain retained; this passing run does not establish their sole cause. No native retry/fallback or product deadline policy changed.

No production sync, provider calls, fixture edit, scoring change, deletion or archive. Product Complete remains NO; PC2–PC7 open and 98% NOT_ESTABLISHED. The fixture must continue through the explicit Skill only after the remaining native/CLI prerequisites are satisfied.

## Continuation from 5ea20d3 — parallel implementation, final gates pending

The current candidate adds independent trusted application settlement/exhaustion callbacks with exact binding and retained evidence hashes; missing or invalid evidence stays UNKNOWN. This is an integration input, **not an implemented public native receipt producer**. No native terminal state, error class or model metadata certifies settlement/exhaustion. Additive migration and legacy read-only history are covered by component tests.

The public on-demand Model Intelligence worker now accepts `{"native_history":true}` or an exact recorded-model filter. It reads the active home's native attempts without service construction or database initialization, preserves UNKNOWN usage and produces `quality_score: NOT_PRODUCED`. This is separate from legacy `latest_run`/`inspect_run`/`evidence_review`.

Parallel child verification (not a single final-tree gate): bridge/native 74 tests in 11.27 s; MI/history/packaging 51 tests in 36.72 s; harness 10 tests in 0.90 s, Ruff clean in each owned scope. Do not add these overlapping counts. Extended contained public CMD harness `python3 scripts/native_cli_acceptance.py --review --controls` exited 0: default CLI 10/10 (12.428 s), explicit review CLI 12/12 (10.492 s), separate installed API controls 9/9 (0.369 s), parity 49/49. Evidence: `data/verification/native-cli-d7fc2cc4f001`; failed provider/pool fixture retained at `native-cli-1c14108778a0`. The 9 API controls are not public CLI scenarios. Both attempts retain UNVERIFIED semantic acceptance and UNKNOWN settlement/usage.

Independent review identified and repaired dispatch-time inventory revocation, trusted-evidence runtime plumbing, missing reporting-module handling and corrupt retained binding error boundaries. Scheduler revalidates current model/provider/pool identity in the claim transaction. Runtime preserves a checked TaskContract as a descriptive immutable snapshot, explicit Attempt identity and caller context; independently settled SUCCEEDED/FAILED launches consume their launch reservation, not invented physical-send/token totals. `managed_ready` requires SUCCEEDED + VERIFIED + SETTLED. No callback or historical record grants fallback dispatch; production Host still supplies no settlement/exhaustion receipt.

Final fixed-tree verification after all implementation writers finished:

- `python3 -m pytest -q desktop_router tests/test_native_claim_revocation.py tests/test_native_intelligence_history.py tests/test_native_boundary_probe.py tests/test_owner_contract.py tests/test_registry_assessment.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py --tb=short --junitxml=data/verification/native-parallel-final.xml` — **501 passed in 143.56 s**, exit 0.
- `python3 -m ruff check desktop_router router scripts/native_cli_acceptance.py skills/model-intelligence/worker.py tests/test_native_claim_revocation.py tests/test_native_intelligence_history.py tests/test_native_cli_acceptance.py` — exit 0.
- Fresh `python3 scripts/native_cli_acceptance.py --review --controls` — exit 0; evidence `data/verification/native-cli-0625a24b2e65`. Default public CMD CLI **10/10**, **17.623 s**; review public CMD CLI **12/12**, **11.421 s**; separate installed API controls **9/9**, **0.423 s**. Fresh installation parity **49/49**. Exact executable/CMD quoting, commands, HTTP observations, SQLite snapshots and cleanup are retained there. Both native deliveries remain semantically UNVERIFIED with UNKNOWN settlement/usage, no replay and held exposure.
- Independent unchanged scoring surface: ten math/pipeline/evidence test modules, `--junitxml=data/verification/native-parallel-scoring-regression.xml` — **89 passed in 18.36 s**, exit 0. This is not a new model score or empirical confidence claim. Frozen scoring/Bible and numerical sources have no diff.
- `python3 scripts/check_canonical_docs.py` — 16 documents, 180 links, zero errors at the pre-publication checkpoint. Full repository suite/formal models were not rerun; this is an affected regression, not full product acceptance.

Independent final read-only runtime/Scheduler review `deleg_3aa3d1ef` found no serious concrete bug in the reviewed diff; it did not repeat tests or certify public settlement integration. No production/profile/core/site changes, provider calls, scoring changes or Product Complete are credited.

## Historical continuation from 6263542 — profile intake and read-only history

The preceding milestone was published; its old "unpublished" wording below is historical. Current repairs do not close ONE_SHOT/HYBRID or settlement gates.

- `native_entry.native_contract` now accepts an optional descriptive `profile` with exactly `capability` and `task_class`. The registered authorization check, handler and entry use the same validator. Requirements flow to the existing Scheduler; they do not create evidence or select a route. Omission preserves coding compatibility. The real registered handler test now exercises both coding and review inventory, with malformed/route-granting profiles refused. Original review intake failed RED at the authorization check before this repair.
- `native_bridge.read_native_history` opens SQLite read-only without constructing a service/initializing tables. Existing instance history delegates to it. The supplemental command `python3 -m desktop_router.native_bridge --history <database>` reconstructs redacted attempts in a fresh process. Tests prove unchanged database bytes, missing database not created, unfinished intent projected UNKNOWN, and no prompt/output retained. Two missing-reader RED tests and a fresh-process empty-output RED preceded implementation. This command is reporting evidence, **not public Hermes CLI execution acceptance**.
- Independent read-only installed-API review `deleg_5ec6246e` / `sa-0-df2c6452`: bounded `ctx.llm.complete` exists, but auxiliary recovery can change routes even with explicit provider/model. Installed `agent/plugin_llm.py:616–624` calls auxiliary execution; `agent/auxiliary_client.py:7579–7669,7901–7983` retains native cross-route recovery. No per-call same-route-only option or complete settlement/exhaustion receipt was established. Therefore ONE_SHOT was **not enabled** by treating initial binding as exclusive routing. Native lifecycle result also does not certify settlement. No exception or terminal status was promoted to fallback permission. The [official Plugin LLM documentation](https://hermesagent.com/docs/developer-guide/plugin-llm-access) confirms bounded calls, host trust and shared auxiliary fallback; legacy ctx.llm is deprecated in favor of SDK services.llm, not a reason to bypass trust.

Verification on this candidate:

- `python3 -m pytest -q desktop_router tests/test_native_boundary_probe.py tests/test_owner_contract.py tests/test_registry_assessment.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py --tb=short --junitxml=data/verification/native-profile-history-regression.xml`: **398 passed in 116.59 s**, exit 0. Affected regression, not complete repository/formal verification.
- `python3 -m ruff check desktop_router router scripts/cli_acceptance.py scripts/native_cli_acceptance.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py`: exit 0.
- `python3 scripts/check_canonical_docs.py`: 16 documents / 177 links / zero errors before this documentation update.
- Fresh `python3 scripts/native_cli_acceptance.py`: exit 0, **10/10 checks and 49/49 source parity**, retained `data/verification/native-cli-8521d4b003a5`. Public CMD `hermes.exe chat --provider custom --base-url http://127.0.0.1:6689/v1 -m planner -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Return NATIVE_CLI_FIXTURE_OUTPUT only; do not use tools."` exited 0 in **31.843 s**. This revalidates the default native lane with synthetic contained transport; review-profile public CLI is not separately demonstrated. Acceptance stays UNVERIFIED and settlement UNKNOWN; the pool hold remains.

No production sync, live-provider call, fixture edit, scoring math or Bible changes. PC3 intake/history improved; native ONE_SHOT/HYBRID, safe qualified fallback/Main-last, trusted settlement/reconciliation, semantic acceptance and broader CLI/live gates remain open. **Product Complete: NO; 98% NOT_ESTABLISHED.**

## Implemented and tested

| Requirement | Code | Evidence |
|---|---|---|
| Existing explicit tool reaches public native lifecycle, no subprocess HTTP Worker on this lane | `desktop_router/__init__.py`, `native_entry.py`, `native_runtime.py` | `test_native_entry.py` real Scheduler/inventory/SQLite and injected lifecycle |
| Host-present checked native invocation; Skill-envelope normalization | `delivery.invocation_text`, `delivery.native_requested`, registered hooks | `test_native_activation.py`; two original RED regressions then GREEN |
| Prevent native execution entering legacy output replacement | registered pre-tool lane/contract check | negative legacy-activation/native-contract regression; zero launch before refusal |
| Scheduler owns choice; explicit suitability, current capacity and >=5 RPM | `native_inventory.py`, `router/scheduler.py` | `test_native_inventory.py`, `test_native_runtime.py`, `test_scheduler_state.py` |
| No invented universal coding qualification; stale/duplicate inventory invalidated | `native_inventory.prepare` | refresh, revocation, duplicate and missing-profile regressions |
| Durable pre-launch intent, identity binding, no replay on launch/wait/result/persistence loss | `native_bridge.py` | `test_native_bridge.py`, disk-backed duplicate/cross-instance controls |
| Success is not semantic acceptance or settled effects | `BridgeOutcome`, `native_runtime.execute_native` | UNVERIFIED/UNKNOWN assertions for every terminal state; unresolved pool held |
| Native retry observations append-only, no payload/error text | `delivery.Turn.record_api` | `test_discovery.py` repeated request IDs retain retry event sequence |
| Both installers include exact native files | `desktop_router/install.py`, `scripts/cli_acceptance.py` | `tests/test_installed_operator.py` parametrized file/CLI provisioning byte parity |

## Executed checks

- `python3 -m pytest -q desktop_router/test_native_activation.py desktop_router/test_native_entry.py desktop_router/test_native_inventory.py desktop_router/test_native_runtime.py desktop_router/test_native_bridge.py tests/test_installed_operator.py tests/test_owner_contract.py desktop_router/test_cli_acceptance.py --tb=short`: **94 passed in 12.82 s**, exit 0.
- `python3 -m pytest -q desktop_router tests/test_native_boundary_probe.py tests/test_owner_contract.py tests/test_registry_assessment.py tests/test_installed_operator.py --tb=short --junitxml=data/verification/native-integration-regression.xml`: **381 passed in 67.91 s**, exit 0. Component/contract/packaging evidence, not public CLI or live-provider qualification.
- `python3 scripts/check_canonical_docs.py`: 16 documents, 174 local links, zero errors at that checkpoint (before this report/index addition).
- `python3 -m ruff check desktop_router router scripts/cli_acceptance.py tests/test_installed_operator.py`: passed.
- `cmd.exe /d /c "where hermes.exe && hermes.exe --version"`: exit 0; installed Hermes 1.1.2 / Python 3.14.9. Preflight only.

## Independent review and resolution

Read-only review confirmed the mapping request shape against the installed public lifecycle and identified authorization, delivery-lane, Skill and packaging defects. Host authorization and Skill-envelope detection were repaired; an explicit native contract is now blocked before launch under a legacy invocation, preventing successful work being overwritten by the legacy finish gate. Skill documents the exact native request and its current limitations. Both installation paths package native files and have byte-parity tests. Native launch/result identity validation remains independent of planner-supplied routing.

## Remaining product gates — not hidden as Provider limitations

- Public native intake supports **one coding AGENTIC Task only**. ONE_SHOT/HYBRID composition, arbitrary task profiles, dependencies/parallel queue and qualified native cross-route/Main-last fallback are not closed by legacy-path tests.
- Native terminal success alone cannot establish complete send/effect settlement. The current bridge honestly reports settlement UNKNOWN and retains the pool hold; there is no supported reconciliation/settlement input on this public lane yet. Consequently repeated production use is not ready; do not release holds merely to obtain another PASS.
- Public native semantic acceptance remains UNVERIFIED without a trusted verifier; no user/site acceptance is claimed.
- Hidden-send telemetry is UNKNOWN. A meaningful rate-evidence reference is provenance, not a proof that a known physical-send limit is enforced.
- Installed production plugin has not been synchronized or its serving Gateway reloaded. Fresh test-home packaging does not establish production loaded-code parity.
- Contained public Windows CLI delivery now passed the narrow single-AGENTIC fixture; it does not close missing modes or live work. No real-provider Skill fixture or site modification has been performed in this continuation.

## Public Windows CLI result and final regression

`python3 scripts/native_cli_acceptance.py` initially failed with public CLI exit 0 but a tool error `No module named 'router'`; zero native child sends/ledger. Failed evidence is preserved at `data/verification/native-cli-d7485f101bef/`. The registered handler imported `native_inventory` before adding the packaged runtime to `sys.path`; imports were moved after bootstrap. New isolated `-IB` installed-handler regressions exercise this with both installers and no checkout import path.

Fresh rerun: **harness exit 0, 10/10 checks**, evidence `data/verification/native-cli-e5da2066d8e7/`; **49/49 installed source entries equal**. Public CMD command (the full executable path and exact quoting are retained in `commands.json`):

```text
hermes.exe chat --provider custom --base-url http://127.0.0.1:14888/v1 -m planner -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Return NATIVE_CLI_FIXTURE_OUTPUT only; do not use tools."
```

CLI exit 0, 11.999 s, stdout exactly `NATIVE_CLI_FIXTURE_OUTPUT`. Session `local-827a126f435268e071f65fb276820db9b09b7ef3a10d94c267cf04e9fd23196c`; correlation `router-native-d97036cdc40ed9529f7f0d756deff9beeeb8b3e085a62aecd5f400be2b816980`; reservation `f74e934c-803`. One native child request; committed LAUNCH_INTENT observed at synthetic transport before send, then native SUCCEEDED with output hash `3ec3a4f91189c008cf9ca815689cd8a46a673be250b09777f2f321519a2ac95b`. Acceptance stays UNVERIFIED, reservation UNKNOWN_OUTCOME, usage tokens UNKNOWN. This verifies delivery/accounting honesty, not settled production execution or semantic quality. Python-level containment blocked external DNS; no OS-firewall claim. Test Gateway process tree cleanup exit 0.

Final combined command adds `tests/test_native_cli_acceptance.py` to the regression above: **388 passed in 89.22 s**, exit 0. Ruff passed over `desktop_router`, `router`, both CLI scripts and installed/harness tests; canonical docs 16 documents / 177 local links / zero errors before final report text update. This is an affected regression, not the complete repository/formal suite. No full-release gate is claimed.

## Scoring and immutable sources

No scoring calculation or frozen principle file changed. The existing [scoring implementation audit](SCORING_IMPLEMENTATION_AUDIT.md) remains the formula-to-code/test crosswalk: explicitly submitted snapshots have numerical rubrics, confidence bounds, gates and pairwise operational comparisons; source authenticity, independence, adjudication and empirical calibration are not proven by arithmetic. Ordinary history is not a qualified benchmark and produces no automatic score/promotion. No empirical score or 98% confidence was produced here.

**Product Complete: NO.** This checkpoint records a connected but restricted native implementation and its unresolved product gates, not a release-complete substitute.
