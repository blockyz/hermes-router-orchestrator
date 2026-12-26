# Operational validation and handoff · 2026-12-26

**4 — Preserve the implementation pending specific missing evidence. Not production-approved.** Keep the reversible controls in `7b143c8b2b43050f65778431fd4d88be8930ede4` on the mission branch. Do not deploy the candidate over a legacy installation. The real registry has no reviewed managed binding and no fresh allocation. No authorized paired inference was possible. The practical cost of manual allocations and the quality per accepted request are unresolved.

Base `8af9c27203ea8e82dd3c2991f7ceffc6a6f7e60d`. Independent B checkout at remote `73ef4c023a3e651af8d12347a3f8fd4a62d01df6`; local protected Skill branch deliberately left at `cec881bccc1d15c8d87637bad5e0b93395d7936c`. No merge, production install or credentials change. [Architecture](docs/SYSTEM-ARCHITECTURE.md) · [policy and evidence gaps](docs/PROVIDER_INVENTORY.md) · [activation and migration](desktop_router/README.md).

## What changed the decision

The full Router already relies on Hermes for planning. Native Skill-only can delegate concurrently and join values but its fast path explicitly skips routing for simple answers. No equivalent native enforcement of claims, recovery or dependency acceptance was demonstrated. A thin control plane could retain those guarantees only with verified native handoffs. Do not drop the checked parent or replace it with a prompt on this evidence.

Before repair, six simultaneous Uno reservations won, an absent allocation still permitted acceptance, and reversing aliases after a 429 sent a second request. A timeout allowed another parent through the same pool. Inventory order beat supplied evaluation data; an unscored held Main also invalidated the specialist comparison. The new tests reproduce these failures. Resource eligibility now precedes ranking. Main remains last. Capacity filtering is shared across managed and legacy worker requests. No extra model or scoring pass. The extra SQLite claim record tracks local call exposure even on released HTTP rejections. A pending claim may be counted conservatively against both active and rolling limits. This can underutilize a small pool. No promise of dispatch at the earliest possible instant.

## Comparison boundaries

- New installed Python host, isolated home, network denied during Skill expansion, same `Return 42` input: B 13,160 UTF-8 bytes / 237.848 ms, C 4,359 / 66.928 ms via `agent.skill_commands.build_skill_invocation_message`. Ordinary command unrecognized. One B-first sample; cache/order confounded, not tokens, generation or total latency.
- Controlled coding: same initial `def inc(n): return n` and `inc(1)==2` oracle. B expanded the Skill and the harness supplied a native `patch` via `tools.calls.handle_function_call`; isolated Python assertion passed, 42.105 s patch through check. C `desktop_router/host_smoke.py` checked explicit tool arguments, executed candidate tests, changed source and handed off to report, four synthetic HTTP calls including one fallback; three CONSUMED, one RELEASED. Plain invocation denied before runtime. These are tool proofs, not autonomous coding or comparable timings. No provider token observations here. Initial B import used an unavailable module; corrected to `tools.builtin.files.tool`. Bundled interpreter/DLL access and a stale venv launcher failed; used ordinary Python 3.14 with installed venv dependencies and bundled host source, not a running Desktop chat.
- Historical B only: at the pinned Skill commit `experiments/skill-only-vs-router/measurement-data/sheet.csv` and `chain-B.json` show two child streams overlapping 25.003–26.737 s, accepted join `1739:2581`, four calls, 19,481 input + 1,066 output, 36.662 s. Earlier partial pilot 61.993 s / 15,040 tokens. B direct S1 9.494 s / 6,678 tokens; C managed blocked 0.823 s / zero calls; C parent partial 11.482 s / 5,491 tokens; compatibility worker 4.411 s / 95 total only. Not paired B/C results. Four baseline evidence tests passed separately.
- Current B/C live V1–V12: BLOCKED before inference under the same unknown-capacity rule. No proxy listing, quota probe, reserved use or deliberate exhaustion. Need a reviewed common free binding with verified mode, independent unprotected allocation including parent and child traffic, observed cooldown/reset, and bounded host/proxy retry information. Then compare identical acceptance, call shapes, and receipt coverage serially. No inference winner or savings estimate.

## Candidate controlled results

