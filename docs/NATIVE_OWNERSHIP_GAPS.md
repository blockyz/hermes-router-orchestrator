# Native ownership reconciliation — 2026-12-31

Owner decisions supersede historical runtime restrictions. Source baseline: `a44f20494788401011432a31a260c0d2e1134798`, canonical `X:/hermes-router-orchestrator`, `master`. This is a source audit, not a live-provider acceptance report.

## Confirmed gaps and acceptance requirements

| Gap | Current implementation | Required verification before closure |
|---|---|---|
| Retry ownership | `desktop_router/__init__.py:277–295,330–331` imports native policy helpers; Worker HTTP remains `worker.py:252–267`; `operational_slice.py:739–745` executes retries. Policy reuse is not native lifecycle ownership. | Native Specialist and Main retry lifecycle, independent of fallback consent; fresh admission/accounting for each physical send; definitive exhaustion → qualified Scheduler fallback; ambiguous send → no replay. |
| Request restrictions | `worker.py:112–148,173–219` equates workspace with coding/AGENTIC and other outputs with consultation/ONE_SHOT, restricting dependency artifacts. | Native task capabilities/mode/tools independent of optional exact/CSV/project verification adapters; long objectives and noncoding iterative tasks. |
| Artificial ceilings | `worker.py:191–192,219,376,620–678`, `project.py:41–43`, `delivery.py:195` impose token, iteration and deadline defaults. | Native/user lifecycle settings; real route/protocol constraints; capacity estimates separate from generation; fallback retains full objective. |
| Parallel permissions/tools | `project.py:37–69,108–122`, `workspace.py:144–168` and `worker.py:681–692` provide a restricted fixture tool system. | Hermes-native tools and trusted permission/workspace context. Retain traversal/race and uncertain-effect safety; do not simply delete checks. |
| Native planning/delivery | `delivery.py:318–330,366–405,454–456,486–493` constrains tool rounds and simple completion. | Ordinary native tools, direct simple Main completion and native continuation remain available without presenting substitute work as managed delivery. |

## Native integration boundary found; remaining external seam

Installed Hermes exposes the public `ctx.subagent_lifecycle` service (`hermes_cli/plugins_context.py:411–416`). `SubagentLaunchRequest` and service methods in `agent/subagent_lifecycle.py:269–378` launch the actual native child lifecycle, ultimately `child.run_conversation` in `agent/subagents/child_run.py:1182–1192`. This is the correct direction for replacing the custom Worker agent/tool/retry lifecycle, not another HTTP wrapper. Provider/model must bind to a configured native provider. Session Main remains unchanged.

The public facade rejects working-directory overrides, blocked_tools and per-launch timeout; toolsets can only narrow inherited permissions. Handles are process-local, duplicate correlation IDs are not idempotent relaunch keys, and reconnect after restart does not spawn replacement work. It does not expose a separate per-launch native-fallback policy field or a proven strict exactly-one-call option. **Correction from fresh public API review:** explicitly pinned provider/model children do not inherit the parent cross-provider fallback chain; this existing public pinning is usable fallback control, although it does not prove auxiliary/credential rotation or exact account-pool identity. See [fresh seam findings and upstream contract](NATIVE_SEND_SDK_REQUIREMENTS.md). Do not bypass these boundaries with private child fields.

SDK `llm_request` BlockRequest and `llm_execution` middleware can block **before forwarding**; `pre_api_request` is observer-only (return ignored, exceptions swallowed). Legacy execution callbacks may fall through on exception and must not enforce mandatory admission. A post-forward exception preserves a successful downstream response, so it cannot retract a send or reliably prevent its subsequent tools. Presence of middleware is itself required; no registered chain means direct transport.

**Blocking gap for the complete per-physical-send contract:** one `llm_execution` entry is not always one physical request. Source inspection found native streaming reconnects inside `_StreamingCall` (`agent/chat_completion_helpers.py:3444–3467,3866–3879`), 5xx diagnostic reissue (`agent/chat_completion_stream_monitor.py:270–318`), Codex HTTP replay (`agent/codex_headers.py:163–209`), and cache warming (`agent/prompt_cache_lifecycle/warmer.py:822–853`) below/outside that boundary. Observer hooks cannot fence an internal ambiguous resend. Request-scoped SDK max_retries=0 alone does not close these paths.

