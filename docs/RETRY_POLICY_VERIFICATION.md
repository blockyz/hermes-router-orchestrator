# Managed retry policy checkpoint — 2026-12-31

Source: `X:/hermes-router-orchestrator`, `master`; baseline `93b1b3fca306ef3e912a5d96d27483b67566f8a5`.

## Verdict

Offline repair and installed Windows CMD acceptance PASS. This is not a new live-provider qualification or Product Complete verdict. The existing puzzle-brick calculator remains unaccepted; its pre-existing changes are preserved and published as work in progress, not repaired directly outside the Skill.

## Requirement traceability

- `desktop_router/__init__.py:native_retry_schedule` maps installed Hermes classification/backoff policy for definitive 500/503 responses. Backoff indices are 1-based and configured attempt counts are not silently truncated. `desktop_router/test_retry_policy.py` reproduced three RED cases before correction and tests counts 2, 3 and 5 without provider imports/calls.
- `desktop_router/worker.py:_execute` validates the trusted environment schedule, budgets grants and passes policy into `RequestRuntime`; no SDK-internal retry is enabled.
- `router/recovery.py:next_scheduler` requires a matching consumed reservation, send and receipt before selecting a same-route retry. Each retry crosses Scheduler eligibility, admission and a new grant/reservation. Exhaustion returns the existing qualified fallback path.
- `orchestrator/operational_slice.py` preserves attempt lineage and checkpoint count, applies backoff and retains UNKNOWN no-replay. Existing active-tool migration fences remain unchanged.
- `desktop_router/test_routing.py` covers retry then fallback, mixed 500/503 exhaustion, distinct consumed reservations, timeout no-replay and receipt loss with retry enabled. Restart-during-backoff and all capacity-denial combinations were identified as additional coverage, not separately proven by this checkpoint.

## Commands and results

- `python3 -m pytest -q desktop_router/test_retry_policy.py --tb=short`: RED, 3 failed in 1.69 s before repair.
- `python3 -m pytest -q desktop_router/test_retry_policy.py desktop_router/test_routing.py --tb=short`: 21 passed in 8.36 s.
- `python3 -m pytest -q desktop_router orchestrator/tests/test_product.py --tb=short --junitxml=data/verification/retry-policy-tests.xml`: 209 passed in 67.73 s.
- `python3 -m ruff check desktop_router orchestrator/runtime.py orchestrator/operational_slice.py router/recovery.py scripts/offline_cli_acceptance.py scripts/offline_cli_scenarios.py`: PASS.
- `python3 -m mypy orchestrator/runtime.py orchestrator/operational_slice.py router/recovery.py`: PASS, 3 files.
- `python3 scripts/offline_cli_acceptance.py --extended --output data/verification/retry-policy-20261231`: exit 0. Installed public `hermes.exe` through Windows CMD, new contained home inside the canonical checkout. 18/18 assertions, 46/46 file parity. Seven managed CLI scenarios (including expected low-RPM denial and UNKNOWN failure), one MI CLI scenario, three standalone MI checks, four dependency metadata checks and three Skill diagnostics. Synthetic responses and token values; no real provider traffic.
- `python3 scripts/check_canonical_docs.py`: initially 13 documents, 153 links, zero errors; rerun after index update at closeout.

Raw commands, timings, stdout/stderr, transport snapshots and parity remain in the ignored evidence directory above. No persistent profile synchronization or live execution was performed.

## Scoring and outstanding work

No scoring formula or immutable contract changed. Numerical implementation status remains as documented in [the scoring audit](SCORING_IMPLEMENTATION_AUDIT.md); no empirical quality score or automatic promotion was produced.

Next: use a freshly authorized managed Skill contract for the website validation/branding work, then builds and browser acceptance. Never replay historical uncertain Runs. Native conversation/tool recovery remains Hermes-owned; this checkpoint maps policy into the existing managed dispatch boundary rather than implementing a second native agent loop.
