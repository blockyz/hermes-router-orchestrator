# Owner-flow reconciliation — 2027-01-01

Baseline: `3e112550873fe840bf3b88d550a7f165a9c8749f`, `master`, canonical source `X:/hermes-router-orchestrator`. Publication is tracked in note.md and Git. **Product Complete: NO; 98% NOT_ESTABLISHED.**

## Delivered and traceable

| Requirement / verified defect | Code / documentation | Verification |
|---|---|---|
| Preserve descriptive task requirements rather than capability/class only | `desktop_router/native_entry.py:PROFILE_SCHEMA,native_contract,invoke`; `desktop_router/__init__.py:SCHEMA` | `desktop_router/test_native_entry.py:test_native_descriptive_requirements_reach_scheduler_and_child`, malformed/authority injection cases; full checked contract reaches real Scheduler and native descriptive context |
| Do not misrepresent unsupported eligibility dimensions as route verification | `native_entry.invoke` reports `qualification_limitations` for supplied context/repository/named-tool requirements | Same regression asserts UNVERIFIED dimensions; this reports the gap, does not repair all Scheduler qualification |
| Content rejection is not native transport exhaustion | `desktop_router/native_runtime.py:execute_native_recovery` | `tests/test_native_acceptance_recovery.py`: settled REJECTED uses next route, same-pool sibling remains eligible; UNKNOWN/unverified stays single launch |
| Preserve cumulative exclusions, pinned Main-last, contract and no replay | Existing recovery component retained | `tests/test_native_qualified_recovery.py`; independent read-only all-rejected probe observed worker→second→third→main once |
| Product flow/objective governs architecture; no Router execution restrictions or shadow prerequisite | AGENTS, Product Definition/Contract, 00/01/02/03/05/09 guides, system map, request-runtime, validation/failure references, operator guide, Skill and README | Owner/onboarding/flow documentation tests; canonical links; historical unique material retained in Git at baseline |
| One current status and resumable handoff | `PROJECT_STATUS.md`, `note.md` | Stale GO/NO chronology removed from current status, original bytes referenced in Git; note bounded under 14,000 bytes |

No files were physically deleted or moved. Redundant contradictory operative prose was replaced/condensed; historical evidence remains reproducible from baseline Git paths. No frozen scoring/Bible edit, profile/core/credential/provider edit, production sync, protected/retired activation, live inference, direct puzzle-brick implementation or UNKNOWN replay occurred.

## Advisory claims assessed

Confirmed current gaps: connected public native lane is single AGENTIC; delegated native ONE_SHOT/HYBRID and public qualified fallback are not complete; full descriptive intake was missing; context/repository/named-tool qualification remains unverified. The shared Scheduler and recovery components exist, but their existence alone is not public integration. Main is session assignment, not mode. Safely settled content rejection must not wait for transport exhaustion or exclude a healthy pool; repaired in component recovery.

The report's suggested removal of the >=5 effective-RPM AGENTIC floor was not adopted: it is an existing explicit operational rule, distinct from capability evidence. Initial documentary assessment is permitted without inventing empirical quality. The scoring formula was not replaced to solve incomplete evidence. No claim that every advisory defect was fixed or every historical observation reproduced.

## Independent review and residual risks

Review batch `deleg_619a5459` found a concrete limitation: expanded intake preserves context_budget, required_repository_access and named required_tools, but Scheduler does not verify all of these. The caller now receives explicit qualification_limitations=UNVERIFIED; descriptive preservation does not establish full task qualification. Review found no new recovery-loop defect; same-pool rejection, cumulative exclusions, Main-last and contract snapshots held in its contained probes. Schema permits some strings that stricter runtime validation rejects (whitespace/UNKNOWN); this is fail-closed usability debt, not dispatch permission.

Upstream #181146 is not a blanket prerequisite for repository work. Actual installed native FAILED/ready can precede inner worker closure, so deleting settlement checks would be unsafe. Bounded plugin LLM access can cross routes in auxiliary recovery; inspecting its returned identity after dispatch cannot enforce Scheduler exclusivity. Keep ONE_SHOT/fallback inactive where these guarantees are absent, and continue independent mode inventory/dependency/reporting/installation work. Do not build a parallel native retry engine or fabricate receipts.

## Executed gates

1. RED semantic rejection: `python3 -m pytest -q tests/test_native_acceptance_recovery.py --tb=short` → 1 failed, 2 passed/3.47 s. GREEN plus existing recovery → 21 passed/6.08 s.
2. Pre-review combined affected runtime command (final command below without owner/onboarding/flow/scoring modules) → 526 passed/276.41 s, exit 0, `data/verification/owner-flow-runtime.xml`.
3. Final affected command:

```text
python3 -m pytest -q desktop_router tests/test_native_acceptance_recovery.py tests/test_native_qualified_recovery.py tests/test_native_claim_revocation.py tests/test_native_intelligence_history.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py tests/test_owner_contract.py tests/test_repository_onboarding.py tests/test_flow_architecture_docs.py tests/test_scoring_math.py --tb=short --junitxml=data/verification/owner-flow-final.xml
```

**549 passed in 155.16 s**, exit 0. Counts overlap earlier gates; do not add them. Ruff `python3 -m ruff check desktop_router router tests/test_native_acceptance_recovery.py tests/test_flow_architecture_docs.py` passed. Canonical links at runtime freeze: 16 documents/169 links/0 errors; final reporting edits have a separate final check. Onboarding initially failed because note exceeded 14,000 bytes; note was condensed, then 14 owner/onboarding/flow tests passed/0.66 s before final combined gate.

