# Interrupted fallback continuation and active Agentic audit

## Verdict and authority

Canonical source `X:/hermes-router-orchestrator`, branch `master`, intake HEAD `2f1e2c9824935adc1403efbcda8c5f1ca450e7b1`. This delegated work does not commit/push or change shared checkpoint/status/index files. **Safe incomplete fallback continuation implemented; active interrupted tool conversations remain deliberately fenced. Product Complete is not asserted.** No live provider calls, quota probes, profile edits, production activation, historical Run replay or historical settlement occurred. Tests use new synthetic identities, disposable SQLite and a transport with no network implementation.

## Root cause and narrow repair

`OperationalMultiProviderSlice.execute_task` previously retained only completed Tasks. A crash after a definitive first rejection and before/during its next fallback lost the in-memory `previous` reservation and Attempt list. Restart began at the initial reservation; a RELEASED rejection could produce an empty Attempt list, while a claimed next invocation could be hidden behind the first reservation. The system did not replay, but it could neither safely advance nor reconstruct the fallback lineage.

New `runtime_progress` rows in the existing SQLite ledger retain the Router-approved definitive boundary before the next fallback admission. These are **evidence, not authorization**. On restart:

- Bind the original request fingerprint through the existing checkpoint mechanism.
- Verify every saved Attempt's Run, Task, number, selected route/pool, definitive RELEASED/CONSUMED settlement and exact chained idempotency key (`Run:Task`, then `recovery/previous-reservation`).
- Re-run the existing Router recovery policy; reject tool-session progress and unqualified/ambiguous evidence.
- Reconstruct the existing lifecycle coordinator, preserving the original Run/Task and prior Attempts, usage and route/pool exclusions.
- Ask Scheduler again under current inventory, pinned Main and current grant/admission constraints. An exact undispatched next reservation can be re-admitted, never replaced to bypass its constraints.
- A claimed/sent next Attempt remains UNKNOWN and is not replayed. Its historical exposure remains in SQLite.

Each continuation/fallback continues through the existing protected dispatch boundary, new admission/reservation and fresh grant use. No native Hermes planner/Agent lifecycle is replaced. The completed Task checkpoint still takes precedence; no extra model call is used for recovery/reporting. A progress write failure stops before the next fallback send; missing old progress cannot be fabricated.

## Active Agentic conversation audit: precise blocker

`orchestrator/agentic.py:Conversation` keeps `history`, seen tool-call IDs and completed tool results in memory. `execute` authorizes each effect, invokes handlers and appends observations, but there is no durable per-effect intent/completion receipt atomically coupled to those handlers. Current Task checkpoints are written only after the Task loop exits. SQLite reservation consumption proves a physical model response was received, not that an individual tool completed or which observation it produced.

Consequently a process can die after a completed authorized tool and before the next admission. A fresh process cannot prove the observation bytes, workspace/tool implementation identity or whether a partially executed batch had effects. Re-running handlers, inventing observations, using CONSUMED as acceptance, or migrating this active session to another provider would be unsafe. This patch does none of those. Even the newly tested completed read/test tool boundary remains fenced because there is no trusted durable observation checkpoint. General active-conversation resume is **NOT IMPLEMENTED**, not a provider-access limitation. A future compatible native lifecycle checkpoint must bind exact history/IDs/tool identity and effects, and retain an intent fence for every ambiguous tool boundary before it could be adopted safely.

## Executed evidence

Tests in `tests/test_fallback_continuation.py` invoke actual fresh subprocesses and `os._exit(73)` abrupt interruption; the synthetic transport independently journals sends. The first corrected regression run reproduced **3 failed in 33.74 s** at missing fallback Attempt lineage (a prior first run also exposed a fault-injection class-identity mistake, corrected before repair).

Eight new cases cover:

1. crash after definitive 429, before next selection;
2. crash with next reservation created but unclaimed;
3. crash after next physical send, preserving UNKNOWN/no replay;
4. definitive received 503 counted/CONSUMED then safe next route;
5. revoked next route, no send;
6. saved progress with now-ambiguous settlement, fail closed;
7. failed progress persistence, no next send or speculative restart;
8. completed active tool then abrupt exit, no repeated model/tool effects.

Positive cases assert same Run, unchanged first reservation/settlement, fresh fallback reservation/grant consumption, exactly `z,a` sends, ordered initial/fallback lineage, accepted output and cached-repeat equality. Negative cases assert no additional sends; active-tool case asserts exactly one tool journal entry across restart.

Final command:

```text
python3 -B -m pytest tests/test_fallback_continuation.py tests/test_same_run_recovery.py tests/test_recovery_accounting.py desktop_router/test_managed.py -q --basetemp=E:/hermes/cache/scratch/continuation-final --junitxml=data/verification/recovery-continuation/final.xml
57 passed in 227.01s; exit 0

python3 -m ruff check orchestrator/checkpoints.py orchestrator/operational_slice.py tests/test_fallback_continuation.py
All checks passed; exit 0

python3 -m mypy orchestrator/checkpoints.py orchestrator/operational_slice.py
Success: no issues found in 2 source files; exit 0
```

Earlier intermediate focused gate: 53 passed in 246.71 s. Final eight-case shard: 8 passed in 63.98 s (`data/verification/recovery-continuation/negative.xml`). These are overlapping executions, not additive unique test counts. Final combined unique count is 57. Public CLI/install acceptance and whole-tree gates belong to the parent/CLI workstream; these subprocess tests are not public CLI proof. No scoring mathematics were modified or audited here.

## Changed paths and remaining limitations

Production: `orchestrator/checkpoints.py`, `orchestrator/operational_slice.py`. Tests: `tests/test_fallback_continuation.py`. Report: this file. Evidence: `data/verification/recovery-continuation/{focused,negative,final}.xml`.

Existing retained ledgers are not migrated by a probe or used for execution. Only a future authorized invocation creates the additive progress table. Older interrupted chains without saved progress remain fenced/incomplete. A crash between definitive settlement and progress commit remains a precise evidence gap, not replay permission. SQLite remains trusted execution truth; hostile operator edits to the ledger are outside the trust model. Token usage remains UNKNOWN when absent. Live route qualification, provider limits and production activation are unchanged/unverified. No child commit/push, note/status/index edits, or `desktop_router/worker.py` changes were made.