Tests under `desktop_router/`; times are individual JUnit case durations **including fixtures**, not provider latency.

|Scenario|Observed check|
|---|---|
|V1|`test_quality_before_inventory_and_complete_receipt`: one task, external score 95 beats 70, Main held, wire alias a; 1.833 s.|
|V2|`test_feedback_and_summary`: rejected initial proposal corrected through tool feedback, two cases passed and file verified, four calls including summary; 3.834 s.|
|V3|`test_fan_in`: two simultaneous adapter entries required by barrier, three calls and correct join; parallel 3.195 s vs serial 2.907 s. No speedup demonstrated.|
|V4|Same test checks producer IDs/content. `test_required_rejection` blocks third child, retains only accepted artifact.|
|V5–6|`test_uno_race_and_settlement`, `test_alias_window_and_exhaustion`: one of six wins; synthetic shared pool blocks at 59.99 s, accepts at 60.01, denies after second allocation spent; no live Uno binding.|
|V7–8|`test_recovery_chain[1..3]` identical outbound task through independent pools, 429 then alternative; two rejections then permitted Main (2.840 s); terminal rejection stops. `test_rejection_survives_parent` blocks alias replay.|
|V9|`test_timeout_after_tool` unknown hold, unchanged source, no fallback (3.451 s); cross-parent hold checked separately.|
|V10|`test_protected_main`, `test_no_main_permission`, `test_restrictive_policy`: no unauthorized dispatch.|
|V11|Synthetic complete receipt 3 input + 2 output = 5. Fan-in two known receipts = 6 known, third absent, total UNKNOWN. No self-reported usage.|
|V12|`test_parent_oracle` rejects wrong join despite accepted child. Attempt records include selection, response-backed requested alias, reported model when supplied, elapsed time through lifecycle, grants and settlement.|

Coverage input/output are observed subtotals only. Adapter invocations do not prove upstream acceptance; malformed responses and lost replies can lack attribution. LocalProxy makes one POST per invocation. Native agent, Advanced Delegation, CLIProxyAPI and upstream internal attempts are outside this control; no independent provider reconciliation. Only managed worker paths with ordered inventory enforce the allocation projection; low-level APIs are not provider authorization. No automatic replenishment, token escrow, ledger pruning or coordination with unrelated clients. Skill-only V5–V12 enforcement UNKNOWN. No new Desktop or agent-generated comparison.

## Verification ledger

Pre-change focused 32 passed. One root `python -m pytest -q --tb=short --junitxml=<scratch>/final.xml` exit 0: **789 passed, 3 additional subtests**, 666.97 s. XML: 545 orchestrator, 110 router, 61 desktop, 56 root mission, 17 staging. Includes Hypothesis, concurrency, integration, recovery and fault tests. Focused runs not added. Ruff check and compileall on router, orchestrator, desktop_router and both wp2a entry/fixture files passed. Mypy core excluding tests (31 files) and worker/capacity with silent imports (2 targets, overlap) passed. Ruff format check passed for Desktop, capacity and liveness (13); legacy scheduler, registry and operational_slice still fail whole-file formatting, not rewritten wholesale. Final newline normalization only during regression. `git diff --check` clean.

Canonical `router/formal` TLC `-config <name>.cfg <name>.tla`, all exit 0. Generated/distinct/depth:

- DispatchFence 8668/3159/22: Capacity, Bounded, temporal UnknownFence.
- candidate_authorization_lifecycle 183/49/7: TypeOK, EligibleCandidatesValid, RegistrationNotEligible, ActivationRequiresAuthorization, RetiredNotEligible.
- contract_preserving_fallback 317/90/9: TypeOK, CapabilityImmutable, ModeImmutable, SelectedModelSatisfiesContract, FallbackPreservesContract, FallbackCountBoundedByFailures, FallbackChangesModel.
- resource_reservation_safety 14361/4617/9: TypeOK, CapacityRespected, ActiveReservationBounded, ValidStateTransitions, ActiveCountConservation.
- routing_eligibility 8041/1152/9: TypeOK, SelectedModelEligible, NoUnauthorizedSelected, RegistrationNotEligibility.

Unchanged bounded configs including their terminal-state exceptions. Not proofs of SQL, rolling windows, evaluation provenance or upstream behavior.
