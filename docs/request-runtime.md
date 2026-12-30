[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

> **Supplemental legacy reference, not current execution instructions.** [Product definition](PRODUCT_DEFINITION.md), [contract](PRODUCT_CONTRACT.md) and [current status](PROJECT_STATUS.md) govern. Desktop gates, phase-specific restrictions, fixed Main aliases, external checkout instructions and reported-but-unreproduced findings below describe older targets/revisions only; they do not override CLI-only acceptance, session-bound Main or the single canonical checkout. [Original bytes and migration record](DOCUMENTATION_MIGRATION.md) are preserved. No readiness or execution claim is refreshed by this label.

Received final HTTP 500/503 is a failed, counted invocation. Preserve evidence and Task Contract, exclude route/pool and request fresh Scheduler selection. After Specialist exhaustion evaluate authorized, admitted session-pinned Main as final main_worker, never recursively. Timeout after possible send remains UNKNOWN_OUTCOME; never blindly redispatch.

# Request runtime — integration branch

This is the local execution interface, not an activation of Desktop or a change to the phase acceptance record. Earlier phase reports describe their own revisions.

## Host ownership

Call `orchestrator.host.register(registry, resolve)` once per trusted host context. The returned callable cancels an active request by ID; bind it to the host's cancellation signal. The registered `run_approved_request` handler accepts only `request_id` and returns JSON. The host must bind `resolve(id)` to the caller's authorization context, atomically redeem an approval once and return `(runtime, parent)` or `None`. An ID alone is not authorization. Do not accept database paths, grants, tool handlers or adapters from model arguments.

Construct one `orchestrator.runtime.RequestRuntime(db_path=..., run_id=..., grant_id=..., adapter=..., route_grants=..., tools=..., artifact_root=...)` per approval with a fresh, unshared CliProxyApiAdapter, provisioned Router database (including durable dispatch fields), existing active grants and optional model-to-grant mapping. Use a unique run identity. Submit `execute(ParentRequest)` once. Never auto-resubmit on a transport or handler error. Desktop registration, host approval storage and live credential provisioning are external and were not enabled.

## Execution contract

- The operational slice validates the graph. Serial by default; PARALLEL or HYBRID with explicit child capacity may batch adjacent ready ONE_SHOT tasks without tools, workspace, file output or aggregate token ceiling. Use a thread-safe HTTP client and no external mutable effects. Each fork has its own adapter, conversation, lifecycle and protected boundary; SQLite admission and grant limits remain shared. `parallel_width` measures submitted batch width, not proof of simultaneous upstream work. `expected_joined` checks raw child texts in declaration order separated by LF after ALL_REQUIRED. Supply mandatory verifiable criteria for each task. Only accepted prerequisites unblock dependents. Inspect `task_outputs`, `attempts`, `artifacts`, `usage` and parent `status`; a completed HTTP request is not acceptance.
- Declare unique artifact IDs and paths. One output uses the accepted text; multiple outputs require a JSON object of strings keyed by ID (path if no ID). Direct dependents receive provenance and content in a user message. Optional file output requires a fresh directory under an existing trusted parent. The runtime cannot prove what a remote model internally read.
- `fallback_policy="on_rejection"` permits at most one Router-approved alternative after a definitive rejection, excluding the model and pool. No speculative same-route retry. Reconcile ambiguous dispatch from authoritative evidence; expiry alone cannot free a claimed slot.
- Map approved names to `orchestrator.agentic.Tool(description, parameters, handler)`. Parameters are required scalar integer, number, string or boolean fields. Declare task tools and a positive `constraints["max_iterations"]` including the final model turn. Verified agentic capability and grant budget are required. Continuations pin the route. Tool errors stop the task without replay. Handlers must be bounded, trusted and return JSON values.
- Cancellation and time limits are cooperative, not process termination. The token limit caps requested output by remaining budget and stops subsequent work on exhaustion or missing usage. Input consumption cannot be predicted or hard-capped by this interface. Missing usage keeps the aggregate total unknown. Internal reservations are not a provider quota meter.

## Opt-in native plans

[Desktop setup](../desktop_router/README.md) uses the same RequestRuntime but a separate explicit-turn guard. Trusted host parameters `inventory_order` and `main_model` are not planner arguments. Scheduler uses the approved order after eligibility when evidence is incomparable, not alphabetical quality. Legacy unordered callers retain deterministic ID ties. `exhaust` lets Router request a fresh selection on definitive 402, managed nonstream 429 or final 500/503 before tools in the isolated Candidate. Exclude rejected pools and keep continuations pinned. Only after eligible specialists are exhausted (including none available) may a compatible authorized Main run, never recursively. It receives task input, not the planner conversation. Timeout after possible send, lost response, tool failure, authentication failure and acceptance rejection do not authorize blind migration. No same-route retries.

## Historical local reproduction — not a current run instruction

Run `python -m pytest -q orchestrator/tests router/tests` from the repository with a disposable temporary directory and isolated HERMES_ROUTER_DB. `test_runtime.py` and `test_product.py` exercise real SQLite and loopback HTTP. The host registry is a test boundary, not live Desktop. No scoring, provider probing or main model changes.
