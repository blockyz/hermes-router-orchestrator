Historical revision only. M1–M4 remain controlled evidence. See [current status](../PROJECT_STATUS.md).

# Mission completion — checked native execution

## 1. Executive verdict

**PASS WITH EXPLICIT LIMITATIONS** for the bounded native contracts using controlled HTTP. Not a live multi-provider certification or a general repository agent. No default installation or live route upgrade was performed. The host smoke exercises real Hermes dispatch, not interactive Desktop planning.

## 2. Implemented functionality

`desktop_router/__init__.py` exposes 1–8 tasks; `worker.py` validates graph and host authority, supplies explicit contracts and tools. Choose one child for an exact response or CSV, one iterative child for a bounded repair, and split only when independent outputs or different capabilities justify it. Planning is a Skill instruction, not proof that a model always decomposes well. `workspace.py` evaluates candidates without committing them and requires a matching passing candidate before final verification. Legacy single-task input remains available.

## 3. Architecture and integration

The existing turn/call guard starts the private worker. `orchestrator/runtime.py`, `contracts.py` and `operational_slice.py` retain lifecycle, admission integration, accepted artifacts and all-required aggregation; an optional LF join checks integration separately. `cliproxy_adapter.py` forks isolated conversations for safe ready batches. `router/recovery.py` permits reselection, not model choice. Access, grants, atomic reservations and settlement still gate dispatch. No model scoring formula added. See [runtime](../request-runtime.md).

## 4. Multi-task and multi-model evidence

In `desktop_router/test_managed.py`, test_csv accepts exactly one parsed row and rejects wrong columns or extra records. test_feedback_and_summary uses a synthetic Koskon agent: wrong candidate → failed observation → corrected candidate → passing observation → verified write → WowRouter text summary. Four adapter calls, not four agents. test_fan_in uses x and y → report, a two-party barrier for actual overlap and a serial control. test_required_rejection preserves a, rejects b and blocks c. test_parent_oracle fails the parent despite a successful child. Only adjacent ready independent read-only tasks are batched; no general concurrent file writes.

## 5. Main fallback

M1–M4: test_recovery_chain exercises zero through three HTTP 429 rejections. In M3 `build` keeps its input and exact criterion through z/Koskon → a/WowRouter → sealion coding/Sealion. Each attempt consumes a grant under its own reservation. Only the third returns accepted `ok`; its role is main_worker. A third rejection stops without recursion. M5 covers reserved, disabled, incompatible, missing tool evidence, no consent and common pools. M6 timeout after a dry-run holds UNKNOWN_OUTCOME without replay. The installed smoke additionally exercises 402 → Main on a dependent report. No planner call is made by the worker. Recovery is deliberately narrow: no speculative retry of tool effects, ambiguous 5xx, or rejected output. Main may be the only eligible worker if explicitly authorized. It must be identified by the configured route, not an alias guessed by the planner.

## 6. Product value

The [comparison](../PRODUCT_VALUE_AND_DIFFERENTIATION.md) separates native capabilities from enforced checks. The [validation protocol](../PRODUCT_VALIDATION_PROTOCOL.md) defines A/B/C comparisons and S1–S11. No measured advantage over professional Skills is claimed.

## 7. Provider knowledge

`router/registry.py` projects approved bindings from the [existing inventory](../PROVIDER_INVENTORY.md). `router/scheduler.py` previously let alphabetical IDs resolve missing comparisons. Managed requests use filtered operator order instead, retaining existing comparable evidence policy, holding Main last and recording rejection reasons. Unordered legacy tie behavior remains. Internal admission is not upstream quota. No evidence auto-promotion.

## 8. Verification results

Run from repository root with TMPDIR=E:/hermes/cache/scratch. [Module ledger](verification.md) and [formal commands, configurations, hashes and search results](TLC.md).

* `python -B -m pytest -q --tb=short --junitxml=E:/hermes/cache/scratch/hro-completion.xml` — 771 passed plus 3 subtests, 782.80 s. Includes unit, integration, operational E2E, property, cancellation, concurrency, fault injection and regression coverage. An earlier 550 s command timeout was not counted. Synthetic liveness can expire on long runs; conftest refreshes only between tests, never changes production TTL.
* `python -B -m pytest -q desktop_router orchestrator/tests/test_acceptance_properties.py router/tests/test_scheduler.py --tb=short --junitxml=E:/hermes/cache/scratch/hro-delta.xml` — 56 passed, 89.60 s after CSV, capability, consent and pool hardening. 29 managed tests. Combined 778 distinct cases, not 827. `python -m pytest --collect-only -q` — 778. Not a single final-snapshot full run.
* `python -m ruff check .` clean; `python -m ruff format --check desktop_router router/recovery.py --output-format concise` 11 formatted (scoped, not repository-wide); `python -m mypy .` no issues in 81 files under existing untyped-body settings; `python -m compileall -q desktop_router router orchestrator staging` exit 0. No wheel manifest; installation is the copied plugin plus source checkout. No CI claim.
* Five TLC runs returned 0, no errors, empty queues: DispatchFence, candidate_authorization_lifecycle, contract_preserving_fallback, resource_reservation_safety, routing_eligibility. Finite checks do not certify Python or the new ordering.

## 9. Operational verification

`<Hermes-venv-python> -IB desktop_router/host_smoke.py <bundled-hermes-agent-source>` with Windows HermesBundled 2026.8587.2368.0: install in fresh home, real PluginContext, invoke_hook and handle_function_call, installed worker, real filesystem and ledger, synthetic proxy inventory/responses. Ordinary invocation denied; explicit hybrid accepted. Older environment alone lacked strict_args and tool-call identity. No new live provider requests. [Historical evidence](../../desktop_router/evidence/workspace.json) covers one prior bounded response only.

## 10. Accounting

Smoke: four adapter requests, one fallback, no same-route retries, three consumed reservations and one released. Tokens unknown; no estimate made. Fan-in fixture reports six known synthetic tokens and unknown total. Worker wall time excludes external chat, proxy discovery before execute and UI; hidden upstream consumption and planner tokens are not observable here.

## 11. Remaining limitations

Requires compatible host and reviewed bindings; old inventories may block. No arbitrary checkout, unrestricted shell, subjective judge, background probes, automatic outcome reconciliation, guaranteed upstream concurrency or production latency evidence. The host must enforce exclusive disposable workspace ownership. A hard process kill cannot certify rollback. No live config, credential, protected capacity, default Main or production DB changes were needed.

## 12. Git delivery

`mission/on-demand-router-skill`, start 5c64d867a63b46edb963c39081e1c8ce52817ebe. Implementation 9873a7cebc5a76bd83f1c25805aa1186756d5503 pushed and remote verified. Local and remote main e1c1540815bd740be42e38b4c322a209fb3d299d unchanged. The evidence commit containing this report is the delivery tip at publication. Resolve without a self-referencing hash: `git log -1 --format=%H -- docs/mission-completion/FINAL_REPORT.md`; compare with `git ls-remote origin refs/heads/mission/on-demand-router-skill`. Exact paths: `git diff --name-only 5c64d86 HEAD`. No merge.

## 13. Next action

Review an existing route's evidence and matching host version before a disposable, explicit Desktop pilot. Do not mark historical evidence as new tool verification.
