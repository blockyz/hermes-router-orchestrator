# Same-Run recovery and dispatch accounting evidence

## Scope and verdict

Source `X:/hermes-router-orchestrator`, `master`, baseline `9e537b4ef7df43755a20bd68620fb78cf0e1cddd`. No commit or push by this delegated implementation. **Deterministic recovery acceptance PASS; Product Complete not asserted.** Public Hermes CLI acceptance belongs to the separate CLI workstream; these are real Python subprocess restart tests, not public CLI evidence. No live providers, normal profiles, or retained `data/runtime/hermes` ledgers were used or modified by this workstream.

## Implementation and ownership

- `desktop_router/worker.py`: serialize a Run executor with a kernel-released lock; fingerprint conflicts remain rejected. Only checkpoint-aware NULL reports can resume; legacy NULL reports stay UNKNOWN. Retain original context and pinned session Main. Issue fresh grants/current route evidence; these never inherit dispatch permission. Preserve prior task history on resumed delivery. Do not hide accepted children merely because all current routes are revoked.
- `orchestrator/checkpoints.py` (new): store request hash, completed Task response and criterion evidence in the same SQLite ledger. No prompt/contract bodies are added; only hashes plus minimum output/acceptance artifacts. Rehydrate acceptance with the existing authoritative evaluator, not a fabricated SUCCEEDED flag. Kernel lock has Windows CRT and POSIX implementations; Windows contention is tested, POSIX is not exercised here.
- `orchestrator/runtime.py`, `operational_slice.py`: opt-in durable checkpoints for the Worker, including forked branches; reconstruct accepted children and dependency artifacts before remaining tasks. Stable reservation-backed `attempt_id` / `invocation_id` fields bind each one-call Attempt in returned evidence. Existing lifecycle and Router recovery remain owners; there is no second execution loop or alternative selector.
- `orchestrator/integration.py`, `router/scheduler.py`: find the original idempotency reservation, restrict candidate admission to its exact route/pool and subtract its pending exposure once. Scheduler still applies full current qualification and atomic claim checks. An already claimed uncompleted attempt becomes UNKNOWN_OUTCOME; a CONSUMED call lacking a completed Task checkpoint stays consumed but has incomplete acceptance/output evidence and is not replayed.

## Concrete accounting defect and repair

A restarted executor has `adapter_invoked=False`. Passing that flag to `finish_call` deleted an old `pool_calls` row, including an UNKNOWN hold or a completed CONSUMED call. New failing assertions demonstrated all four crash cases losing their pool rows. Recovery now skips settlement when it did not dispatch, and Scheduler additionally permits no-send unwinding only for a definitively RELEASED reservation. UNKNOWN/CONSUMED pool records are retained. `claim_dispatch` already encloses pool-call insertion and `dispatched_at` update in the same BEGIN IMMEDIATE transaction; injected SQLite triggers verified both writes roll back together without a send.

## TDD and restart matrix

`tests/test_same_run_recovery.py` and `tests/test_recovery_accounting.py` are new. Tests create disposable ledgers and UUID logical origins, then launch actual fresh processes. Abrupt boundaries use `os._exit(73)` (no interpreter cleanup); restart is another process. Synthetic transport writes an independently inspected send journal and never opens a socket.

| Boundary / invariant | Assertion |
|---|---|
| RESERVED, before claim, width=1 | same reservation resumes; exactly first+second sends; both consumed |
| accepted first child | first response/acceptance/artifact restored; only second dispatched |
| final host report persistence fails | completed Tasks restore; exactly two total sends, no replay |
| claimed, before adapter | UNKNOWN hold; zero sends; dependent blocked |
| adapter sent, no response | UNKNOWN hold; one send; dependent blocked |
| response settled before Task checkpoint | CONSUMED preserved; output/acceptance incomplete; no replay |
| Task checkpoint write error | failure escapes without replay; restart preserves consumed exposure |
| current routes revoked | accepted first child preserved; second cannot send |
| changed incoming contract | fingerprint conflict, original reservation unchanged, no send |
| simultaneous Run executor | second process returns UNKNOWN/busy, no send |
| claim/pool/checkpoint-bind writes fail | zero sends; no committed dispatch marker or pool claim |
| historical accounting | UNKNOWN/CONSUMED pool rows unchanged by fresh executor no-send |

Initial continuation tests failed with the old blanket UNKNOWN result (2 failures). UNKNOWN reporting tests then failed because execution_outcome was missing (4 failures). Pool-row assertions failed because rows were erased (4 failures). Explicit identity assertions failed with KeyError (2 failures). Revoked-route preservation failed because accepted child was overwritten as blocked (1 failure). Each corresponding repair was verified green. Additional negative tests passed against already fail-closed boundaries and required no new production behavior.

## Final executed gates

