# Route requirement evidence — implementation increment

Baseline: `3ddf8cfc2ab6269fbba7ef9bc2393220b5971c34`, canonical `X:/hermes-router-orchestrator`, `master`. Product Complete: **NO**. This report separates requirement qualification from permissions, semantic acceptance and native settlement.

## Implementation / traceability

- `router/requirement_evidence.py`: trusted inventory projection into `route_requirement_evidence`, bound to model/provider/upstream/route/adapter/capability/task class. Invalid or absent proof removes the projection. Provenance, VERIFIED state and current `valid_until` are required; context/output/tools/repository dimensions remain independent.
- `router/scheduler.py`: optional explicit `required_context_tokens` and `required_output_tokens`; exact named `tools`/`required_tools`, repository and context/output fit filter before preference/capacity. Descriptive legacy `context_budget` defaults are not new qualification or generation ceilings. Evidence grants no tool or repository permissions.
- `desktop_router/native_inventory.py`: projects trusted `requirement_evidence` and exposes exact native route identity; changed inventory fails closed.
- `desktop_router/native_entry.py`: explicit profile `context_budget` becomes a fit requirement, not an output cap. Missing proof blocks before child launch instead of launching with a warning.
- `tests/test_route_requirement_evidence.py`, `desktop_router/test_native_requirement_qualification.py`: absent/expired/wrong-identity/revoked proof and positive exact-binding coverage. Existing descriptive-context assertions are preserved with explicit contained evidence.

Trusted inventory example (synthetic schema example, **not provider evidence**): `requirement_evidence` contains `state: VERIFIED`, meaningful `source`, integer future `valid_until`, optional positive integer `context_tokens`/`output_tokens`, named `tools`, and literal boolean `repository_access`. Planner JSON cannot supply this authority. No live inventory was populated or activated.

## Execution evidence so far

- Parent RED: `python3 -m pytest -q desktop_router/test_native_requirement_qualification.py --tb=short`: **4 failed / 5.12 s**; required capabilities previously launched without proof.
- Native integration GREEN: `python3 -m pytest -q desktop_router/test_native_requirement_qualification.py desktop_router/test_native_entry.py desktop_router/test_native_inventory.py desktop_router/test_native_runtime.py tests/test_route_requirement_evidence.py --tb=short`: **133 passed / 19.19 s**.
- Initial expanded affected gate: **20 failed, 672 passed / 167.88 s**, `data/verification/route-requirements-final.xml`. Most failures exposed the legacy Worker missing trusted evidence projection; one native descriptive fixture needed explicit proof. Legacy integration subsequently passed **101 tests / 63.78 s**. This failed run is retained, never described as PASS.
- Independent read-only review found two high defects: proof deletion/expiry between schedule and claim, and catalog/native provider mismatch. Provider mismatch now fails closed at inventory preparation and native execution. Native claims re-read exact profile/evidence under the SQLite write transaction; regression coverage includes revocation/expiry/replacement and no replay. Child expanded gate **497 passed / 119.61 s**. Legacy atomic-claim caller integration is now connected: per-reservation checked contract/candidate is retained, fit constraints survive conversion, and Scheduler aliases/subclasses resolve their actual contract type. See `tests/test_legacy_requirement_claim.py` and `tests/test_requirement_claim_revalidation.py`.
- Fresh contained `python3 scripts/native_cli_acceptance.py --review --controls`: exit 0, `data/verification/native-cli-2d64fd5f72a5`; public Windows CMD default 17.685 s, review 10.743 s, separate installed history controls 0.948 s. Source parity/final assessment is pending until all writers finish. These existing single-AGENTIC synthetic scenarios do not prove requirement-positive CLI coverage, native modes or live qualification.

## Native dependency recheck (read-only)

