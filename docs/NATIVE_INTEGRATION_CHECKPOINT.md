# Native lifecycle integration checkpoint — 2026-12-31

Baseline: `01b09277c721809caab32a5f7525099af0ed9734`, `master`, `X:/hermes-router-orchestrator`. Candidate remains unpublished until the contained public CLI result is reconciled. No production installation, route activation, core changes or provider inference is credited.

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
