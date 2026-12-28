# Hermes Router & Orchestrator

Repository candidate, not an active Desktop installation. See [status](docs/PROJECT_STATUS.md), [contract](docs/PRODUCT_CONTRACT.md) and [documentation index](docs/README.md).

## One request in a compatible, enabled Host

`/advanced-router-orc --allow-main --auto Compare the two supplied proposals independently and list the risks for each: …`

The session model plans the request. It can return a simple answer directly. For complex work it supplies up to eight children; the Scheduler, not the planner, picks routes. Omit `--allow-main` to forbid using the session model as a last-resort Worker. Ordinary chats do not opt in. See the [planner contract](skills/advanced-router-orc/SKILL.md) for supported outputs and the limited Python workspace verifier. This is not a general-purpose shell agent.

* ONE_SHOT text jobs need verified text routes. AGENTIC workspace loops need verified capability, tools and at least 5 effective RPM. A 1 RPM limit does not itself certify a text model. Optional categories require matching registry entries.
* `parallel:true` permits two independent children; dependency edges serialize consumers. `wait:true` permits waiting for a rolling window within the 110-second execution budget. Waiting never replenishes an exhausted allocation.
* `recover:true` rechecks eligibility after definitive rejections, recorded 500/503 failures or rejected one-shot answers. No automatic same-route resend. Unknown outcomes stop recovery. Main as Worker requires its own approved binding and capacity.
* The active profile supplies `skills/model-routing-policy/registry.json`. Verified methods, access and fresh pool allocations (under 300 seconds old) are separate requirements. Never refresh timestamps to simulate availability. No qualified route means blocked, not a substitute answer.
* `advanced-router-runtime/router.db` stores managed child observations in `task_history` and run reports in `host_runs`. Inspect with `/model-intelligence {"evidence_review":"<model_id>"}`. Direct answers and shape-only outputs are unverified. Runtime observations do not automatically change rankings.

## Offline checks

Run `python3 -B -m pytest -q` with temporary paths under `data/verification`. `desktop_router/test_routing.py` uses controlled transports and a simulated Host. `desktop_router/host_smoke.py` separately requires a compatible Hermes Python environment. Neither establishes live provider performance or Desktop activation.
