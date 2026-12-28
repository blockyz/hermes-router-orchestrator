# Hermes managed execution contract

An explicitly managed session should take a normal request and return completed work with evidence, not a plan, model name or HTTP status. Ordinary sessions stay ordinary. This describes required behavior; [status](PROJECT_STATUS.md) separates installed, isolated and target behavior.

Authority: current user decisions → this contract → [approved scoring v1.0](Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md) for mathematics → [exactly 15 principles](advanced-router-bible.md) → detailed normative references → dated status → historical evidence. Never promote a report, implementation shortcut or expired allocation into authority.

## Who does what

Hermes understands intent, plans and owns the native agent and tool loop. Explicit `--auto` permits a simple self-contained Main answer without Worker inference. Complex requests use the managed graph. Managed Agentic routes require at least 5 effective RPM, including shared limits. A task category narrows the eligible set for every attempt. Default to one Task; split only for distinct outcomes, dependencies, independent checks or safe scope isolation. Parallel readiness never implies admission. ONE_SHOT is a self-contained inference, AGENTIC uses observations and independently admitted continuations, HYBRID combines justified modes without changing obligations. No automatic extra judge. Open-ended work stays managed; return UNVERIFIED or request human review where no executable oracle exists.

Hermes creates and Runtime validates one Task Contract: stable identity, original input, capabilities, mode, constraints, dependencies, artifacts, permissions, workspace, acceptance criteria and bounds. Never substitute planner chat, relax criteria or silently drop tools. Parent aggregation requires accepted dependencies and verified outputs. See [architecture](01-target-architecture.md), [ownership](02-execution-policies-and-ownership.md) and [system map](SYSTEM-ARCHITECTURE.md).

## Request path and proof boundary

Paths below refer to W in [status](PROJECT_STATUS.md), not an installed extension. Target order: Desktop → trusted activation → Host gate → Hermes plan → validated Runtime → Scheduler → Resource Coordination → protected dispatch → Provider/tools → acceptance → final response. SQLite records transitions throughout, before as well as after effects.

|Boundary|Actual symbol and trusted input|Evidence and gap|
|---|---|---|
|Desktop / Agent|Bundled run_agent.AIAgent inherits agent.turn_facade.TurnFacadeMixin.run_conversation. Explicit /advanced-router-orc parent text; real session, pending turn and persisted message UID, not model-supplied authority.|live/submit.py exercised Python CLI with context files skipped. Desktop composer, automatic project reading and restart not proved.|
|Host|host/agent/turn_facade.py:132 → managed_gate.managed_turn; turn_api_call.perform_api_call → guard_terminal. Persist managed intent across child, resume, compression and restart; never inherit dispatch authority.|HOST_CORE.patch; hostfinal.log prior negative controls. Installed facade lacks this call. Missing plugin must block managed inference.|
|Plugin|candidate/desktop_router/__init__.py register → managed_contract → delivery.Turn.admit / claim_worker → launch. Root lineage + UID, request and plan digests. Only explicit user --allow-main plus recover on structured path, never planner permission.|test_host_main_opt_in; direct mode only approved request digest, fixed repair contract, not a native planner.|
|Worker|desktop_router/worker.py execute → _execute → plan creates TaskContract; orchestrator.runtime.RequestRuntime.execute → operational_slice.OperationalMultiProviderSlice.execute_task.|test_recovery_chain; original live plugin binds reviewed-repository to Naga, not general editing.|
|Routing and effects|router.scheduler.Scheduler.schedule → create_reservation / claim; orchestrator.cliproxy_adapter.ManagedTransport.post fences before wire. worker._record_tool and repository.Repository.act / verify for staged repair.|test_server_recovery, test_failed_receipt_prevents_recovery; live/host.log only failed POST.|
|Acceptance and reply|ExecutionLifecycleCoordinator and task criteria, Worker host_runs report, delivery.Turn.finish → validate → managed_turn final_response.|Controlled SQLite validation does not prove UI receipt. No ordinary answer on failed managed turns.|

## Selection and recovery

The existing Scheduler alone filters by capability evidence, mode, tools, permissions, context, route health, access, budget and capacity. Apply approved preference only among eligible Specialists. [Model Intelligence](06-model-provider-intelligence-and-scoring.md) is independent and on demand: inspect prior Run versions after restart; test coding preference, Critical-only restrictions, active-run pinning and rollback separately. It cannot schedule, dispatch, settle, change contracts or promote unqualified evidence.

Resource Coordination must revalidate live restrictions, grant and allocation before each physical send. Atomically reserve and claim against stable shared pools, separate pending/in-flight, rolling exposure and uncertainty. Expired allocations need fresh evidence, never a new pool alias. Each new Attempt or continuation needs distinct invocation, reservation and scoped debit. Preserve Run, Task, acceptance and permissions. No active tool-session migration or replay of partial writes.

Final received 500/503: retain receipt and FAILED provider_server_error, conservatively count the physical call CONSUMED, not a pre-start release or inferred billing. Exclude failed route/pool and ask Scheduler for the next eligible Specialist. At exhaustion (including none initially), evaluate only the **session Main** pinned by the Host as final main_worker, outside Specialist ranking. Require trusted bounded consent, compatibility and fresh admission; never recurse. If unavailable, explain the exact blocker. No hidden ordinary inference. Product requires this chain; legacy on_rejection and contracts without exhaust do not provide it. Never retrofit a persisted contract silently.

Lost response after possible send → UNKNOWN_OUTCOME. Preserve exposure, reconcile authoritatively, no blind retry on timeout, receipt loss, crash or redelivery. A pre-send persistence failure blocks dispatch. Bind SQLite Run → Task → Attempt → Invocation, Tool actions, grants, receipts, acceptance and settlement to policy, Registry, allocation and evaluation versions. Reconstruct by logical identity, preserve accepted children and report ACTUAL, ESTIMATED and UNKNOWN separately. See [runtime](request-runtime.md) and [state](09-open-decisions-and-state-policy.md).

Authorize each tool effect independently. Restrict roots, paths, commands and child privileges; reject traversal and unsafe links including hardlinks. No implicit shell, network or destructive permission. Keep credentials, prompts and private payloads out of evidence. No protected OAuth, production changes, installation or release by implication.

## Acceptance

[Cases](03-use-cases-and-scenario-catalog.md) · [verification](05-verification-and-acceptance-plan.md). Working Vertical Slice requires real Hermes input and planning, preserved contract through failure and fallback, authorized edits, passing checks, acceptance, durable recovery after restart and visible delivery. Operationally Stable additionally requires concurrency, capacity, idempotency, crash/UNKNOWN handling, session isolation, safe tools and accurate accounting. Product Complete also requires principal cases, both MI workflows, reproducible isolated package, operator controls, documented ingress and no open P0. Never infer a higher level from a lower one.
