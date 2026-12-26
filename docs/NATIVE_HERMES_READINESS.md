# Native readiness — 2026-12-26

Default profile; Hermes Agent 1.1.1 stable, bundled Windows Python 3.14.9, OpenAI SDK 2.54.0, Advanced Delegation 1.3.0. Read-only effective config showed `model_map`, max four concurrent children, default delegation cli-proxy / `sealion coding`. The configured Main is the same pair; the outer desktop conversation identifies itself differently (astra xi/custom). No inference about that override or change to production. Native one-shot child budget defaults to two total; the host may ignore per-call iteration hints.

## Fresh host checks

`experiments/skill-only-vs-router/schema_check.py` uses real plugin discovery, `_build_dynamic_schema_overrides` and `resolve_task_routes`, not a hardcoded schema. Fresh isolated processes, no provider inference for resolution:

|backend|task property|exact choices|scope|
|---|---|---|---|
|model_map|option|sealion-coding, fast-code, deep-debug, deep-reasoning|matches current session schema and configured order; invalid option returned route error|
|profile_routes|profile|lab|schema fixture only; not production or a dispatch|
|default|neither|none|configured child default, not per-task selection|

Resolved respectively to `sealion coding`, `coder flash koskon`, `nemo 3 ulrta koskon`, `nemo 3 ulrta koskon` on cli-proxy. No `main-fallback` option. The existing first label matches Main; use explicitly when authorized, never rely on omission. Same-model aliases do not provide independent recovery. Registry is JSON-form YAML: routes first, then nonremoved policy inventory (not all gateway catalog names). Historical concurrency fields are policy settings, not headroom. Access restrictions override active flags and descriptions. No account identifiers included.

The earlier local Koskon mismatch report was corroborated by the local proxy's 79-entry metadata listing: zero Koskon aliases; Sealion coding listed. No inference probes. Only the latter was exercised. See measurement-data/child.json and chain-B.json: OBSERVED tool loop and parallel dispatch on that binding; upstream name is reported, not independently authenticated. No new debugging/review quality score. Registry unknowns refer to pre-trial state. The C inventory contract is in `docs/PROVIDER_INVENTORY.md` at 8af9c27; a verified legacy agentic record is not an enabled managed binding.

## Reproduce safely

Use the matching bundled interpreter and source + site-packages on PYTHONPATH. Use empty directories A/B/C, one per system outside the checkouts. Set cwd, HERMES_HOME, HOME, USERPROFILE, APPDATA, LOCALAPPDATA and temporary directories to the respective disposable root before importing Hermes. Use a minimal process environment; no production hooks, memories, background review, project context or fallback chains. Do not run with Python -O. Through Hermes configuration APIs set only the authorized local cli-proxy definition and Main (chat_completions, provider and default as above, loopback port 8317 /v1, existing credential environment reference, not value), same delegation defaults, four-child limit and the four option records above. Supply the approved credential by environment only for the local binding. No copied private config. Install Advanced Delegation in all three. For the schema variants use separate homes D and P with default or profile_routes and a profiles list containing name lab, description fixture. This procedure uses `hermes_cli.config.save_config` only in blank isolated homes. Never synchronize a production registry to reproduce a test.

B only: copy the entire Skill as in its README. C only: from the pinned clean checkout run `python -B desktop_router/install.py`, enable advanced-router-orc, and supply the unchanged authorized Sealion policy row alone under skills/model-routing-policy/registry.json (models array). No made-up verification fields. Check worker bytes against checkout. Fresh host `schema_check.py` from each root; B loaded true, A false. B installed files matched Git worktree byte for byte. Native slash expansion used `build_skill_invocation_message` followed by AIAgent, not typed Desktop UI. Ordinary B control did not contain the Skill marker and matched A's input count. This is one observation, not a global auto-loading guarantee.
