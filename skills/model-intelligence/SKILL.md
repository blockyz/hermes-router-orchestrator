---
name: model-intelligence
description: Use when inspecting durable execution history, explaining route selection, reviewing model evidence, managing provider inventory, or validating configuration changes. Independent on-demand Skill.
---
Inspect the durable SQLite ledger and model/provider/route inventory. Explain previous routing decisions using the exact policy and registry versions bound to that Run. Register incomplete Providers conservatively, record source provenance, and preserve unknown or conflicting facts. Treat submitted provenance labels as assertions, not independent verification by the registration operation. Display registry/capability scores only as stored metadata, never as an approved comparative score or ranking. Validate configuration changes deterministically. Version, approve, activate, and roll back coherent configurations. Report operational Model Intelligence separately from the approved evaluation method.

Use `python -IB` with the absolute `worker.py` beside this Skill, passing exactly one JSON request on stdin (never interpolate user input into a shell). Use only the active `HERMES_HOME`. Return observed fields, not inferred quality. Never approve, activate or roll back from chat; hand off the exact diff and version to the interactive operator console. No Provider calls.

**Invocation:** `/model-intelligence` with exactly one of:
- `{"latest_run": true}` — most recently started managed run, including incomplete runs. Read `route_explanation` and the full context/report. Check each task’s attempts, routing reason, rejected candidates, settlement, tools, acceptance, and token accounting. A validated Host delivery hash does not establish that the user interface acknowledged the text.
- `{"inspect_run": "<run_id>"}` — explain why each route was selected and distinguish route selection from actual dispatch, Provider acceptance, settlement, and result delivery.
- `{"inventory": true}` — list the current active-profile `skills/model-routing-policy/registry.json` as a redacted read-only snapshot (with SHA-256), alongside the durable SQLite catalog and incomplete registrations, capability/access evidence, provenance, and unknown/conflicting fields. Credential and arbitrary nested fields are not exposed. A missing or malformed source Registry is reported explicitly.
- `{"register_provider": {"provider": "...", "model_id": "...", "evidence_source": "...", "facts": {"rpm": {"value": 30, "provenance": "PROVIDER_DOCUMENTED", "source": "https://provider.example/limits", "observed_at": "2026-12-27"}}}}` — register an incomplete Provider/model entry and optionally attach sourced facts. `facts` is optional. Allowed fact fields: `rpm`, `tpm`, `daily_token_quota`, `monthly_request_quota`, `quota_scope`, `shared_pool_identity`, `reset_window`, `concurrency_limit`, `context_window`, `max_output_tokens`, `capabilities`, `availability`, `account_tier`, `eligibility`, `published_model_id`, and `route_alias`. Each fact requires `value`, `provenance` (`PROVIDER_DOCUMENTED`, `LOCALLY_CONFIGURED`, `OBSERVED`, or `INDEPENDENTLY_VERIFIED`), and `source`; `observed_at` is optional. Use the literal value `UNKNOWN` when a source explicitly leaves a field unresolved. Omit facts with no evidence. Conflicting sourced values are retained and displayed as `CONFLICTING`.
- `{"evidence_review": "<model_id>"}` — retrieve conditional execution observations for a model. These observations are not independent comparative samples and do not produce a quality score, confidence estimate, ranking, or automatic promotion.
- `{"preferences": true}` — inspect route-order preferences separately from access restrictions. `global_priority` and per-task priorities affect ordering only among routes already eligible; `disabled` and `critical_only` are hard restrictions. Neither modifies empirical quality evidence or protected capacity.
- `{"propose_change": {"tasks": {"coding": ["model:example"]}}}` — propose a partial change. Only supplied fields are changed; unrelated global/task preferences and access restrictions are preserved. `[]` explicitly clears a supplied list. Review the full before/after and categorized diff, then validate the returned version.
- `{"validate_version": "<version_id>"}` — check integrity, base-version freshness, approval state, and the exact diff.
- Operator only, outside this Skill: `approve_version`, `activate_version`, and `rollback_to` via the installed `plugins/advanced-router-orc/runtime/scripts/router_operator.py` under the intended active `HERMES_HOME`, using compatible Hermes Python/dependencies and `python -IB` with its absolute path. Both installers include the unchanged console and its adjacent runtime; no source checkout is required. The canonical source `scripts/router_operator.py` also remains supported. The interactive operator console displays the version diff and requires an exact typed confirmation.

**Workflow checklist (report missing evidence explicitly; not all actions are automated):**
1. Inspect prior Runs, Tasks, attempts, routing reasons, rejected candidates, model invocations, tool activity, usage, errors, settlements, and Acceptance evidence.
2. Explain route choice using the exact policy, registry, and ranking versions captured by that Run; distinguish selection from dispatch and delivery.
3. Identify missing, ambiguous, conflicting, or stale Provider documentation and configuration.
4. Register new Provider/model entries with explicit unknown fields, source provenance, and restricted dispatch status.
5. Keep incomplete or unauthorized entries restricted from dispatch; Scheduler remains the sole eligibility and final route-selection authority.
6. Distinguish Provider-documented facts, local configuration, observations, independent verification, operator assumptions, and unknowns.
7. Inspect capability and operational evidence without converting conditional route observations into comparative model quality.
8. Recommend whether evidence is sufficient for a comparative update; do not calculate or invent an unapproved score.
9. Apply user route-order preferences without falsifying empirical quality, access policy, or protected capacity.
10. Propose configuration changes with a visible, categorized diff; preserve all unrelated fields.
11. Validate the proposal and reject stale or structurally invalid versions.
12. Require explicit approval through the trusted operator console.
13. Activate only an approved proposal whose base is still current; retain version history.
14. Roll back only to a previously approved version through the operator console.
15. Report why a proposal was rejected, stale, or left pending.

**Approved Evaluation Method:** The evaluation contract and evidence semantics are frozen for this stage. Numeric scoring, thresholds, and operational weights remain provisional/unvalidated; no final comparative formula is authorized for ranking or automated promotion. Diagnostic evidence remains visible but does not silently influence the Scheduler.

**Data and authority policy:** Never store credentials, API keys, tokens, or secrets. Provider registration is metadata only and does not add a model to the active dispatch catalog. The Skill cannot issue grants, dispatch work, approve/activate/rollback versions, change the Main Model, override Scheduler eligibility, or edit historical observations. Historical execution reporting uses minimum-sufficient structured metadata; do not retain full prompts or transcripts.