4. Fresh final-source `python3 scripts/native_cli_acceptance.py --review --controls` → exit 0, `data/verification/native-cli-e69e8435e24e`. Installed public **Windows CMD** default 10/10 in 15.752 s, review 12/12 in 12.736 s; separate installed API controls 9/9 in 0.458 s. Parity is checked against installed candidate bytes. `result.json` explicitly retains fixture_only=true, acceptance=UNVERIFIED, live_qualification=NOT_TESTED and UNKNOWN reservation holds. Earlier same-mission CLI `native-cli-a9f803f8945b` is retained, not pooled as independent quality evidence.

Public command shapes (exact executable/CMD quoting and ephemeral endpoint are retained in commands.json):

```text
hermes.exe chat --provider custom --base-url http://127.0.0.1:38049/v1 -m planner -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Return NATIVE_CLI_FIXTURE_OUTPUT only; do not use tools."
hermes.exe chat --provider custom --base-url http://127.0.0.1:38049/v1 -m planner -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Review the fixture using contract.profile capability REVIEW and task_class review. Return NATIVE_CLI_FIXTURE_OUTPUT only."
```

These are actual synthetic transport checks, not fabricated live provider outputs. No full repository/formal/Mypy/performance or complete scoring pipeline re-audit was performed; do not call affected checks a full release gate.

## Scoring implementation audit

Existing [formula-to-code/test audit](SCORING_IMPLEMENTATION_AUDIT.md) remains the detailed crosswalk. `router/scoring.py` and `scoring_math.py` implement supplied-snapshot numerical rubrics, bounds, gates, paired comparisons and operational preference; source authenticity, independent adjudication and empirical calibration are not proved by arithmetic. This increment changes neither numerical sources, frozen v1.0 nor Bible. Final affected suite includes scoring_math regression only, not new model scores or a complete empirical assessment. Ordinary history remains `quality_score: NOT_PRODUCED`; no automatic update/activation.

## Resumed final-source verification

Two further confirmed defects were addressed without treating unavailable evidence as capability:

- `desktop_router/native_bridge.py:_claim,read_native_history` and `native_runtime.execute_native`: retain `task_contract_hash` before launch, additive locked migration, legacy missing hash remains null. `tests/test_native_contract_fingerprint.py` first failed with missing hash (1 failed/2.50 s), then bridge/history/recovery combined 122 passed/25.56 s. Private objective/acceptance/reference content is not stored in the row. Installed fresh-process history also exposes both exact hashes.
- `router/registry.py:managed_evidence`: alternate-mode tool evidence must use that mode's own literal boolean `tool_calling=True`; primary ONE_SHOT tools cannot qualify AGENTIC. `tests/test_prepared_mode_tool_evidence.py` adds 18 cases. RED 1 failed/5.28 s; GREEN including methods/managed/router tests 168 passed/68.90 s.

Independent qualification inspection found no sound route-bound usable-context, named-tool compatibility or repository-scope evidence in the current schema. Advisory provider facts are not native-route verification. Those limitations remain UNVERIFIED; neither a model assertion nor fabricated fields close them.

Final fresh command (exit 0, **722 passed in 201.05 s**, counts overlap all earlier runs):

```text
python3 -m pytest -q desktop_router router/tests tests/test_native_acceptance_recovery.py tests/test_native_qualified_recovery.py tests/test_native_claim_revocation.py tests/test_native_intelligence_history.py tests/test_native_contract_fingerprint.py tests/test_prepared_mode_tool_evidence.py tests/test_installed_operator.py tests/test_native_cli_acceptance.py tests/test_owner_contract.py tests/test_repository_onboarding.py tests/test_flow_architecture_docs.py tests/test_scoring_math.py tests/test_scoring_pipeline.py tests/test_scoring_extended.py tests/test_scoring_integration.py tests/test_scoring_validation.py tests/test_scoring_boundaries.py --tb=short --junitxml=data/verification/owner-flow-resume-final.xml
```

Ruff on desktop_router/router and all four new tests passed. `python3 -m mypy router/scoring.py router/scoring_math.py router/intelligence.py` passed (3 source files). This expands deterministic numerical regression coverage; it changes no scoring mathematics, proves no evidence authenticity/calibration and creates no model quality score. Full repository/formal gates were not run.

Fresh `python3 scripts/native_cli_acceptance.py --review --controls` exit 0; `data/verification/native-cli-927e80edf814/result.json` has Windows CMD default 10/10 (34.420 s), review 12/12 (26.209 s), and separate installed API controls 9/9 (1.895 s). Same public command shapes above, ephemeral endpoint `http://127.0.0.1:1760/v1`. Source parity, output hashes, launch-intent ordering and UNKNOWN holds pass. `history-controls.json` retains nonnull contract hashes for worker and review-worker. This is contained synthetic traffic, not live qualification; acceptance stays UNVERIFIED and settlement UNKNOWN. No default-profile mutation or production activation.

Independent final source review `deleg_ca3e417f` found no concrete high/medium defect in fingerprint privacy/migration, mode-local evidence, descriptive intake or settled-content fallback. It ran no tests and does not establish public integration. It notes missing direct coverage for mixed semantic-rejection/transport-failure/Main-last chains; existing basic and separate recovery regressions remain the stated coverage. Final review/publication is recorded in note.md. The resumed changes do not close PC2–PC7; route-specific authoritative settlement/exhaustion, supported same-route bounded ONE_SHOT, dependencies/HYBRID and full semantic public/live acceptance remain outstanding.

## Next executable work

Finish mode-specific prepared inventory and dependency/acceptance integration without inventing a bounded executor. Then connect a supported authoritative route-specific completion/recovery producer, prove all three modes and fallback through public CMD, and exercise a fresh qualified live Skill fixture. PC2–PC7/T2–T4 remain open. Repository publication of these verified repairs is not Product Complete or production activation.