A supported lower-level per-wire-attempt admission/result seam covering these sends is not established in the inspected API. This is an **integration capability gap**, not a Provider quota/documentation problem or a reason to stop unrelated implementation. Do not claim native execution plus universal admission/no-replay from an outer middleware swap. Do not remove native retries, monkey-patch private hooks, modify installed Hermes core, recreate the external plugin, or weaken UNKNOWN fences to manufacture PASS.

Next integration work: existing external integration must bind Scheduler-selected native Provider/Route, Task/Attempt and child IDs before first admission; retain native tools/permissions and observe native completion; only definitive native exhaustion without unresolved sends/effects may trigger Scheduler fallback. Full acceptance additionally needs the supported physical-send seam and explicit native-fallback ownership. ONE_SHOT needs its own verified boundary. The website remains untouched until these prerequisites are safely satisfied.

References inspected: [native lifecycle API](https://hermesagent.com/docs/developer-guide/subagent-lifecycle-api), [SDK middleware](https://hermesagent.com/docs/developer-guide/plugins/sdk/middleware), [observer hooks](https://hermesagent.com/docs/developer-guide/observer-hooks), [delegation provider plugins](https://hermesagent.com/docs/developer-guide/delegation-provider-plugin). These findings are read-only source/documentation evidence; no native child or live provider was launched to claim acceptance.

## Implemented inactive adapter and reproducible boundary probe

`desktop_router/native.py` now provides the public native lifecycle adapter, without custom HTTP/retry/tool loops or Router token/cwd/iteration/deadline limits. It requires an executable trusted integration with verified per-wire admission, route binding and Scheduler fallback ownership before launch. SQLite commits launch intent; same Attempt cannot relaunch after completion/restart/ambiguous launch. This adapter is **not registered, installed, or activated**; a synthetic guard is only test infrastructure, not evidence of a real enforcement boundary.

`desktop_router/test_native_lifecycle.py` preserves the previous `test_native.py` regression separately. During integration, new tests were moved out of that existing filename so no original tests were lost. Current combined run: `python3 -m pytest -q desktop_router/test_native.py desktop_router/test_native_lifecycle.py tests/test_native_boundary_probe.py --tb=short`: **29 passed, 2.44 s**, exit 0. Ruff four new files passed.

`python3 scripts/native_boundary_probe.py --source-root "C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent"`: expected **exit 2, BLOCKED**; 15/15 inspected symbols present, no missing source files/errors, five physical-send guarantees UNVERIFIED. AST-only probe performs zero inference and no profile/credential reads; it emits source hashes and the proposed upstream contract, not semantic certification. Provider registration/create_client is a supported narrower seam, but fail-open client-default hooks and auxiliary bypasses do not establish universal enforcement. No substitute provider/plugin was installed.

Acceptance is native Windows **CLI in CMD/PowerShell only**, not Hermes Desktop; **Docker and WSL are not required**. Actual CMD preflight `where hermes.exe`, `hermes.exe --version`, `hermes.exe chat --help` passed on v1.1.2. The help confirms native max-turns is unlimited by default and run-budget optional. No new live Skill acceptance is credited.

Independent repair: removed the arbitrary 8000-character objective/expected/CSV text ceiling in both graph/legacy Worker intake. Exact input text is retained; real context/route fit remains required. Three reproductions first failed Invalid child; after repair, 60 combined tests passed in 55.26 s (request-text, managed, methods, routing, owner contract). Owner contract tests protect CLI-only/no Docker/WSL and fixture/native ownership guidance. Source dispatch plugin was not synced or restarted. Token/iteration/fixture restrictions and full native execution integration remain open, not hidden by these narrower passes.

## Follow-up: terminal child is not settled wire/effects

Inactive adapter repair: require trusted `guard.settlement_complete(result)` before releasing enforcement for **any** native terminal state, not merely checking exhausted failure before fallback. SUCCEEDED, FAILED, CANCELLED and INTERRUPTED can coexist with unresolved auxiliary sends/effects. Missing callback blocks before native launch; false/non-True settlement retains UNKNOWN and armed guard, preserves native output unchanged, and denies fallback. Five focused tests failed before the repair. Combined native original/lifecycle/probe tests: **34 passed in 2.91 s**, Ruff clean. No installed activation or CLI execution acceptance; remaining external seam unchanged.

## Adapter safety and minimal durable history follow-up

Independent review found ambiguous success projection, missing exact child-handle identity verification, and terminal persistence before enforcement teardown. Repairs add explicit managed `settlement_status`/`acceptance_ready` without modifying native payload, immutable full-handle comparison, meaningful child IDs, strict True callbacks, FINALIZING before one-time teardown and UNKNOWN quarantine on failure. SQLite updates require exactly one fence row. Additive schema migration and read-only `history()` preserve minimal binding/state/timing/failure/settlement/exhaustion evidence; descriptive eligibility never grants dispatch. New writes exclude payloads and handle capabilities. No native conversations are reconstructed.

Parent verification: `python3 -m pytest -q desktop_router/test_native_lifecycle.py desktop_router/test_native.py tests/test_native_boundary_probe.py` — **62 passed in 7.00 s**; Ruff passed. Tests include migration/read-only history, payload exclusion, identity mutation, teardown faults and same-Attempt cross-instance race. Adapter stays inactive; these passes do not close PC2/PC3 or public CLI acceptance. Fresh API review and remaining mandatory seam: [SDK requirements](NATIVE_SEND_SDK_REQUIREMENTS.md).

## Registry versus conversation checklist

The initial static assessment exists in `docs/route-input.json` and `docs/route-snapshot.json`; `scripts/route_snapshot.py` only writes the latter. Installed Registry has historical benchmark/phase1c/phase1d evidence but no `evaluation`. Inventory projection in `skills/model-intelligence/worker.py` currently omits those historical objects. A metadata-only offline sync must preserve every operational field and existing score, joining exact Provider/Model identities only. No rerun or fabricated empirical score is needed.

“Previous tasks 0/5” belongs to the Hermes conversation TodoStore, not Router model assessment. Installed `tools/todo_tool.py` stores session todos; `gateway/run_turn_progress.py` publishes `todo.updated`; the Desktop numerator counts status `completed`. The five particular historical entries were not recovered. Current session `todo_list` returned an empty list (revision 0); this does not justify inventing or completing historical entries.

Read-only retained-ledger audit found 17 host runs, 16 task-history rows with 23 attempts, and 27 reservations (26 CONSUMED, one RELEASED). Three successful task rows do not imply all-site acceptance, independent benchmark trials, or 98% reliability. Preserve failed and unknown history.

## Verified metadata repair

Implemented `scripts/registry_assessment.py` (offline dry-run by default, explicit `--apply`) and allowlisted `initial_assessment` inventory projection. Snapshot is recomputed from input. Exact Provider/Model joins only; duplicate identities fail. All non-assessment fields, existing scores, historic objects and ordering must remain identical before atomic replacement. Freshness checking is optimistic; concurrent Registry writers must be excluded.

Executed from canonical checkout:

`python3 scripts/registry_assessment.py --registry E:/hermes/skills/model-routing-policy/registry.json --snapshot docs/route-snapshot.json --input docs/route-input.json --apply`

Exit 0, **66/66 matched records updated**, zero unmatched. Registry SHA-256 changed from `c19d00a781c50a4e341094de154cd02de20d8baaafc3e9ce388e2be9b2aacae2` to `daa000eff3d52b138f02135c767d4e1ddc715c34387af368353567b0061ff217`. Repeated dry-run: zero changes. No operational activation or invented quality score. Source and installed MI worker bytes match SHA-256 `b1ad29fcc42a4f41a4ad1ee0097e4e0d9c67655c9e22958535fdd3e14b2adc54`. Installed projection returned 66 assessment records, all quality NOT_PRODUCED, 23 descriptive historical attempts. Only MI worker was synchronized; dispatch plugin files were not synchronized or restarted.

`python3 -m pytest -q tests/test_registry_assessment.py tests/test_model_intelligence_workflow.py tests/test_model_intelligence_e2e.py --basetemp E:/hermes/cache/scratch/registry-assessment-parent-verification`: **37 passed in 21.72 s**, exit 0. Ruff on sync, its tests, MI worker and retained retry-safety test: exit 0. Canonical docs checker: 13 documents, 159 local links, zero errors. No numerical scoring formulas changed; the prior formula audit remains linked in ROUTE_REVIEW.md. Public live CLI acceptance is not established by this offline metadata operation.

## Verification and limits

`python3 -m pytest -q desktop_router/test_retry_safety.py --tb=short`: **16 passed, 43.35 s**, exit 0. These tests verify existing deterministic retry settlement/restart behavior, not the required native ownership integration. Frozen scoring mathematics and 15-principle Bible unchanged. No live-provider calls, website edits, production activation or native runtime completion credited. **Product Complete: NO.**