Fresh official [fallback documentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/fallback-providers) confirms auxiliary explicit-provider requests can recover through Main. [SDK LLM services](https://hermes-agent.nousresearch.com/docs/developer-guide/plugins/sdk/services) expose no demonstrated per-call same-route-only policy. Installed `_ladder_provider_fallback` in `agent/auxiliary_client.py:7579–7640` retains that path. ONE_SHOT remains blocked on a supported pre-dispatch cross-route prohibition, not a post-response identity check.

[Public lifecycle](https://hermes-agent.nousresearch.com/docs/developer-guide/subagent-lifecycle-api) still lacks independent whole-attempt settlement/exhaustion receipts. Installed `agent/subagents/child_run.py:1286–1303`, `spawn.py:516–544`, and `agent/subagent_lifecycle.py:426–440` retain FAILED/ready with deferred work. Terminal status cannot release UNKNOWN or authorize fallback. No core/private patches or substitute runtime introduced.

## Unchanged boundaries

Frozen scoring formulas and all 15 principles unchanged. Ordinary inference/session Main untouched. No provider/model calls, protected/retired capacity changes, production activation, default-profile edits, puzzle-brick substitute work, or historical UNKNOWN replay. PC2–PC7 remain open where native producer/modes/dependencies/CLI acceptance are missing. Numerical readiness remains NOT_ESTABLISHED.
## Final retained evidence verified on resume

- `data/verification/route-requirements-final-stable.xml`: 1347 unique testcase identities plus 3 subtests; zero failures/errors/skips; XML suite time 309.923 s (previous runner summary 310.18 s). Coverage includes desktop_router, router/tests, orchestrator/tests, requirement claim, native recovery/history/install/owner/onboarding and all six scoring modules. This is the integrated affected gate, not a complete formal/live release.
- `python3 scripts/native_cli_acceptance.py --review --controls`: retained `data/verification/native-cli-27dc7bb19f3c/result.json` passed. Public CMD default 10/10 checks in 13.443 s; review 12/12 in 9.329 s; standalone history API controls 9/9 in 0.364 s. All three exit 0. `commands.json`, `parity.json`, checks and ledger retained. Semantic acceptance UNVERIFIED, settlement UNKNOWN, live NOT_TESTED.
- Native exact launch identity regressions cover Provider/Model/Route mismatch. Legacy contract conversion preserves explicit context/output/repository requirements without turning inherited estimates into mandatory caps; subclass/alias regression coverage remains in the legacy claim module.
- Resume Ruff on changed runtime, harness and topical test modules passed; canonical docs links passed. Frozen scoring files have no diff. Numerical tests are present in the retained integrated XML; this does not establish empirical qualification or calibrated 98% confidence.
- Prior failed gates and CLI attempts remain retained. Interrupted review batches are not credited as completed independent reviews. Publication/remote CI is tracked in note.md.
## Explicit public fit intake follow-up

`desktop_router/native_entry.py` now exposes `required_context_tokens` and `required_output_tokens` in the same public schema used by validation. Positive integers only (not bool); simultaneous legacy explicit context_budget and required_context_tokens retain the stricter value. These are qualification requirements, never generation parameters. `desktop_router/test_native_entry.py` covers schema/invalid types; `test_native_requirement_qualification.py` covers absent/insufficient/wrong-route output proof with zero launch/reservation, exact positive proof and both context conflict directions.

Child RED demonstrated two failures for missing explicit fields and two for conflicting context; GREEN 105 tests/75.71 s, post-lint entry/qualification 71/30.16 s. Parent fresh installed public CMD `python3 scripts/native_cli_acceptance.py --review --controls` exited 0: `data/verification/native-cli-428d448eed64`, default 16.123 s, review 11.461 s, standalone history controls 0.920 s. This retains the existing contained AGENTIC delivery evidence, not new live or mode acceptance. Publication and parent gate tracked in note.md.
## Public Windows CMD fit scenarios

`python3 scripts/native_cli_acceptance.py --review --controls --requirements` now exercises opt-in explicit 65536-context/8192-output fit and missing-proof refusal using trusted synthetic inventory, not planner-granted capability. Retained `data/verification/native-cli-5c241d306c37/result.json` passed: default 10/10 (13.307 s), review 12/12 (9.374 s), requirement-positive 13/13 (10.125 s), missing-proof 9/9 (9.416 s); separate installed history controls 9/9 (0.368 s). Each command exit 0. The negative report is BLOCKED/NOT_EVALUATED with no new child send, Attempt, reservation or pool call. Exact commands are retained in commands.json. Prior failed pilot native-cli-0107e9c2bd52 remains preserved.

Parent diff review and fresh harness/onboarding/owner tests: 22 passed/1.24 s; Ruff and canonical links pass. This tests public fit intake, not semantic acceptance, live qualification, new modes or settlement. Runtime/score formulas unchanged. Next PC6 work still includes modes, native recovery and dependency/queue/parallel acceptance; prerequisite gaps remain explicit.
