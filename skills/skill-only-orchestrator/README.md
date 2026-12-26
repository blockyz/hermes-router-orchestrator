# Skill-Only Native Orchestrator

An independent Hermes Skill baseline for multi-step and multi-model work. It uses the native Hermes agent, native `delegate_task`, and (when configured) the official Advanced Delegation plugin. It does not import or execute Hermes Router code.

## Install

Copy this entire directory to the active Hermes profile's Skills directory:

- Windows example: `E:\hermes\skills\skill-only-orchestrator\`
- Default Hermes profile example: `~/.hermes/skills/skill-only-orchestrator/`

Keep the directory structure intact, including `references/`, `templates/`, and the editable `registry/` folder you create.

Copy `templates/provider-model-registry.yaml` to:

```text
<skill-directory>/registry/provider-model-registry.yaml
```

Populate it with the user's provider/model documentation and already-known evidence. Do not add credentials or secret values. Keep unknown limits as `null`.

## Enable genuine per-task model routes

The built-in Hermes `delegate_task` default does not select a different model for every task. To make this a multi-model baseline, configure the official Advanced Delegation plugin in the same Hermes profile that will run the Skill:

1. Verify that the installed Hermes core supports the plugin version. The official plugin documents Hermes 0.22.5+ as the minimum for pluggable delegation providers.
2. Run `hermes delegation config`.
3. Select **Model routes** (`model_map`), not Default or Profile routes.
4. Define one named route per provider/model route you intend to test. Use short, precise descriptions of demonstrated capability; do not put secrets in labels or descriptions.
5. Add a route with label exactly `main-fallback` mapped to the current configured Main Model's provider/model. Do not change the normal Main Model default.
6. Review the saved configuration and verify a fresh session's `delegate_task` schema actually exposes the `option` enum with the exact route labels, including `main-fallback`.

Model routes and Profile routes are alternative modes; only one is active at a time. If Profile routes is used instead, the live schema uses `profile`, and every selected profile must be explicitly mapped in the registry. Never assume `option` is present when the active mode exposes `profile`, or vice versa.

Do not change the profile configuration automatically as part of installation. Existing route configuration may be used by other workflows. The owner must review and authorize changes.

If the live schema exposes no per-task selector, the Skill can still run using the configured default child route, but it is **not** a genuine per-task multi-model baseline. Report that limitation; do not pretend that prose instructions changed the selected model.

## Use

Start a fresh Hermes session after changing delegation routes. Invoke:

```text
/skill-only-orchestrator <your request>
```

For a simple task, the Skill should execute directly without spawning subagents. For genuinely independent work it may delegate in parallel; dependent or overlapping writes must remain sequential. The Skill always reports what route was actually selected and marks unknown usage or execution facts explicitly.

## What this baseline does not provide

This is not a deterministic scheduler or a provider-control runtime. It relies on Hermes' native delegation lifecycle and configured route choices. The Skill's Task Contracts are instructions, not host-enforced permissions. It does not independently reserve quota, atomically manage grants, enforce idempotency, or guarantee exactly-once external side effects.

Those limitations are intentional: the experiment must measure the strongest simple Skill + native Hermes approach without quietly reintroducing Router components.
