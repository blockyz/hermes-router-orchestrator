# Hermes Router & Orchestrator

For Windows one-shot use `hermes.exe chat -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --auto Return 17 only"`. The Skill checks the external plugin tool, not ordinary turns. See [operator guide](docs/CLI_OPERATOR_GUIDE.md) for dependency diagnostics and on-demand Model Intelligence.

Repository implementation on canonical `master`; provider-unavailable live checks are an owner-accepted external verification limitation, not a reason to stop implementation or publication. Deterministic acceptance and remaining operational limitations are recorded in [release gates](docs/RELEASE_GATES_2026-12-30.md). No production or Desktop activation is implied. See [status](docs/PROJECT_STATUS.md), [contract](docs/PRODUCT_CONTRACT.md) and [documentation index](docs/README.md).

## One request in a compatible, enabled Host

`/advanced-router-orc --allow-main --auto Compare the two supplied proposals independently and list the risks for each: …`

The session model plans the request. It can return a simple answer directly. For complex work it supplies up to eight children; the Scheduler, not the planner, picks routes. Omit `--allow-main` to forbid using the session model as a last-resort Worker. Ordinary chats do not opt in. See the [planner contract](skills/advanced-router-orc/SKILL.md) for supported outputs and the limited Python workspace verifier. This is not a general-purpose shell agent.

* ONE_SHOT text jobs need verified text routes. AGENTIC workspace loops need verified capability, tools and at least 5 effective RPM. A 1 RPM limit does not itself certify a text model. Optional categories require matching registry entries.
* `parallel:true` permits two independent children; dependency edges serialize consumers. `wait:true` permits waiting for a rolling window within the 110-second execution budget. Waiting never replenishes an exhausted allocation.
* `recover:true` rechecks eligibility after definitive rejections, recorded 500/503 failures or rejected one-shot answers. No automatic same-route resend. Unknown outcomes stop recovery. Main as Worker requires its own approved binding and capacity.
* The active profile supplies `skills/model-routing-policy/registry.json`. Verified methods, access and pool policy are separate requirements. Snapshot allocations expire after 300 seconds; explicit operator-approved `rolling-local` policies persist but still require a fresh route/config projection and atomic rolling limits. Neither proves upstream balance. Never refresh timestamps to simulate availability or escape UNKNOWN exposure. No qualified route means blocked, not a substitute answer.
* `advanced-router-runtime/router.db` stores managed child observations in `task_history` and run reports in `host_runs`. Inspect with `/model-intelligence {"evidence_review":"<model_id>"}`. Direct answers and shape-only outputs are unverified. Runtime observations do not automatically change rankings.

## Offline synthetic public CLI

`python3 -B scripts/offline_cli_acceptance.py` provisions a new disposable home and runs installed `hermes.exe` through Windows CMD against contained synthetic transports. It never uses the normal profile or real provider proxy. See [CLI results and limits](docs/MISSION_CLI_EVIDENCE.md). This proves selected dispatch/acceptance plumbing, not model reasoning quality, upstream quota or Product Complete.

## Offline checks

Run `python3 -B -m pytest -q --ignore=data` with temporary paths under `data/verification` (the generated CLI home contains third-party tests and is not project test source). `desktop_router/test_routing.py` uses controlled transports and a simulated Host. `desktop_router/host_smoke.py` separately requires a compatible Hermes Python environment. Neither establishes live provider performance or Desktop activation.

## Operator-approved project edits

A child can use `workspace:{"project":"my-project"}` when the active Hermes home contains an operator-written `router-projects.json`. Each ID must define an absolute `root`, relative existing `allowed` files, optional immutable `inputs`, `checks` as arrays of argv beginning with an absolute executable, and explicit `execute_generated_code:true`. Optional operator-only `max_output_tokens` is an integer from 1 to 8192 (default 1024), enforced by the Task Contract and dispatch grant; it includes any provider-counted reasoning tokens. The model cannot provide roots, commands or token budgets. Candidate text is staged, checked, then delivered only after matching the passed candidate and rechecking original files.

This is authorized local execution, **not an OS sandbox**. Only approve nonsecret trusted projects and commands; generated code retains your user privileges. New-file creation is not supported. Multi-file replacement is not globally atomic; preserve partial results and reconcile after interruption rather than blindly retrying.

`scripts/cli_acceptance.py` provisions the repository-contained test home only; it does not change the normal profile. Host retries and outage auto-recovery are disabled there so acceptance failures cannot silently expand into long retry ladders. Test credentials are supplied through process environment, not written by the harness.
