# Request runtime reference

[Product definition](PRODUCT_DEFINITION.md) · [Contract](PRODUCT_CONTRACT.md) · [Current implementation status](PROJECT_STATUS.md)

## Current native entry

The registered explicit `--native` Skill lane runs through `desktop_router/__init__.py` → `native_entry.invoke` → `native_runtime.execute_native` → `native_bridge.NativeExecutionBridge`. Scheduler selects the qualified Route; Resource Coordination commits reservation/claim before native launch. The public native lifecycle owns tools, permissions, timeouts and retries. Router sets no execution deadline or loop budget.

Simple work belongs directly to the session Main, not this delegated AGENTIC adapter. The current native adapter supports one AGENTIC Task with descriptive requirements; ONE_SHOT/HYBRID/dependencies and public automatic recovery are still open. `execute_native_recovery` is a trusted component, not permission granted by tool JSON. It supports independently settled native exhaustion and trusted content rejection; rejection alone does not exhaust native transport retries or a shared pool. Missing settlement remains UNKNOWN, never replay authority.

Do not pass database paths, grants, executable callbacks, route identity or permission authority from model arguments. A checked descriptive TaskContract carries requirements without granting native tools or filesystem rights. Native success does not prove semantic acceptance. Persist ACTUAL/ESTIMATED/UNKNOWN attribution honestly and retain all failed attempts.

## Retained legacy RequestRuntime API

`orchestrator.host.register`, `orchestrator.runtime.RequestRuntime`, `OperationalMultiProviderSlice` and the direct HTTP/fixture tool adapters remain in source for compatibility/regression evidence. They are not the general native product execution boundary. Their restricted tools, token/iteration/deadline controls and Router retry schedule are implementation gaps to replace, not native settings or required user behavior. See the [ownership audit](EXECUTION_OWNERSHIP_TIMEOUT_AUDIT.md).

Do not activate legacy HTTP paths as a workaround for missing same-route-only native ONE_SHOT, or infer whole-attempt settlement from a local timeout. A lost response, cancellation, restart or expired reservation cannot establish that no external effects occurred. Preserve accepted predecessor artifacts, original acceptance and unknown exposure; never resubmit an uncertain Run merely to complete reports.

## Historical reproduction and provenance

Original interface construction, `fallback_policy="on_rejection"`, fixture tool constraints, cooperative budgets and old test recipes remain in Git: `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:docs/request-runtime.md`. These describe their own revision only. Current verification uses native Windows Hermes CLI under CMD/PowerShell; Desktop, Docker and WSL are not prerequisites. See the [operator guide](CLI_OPERATOR_GUIDE.md) for supported current and explicitly historical commands.