```text
python3 -m pytest tests/test_same_run_recovery.py tests/test_recovery_accounting.py tests/test_scheduler_capacity_mission.py tests/test_dispatch_boundary.py tests/test_process_restart.py tests/test_concurrency_subprocess.py desktop_router/test_managed.py tests/test_host_delivery.py tests/test_offline_repair.py -q --basetemp=E:/hermes/cache/scratch/recovery-gate-final2 --junitxml=data/verification/recovery-mission/focused.xml
91 passed in 278.38s; exit 0

python3 -m ruff check desktop_router/worker.py orchestrator/checkpoints.py orchestrator/runtime.py orchestrator/operational_slice.py orchestrator/integration.py router/scheduler.py tests/test_same_run_recovery.py tests/test_recovery_accounting.py
All checks passed; exit 0

python3 -m mypy orchestrator/checkpoints.py orchestrator/runtime.py orchestrator/operational_slice.py orchestrator/integration.py router/scheduler.py
Success: no issues found in 5 source files; exit 0

git diff --check
exit 0 (line-ending warnings only on concurrent workstream files)
```

Independent XML parse: 91 tests, 0 failures, 0 errors, 0 skipped, 278.356 seconds. XML SHA256 `f0d8f22546e751230cae0914b1aaff1866f5f58e302baf40fd3a2b874ed169ea`.

## Parent integration repair — disk artifacts

Read-only review reproduced `FileExistsError` on same-Run disk artifact restoration and acceptance of a different root. New `orchestrator/tests/test_artifact_recovery.py` initially returned 2 failed / 3 passed (9.83 s). Parent repaired `RuntimeCheckpoints.artifact_root` to durably bind path/device/inode, reject preexisting/replaced/different directories and verify all existing file bytes against accepted Task checkpoints. `artifacts.materialize(..., recover=True)` reuses exact matching files without replacement, preserving identity and downstream inputs. A crash between directory creation and durable root binding remains fail-closed; it does not adopt an unbound directory.

GREEN command: `python3 -B -m pytest -q orchestrator/tests/test_artifact_recovery.py --basetemp=E:/hermes/cache/scratch/artifact-green --junitxml=data/verification/product-mission-1230/artifact.xml` → **5 passed in 10.74 s**, exit 0. Full Ruff across desktop_router/router/orchestrator/scripts/tests passed, and configured Mypy plus project component passed (69 source files). Public CLI harness was rerun after these source changes at `data/verification/product-mission-final-cli`, exit 0. Complete regression is pending.

## Regression repair — UNKNOWN projection

Final combined regression exposed `tests/test_host_identity.py::test_no_replay[crash]`: resumed ambiguous dispatch stayed fenced but the parent report was projected as FAILED instead of UNKNOWN (1 failed, 1024 passed, 3 subtests, 1087.82 s). Parent repaired final Worker projection to derive UNKNOWN from any durable UNKNOWN_OUTCOME reservation, preserving no-replay semantics and refusing parent acceptance. Focused identity/recovery/accounting rerun: **20 passed in 74.01 s**, Ruff passed. Final full-suite rerun is pending; failed XML is retained at `data/verification/product-mission-1230/full-final.xml`.

## Final combined verification

UNKNOWN projection is limited to prior persisted Run context: fresh ambiguous failures retain FAILED while resumed interrupted Runs report UNKNOWN; both remain unaccepted and fenced. Combined managed/identity/recovery tests: 53 passed, 208.91 s. A later public parallel test exposed a settlement race; `consume_reservation` now completes the corresponding pool call in the same SQLite transaction. A deterministic test interleaves the sibling claim before the executor finish callback; focused accounting/capacity: 8 passed, 9.63 s.

Final whole regression: `python3 -B -m pytest -q --ignore=data --tb=short --basetemp=E:/hermes/cache/scratch/atomic-regression --junitxml=data/verification/product-mission-1230/atomic.xml` → **1026 passed + 3 subtests, 1047.35 s**, exit 0. XML: 1029 records, no failures/errors/skips; SHA256 `1b9fb238189e4d4340a91a10987c798950f4cea895b4bf17b80da61611525bfc`. This supersedes pending-run statements above. Final synthetic public CLI acceptance passed at `data/verification/atomic-publish-cli`.

## Boundaries and limitations

- Recovery never reconstructs a missing provider response or repeats tool/filesystem effects. An interrupted active Agentic conversation without a completed Task checkpoint remains fenced; accepted completed Tasks of either mode can be restored. No active tool-state migration or speculative replay was added.
- Expired undispatched reservations and newly ineligible/revoked routes remain blocked, not silently reidentified. Recovery does not widen the original Task Contract or invent a fresh Run/Attempt to bypass those gates.
- An interrupted fallback chain without a completed Task checkpoint remains no-replay/incomplete rather than inferring permission to retry. Existing complete Task checkpoints retain all earlier failed Attempt evidence.
- SQLite is execution truth; executor lock files contain only one nonsecret byte, not lifecycle data or authorization. Lock files are deliberately not unlinked (unlinking while waiters hold handles could split ownership).
- Full final-tree regression, installation/public CLI acceptance and publication remain parent responsibilities. No scoring mathematics was edited or audited by this workstream.
