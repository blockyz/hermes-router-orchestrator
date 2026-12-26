# Native Route Selection, Delegation, and Fallback

This reference is loaded only when planning or recovering a multi-route request.

## 1. Establish what the current session can really do

Before selecting models, inspect the live Hermes tool list and the live `delegate_task` schema.

| Active mode | Per-task field | Meaning |
|---|---|---|
| Built-in default delegation | No per-task route field | Children use configured `delegation.model` / `delegation.provider`, or inherit the parent route if unset. |
| Advanced Delegation `model_map` | `option` | Choose one exact configured model-route label from the schema enum. |
| Advanced Delegation `profile_routes` | `profile` | Choose one exact configured Hermes profile label from the schema enum. |

A plugin being installed is not proof that its backend is active or configured. Route changes are reflected in newly created sessions because the delegation schema is constructed at session start. If the expected field is missing, do not guess; tell the user which mode/schema is active and what is missing.

For model_map, the active route options are user-controlled names and descriptions. Choose only among those exact names. Do not write raw provider/model identifiers into an imagined tool parameter. The plugin resolves the configured route and the child result may report the route that actually ran.

## 2. Prepare the route registry

Before dispatch, resolve these facts for each candidate route:

- Is the route configured and actually selectable in the live schema?
- Which provider/model does that label map to in the user's current configuration?
- Is it enabled, excluded, reserved, or otherwise restricted?
- What task classes and execution modes have evidence for this exact route?
- What evidence status and freshness apply?
- Are current limits, shared quota groups, or cooldowns known?
- Can the route use the required tools and return the required artifacts?

A route may be documented but not configured; configured but not recently reachable; reachable but not verified for a task class. Keep those states separate. A model's capability does not prove the same capability through every provider route.

## 3. Route eligibility and selection

Apply hard exclusions first: disabled route, user restriction, wrong modality/tool access, incompatible execution mode, unsupported task type, known exhausted limit, or unavailable authentication. Never spend protected or reserved capacity without authorization.

Among eligible routes, select the best demonstrated fit for the task's actual acceptance contract. Do not use provider names, model size, general leaderboard rank, or cost alone as proxies for task quality.

Only after quality/capability fit is considered, use measured latency and current resource availability as tie-breakers. Minimize duplicated context and avoid unnecessary delegation. If evidence is too weak to distinguish routes, state the uncertainty; do not invent precision.

## 4. Task contract and dispatch payload

Every child receives a self-contained context. A representative Advanced Delegation model_map batch item is:

```python
delegate_task(tasks=[
    {
        "goal": "Implement the bounded task and satisfy its acceptance criteria.",
        "context": "Task ID: T-01. Repo: /absolute/project. Scope: src/module.py only. ...",
        "option": "coding-strong",
    }
])
```

This is illustrative only. Use the exact live schema; `option` exists only when the active backend exposes it. For profile_routes, use the live `profile` field and exact enum option instead. For the built-in default backend, omit route fields entirely.

If structured `output_schema` is exposed, use it only when machine-readable output is materially useful. Schema validation may add a correction turn; do not impose it on every child merely for uniformity.

## 5. Parallelism and shared workspaces

Parallelize only independent work. Before dispatching concurrent write tasks, confirm one of:
- disjoint file/resource ownership;
- separate worktrees or isolated workspaces that the native runtime actually provides; or
- explicit read-only tasks.

Do not assume subagents have isolated Git worktrees. Their fresh conversation and terminal session do not alone prove filesystem isolation. If two tasks may edit the same file or produce conflicting side effects, run them sequentially or assign one writer and other read-only reviewers.

Dependencies must be honored. A downstream task starts only after its required upstream artifact has been returned and inspected. Keep artifact paths and versions explicit.

## 6. Contract-preserving fallback

For each task, derive a finite route order from the eligible configured choices. Do not submit speculative retries.

A safe fallback sequence is:

1. Attempt the best eligible non-Main route.
2. Inspect its actual outcome. Distinguish a known model/provider failure from a task-quality/acceptance failure and from an ambiguous execution outcome.
3. If the outcome is a known failure and another eligible non-Main route exists, try the next route once, preserving the exact Task Contract.
4. After all eligible non-Main routes have failed with known outcomes, use `main-fallback` only if a configured child route exists and the live schema exposes it. It must map to the user's current Main Model, not merely a model with a similar display name.
5. Do not fallback again after `main-fallback`.

The fallback route is a normal child route in the native delegation provider; it is not the parent's direct answer. A recommended setup is an Advanced Delegation `model_map` entry whose label is exactly `main-fallback` and whose provider/model pair matches the configured Main Model. Preserve the Main Model's normal default configuration; this named route is only for explicit child fallback.

Do not treat all failures alike:

| Outcome | Recovery |
|---|---|
| Explicit route unavailable / authentication error | Next eligible route; record route as unavailable. |
| Explicit quota/rate-limit rejection with known non-execution | Respect any supplied reset/retry guidance; use next eligible route only if policy allows. |
| Model returned but failed acceptance | Consider a stronger eligible route, preserving the same contract; do not call it a transport failure. |
| Tool/child failure with clear no-side-effect evidence | Next eligible route may execute. |
| Timeout / connection loss after dispatch, with unknown completion | Do not blindly duplicate a write or external action. Reconcile state first or stop as ambiguous. |
| Child result missing or completion delivery uncertain | Check task state/receipt if available; do not spawn duplicate work just because the summary is late. |
| Main fallback fails | Stop. Report failure and evidence; no recursive fallback. |

The Skill's contract is not a runtime permission boundary. If a native tool cannot enforce a file or account restriction, use available operating-system permissions, worktrees, safe directories, or ask the user before risky action. Never overstate protection.

## 7. Main Model fallback readiness checklist

Before claiming that the fallback is configured, verify all of the following:

- Advanced Delegation `model_map` (or an explicitly supported equivalent) is active.
- The live `delegate_task` schema exposes the per-task route selector.
- The exact `main-fallback` label appears in the allowed options.
- The route label's user-visible description identifies it as the reserved final fallback.
- Its configured provider/model pair matches the current Main Model.
- The user has authorized use of that capacity for task fallback.

If any item is unverified, mark Main Model child fallback as unavailable. Do not alter delegation config automatically.
