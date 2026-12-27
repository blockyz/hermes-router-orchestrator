---
name: model-intelligence
description: Use when inspecting durable execution history, explaining route selection, managing provider inventory, or validating configuration changes. Independent on-demand Skill.
---
Inspect the durable SQLite ledger and model/provider/route inventory. Explain previous routing decisions using exact policy and evidence versions. Register incomplete providers conservatively. Validate configuration changes deterministically. Version, approve, activate, and roll back coherent configurations. Report operational Model Intelligence separately from approved evaluation formula.

Use `python -IB` with the absolute worker.py beside this skill, passing exactly one JSON request on stdin (never interpolate user input into a shell). Use only the active HERMES_HOME. Return observed fields, not inferred quality. Never approve, activate or roll back from chat; hand off the diff and version to the operator console. No provider calls.

**Invocation:** `/model-intelligence` with one of:
- `{"latest_run": true}` — most recently started managed run, including incomplete runs. Check status first. Read each task’s attempts[].routing.reason, rejected candidates, settlement, tools and acceptance. Treat open-ended shape validation as UNVERIFIED, not evidence of semantic success. For a Coding priority change, read preferences first, preserve all unrelated fields and replace only tasks.coding. Show the full before/after, validate, then stop for operator approval.
- `{"inspect_run": "<run_id>"}` — explain why route was selected
- `{"inventory": true}` — list providers/models with evidence status
- `{"register_provider": {"provider": "...", "model_id": "...", "evidence_source": "..."}}` — register incomplete entry
- `{"propose_change": {"priority":["provider:example"],"tasks":{"coding":["model:example"]},"disabled":[],"critical_only":[]}}` — propose configuration change
- `{"validate_version": "<version_id>"}` — validate a configuration version
- Operator only, outside this Skill: `approve_version`, `activate_version`, `rollback_to` via scripts/router_operator.py.
- `{"preferences": true}` — inspect user preferences and access policy
- `{"evidence_review": "model-id"}` — review capability evidence

**Workflow checklist (report missing evidence explicitly; not all actions are automated):**
1. Inspect prior Runs, Tasks, attempts, model invocations, tool activity, usage, errors, Acceptance evidence
2. Explain why previous route was chosen using exact policy and evidence version bound to that Run
3. Identify missing, ambiguous, conflicting, or stale provider documentation
4. Register new provider/model entry with explicit unknown fields and provenance
5. Keep incomplete or unauthorized entries restricted from dispatch
6. Distinguish documented facts, operator allocations, observed facts, assumptions, unknowns
7. Inspect capability and operational evidence
8. Recommend whether evidence is sufficient for comparative update
9. Apply user priority and access-policy changes without falsifying empirical quality
10. Propose configuration changes with visible diff
11. Validate changes deterministically
12. Require appropriate explicit approval
13. Activate coherent versioned configuration
14. Roll back to previous approved version
15. Report why proposed change rejected or left pending

**Approved Evaluation Method:** NOT COMPLETE — no approved final comparative evaluation formula exists. Diagnostic scores preserved for visibility but do not influence ranking.

**Data policy:** Never store credentials, tokens, or secrets. Historical execution reporting useful without full prompt/transcript retention.