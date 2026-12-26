# Provider and Model Registry: Schema and Evidence Rules

The registry is a user-maintained reference for routing decisions, not an executable router, scheduler, quota meter, or source of credentials. Keep it short enough to inspect selectively. Store it at `registry/provider-model-registry.yaml` inside this Skill directory, or use an equivalent explicit user-approved location.

## Required distinctions

- **Provider**: account/API/service boundary and its quota identities.
- **Model**: model identity and general task capability evidence.
- **Route**: one configured provider + model + endpoint/profile combination that can actually be selected in this Hermes session.
- **Quota identity**: the real shared pool that consumes limits. Multiple models or aliases may share one pool.
- **Execution capability**: whether the exact route can use required tools, continue agentically, return artifacts, or operate under required constraints.

Do not transfer evidence from a model to every provider route that exposes it.

## Evidence states

| State | Meaning | Routing interpretation |
|---|---|---|
| DOCUMENTED | Stated in authoritative provider/model docs | Useful fact, not proof of live configuration or reachability. |
| CONFIGURED | Present in local Hermes/provider/delegation configuration | Selectable only if the live tool schema actually exposes it. |
| OBSERVED | Seen in a real run or existing logs, but not independently verified | Evidence of that one observation; scope and sample size matter. |
| VERIFIED | Repeated or independently checked evidence meeting a stated verification rule | Strongest current eligibility evidence, still freshness-bound. |
| ESTIMATED | Inferred or approximated, with method recorded | Never present as actual. |
| UNKNOWN | Not established | Never convert to zero, unlimited, available, or unavailable. |
| STALE | Once known, but outside its freshness window or contradicted by newer evidence | Re-verify only with user authorization; do not silently reuse. |

A record also needs `source`, `observed_at`, `valid_until` or a freshness rule, and a brief `notes` field. If a date is not known, write `null`, not an invented date.

## Provider-level fields

- Stable provider id and display name.
- Authentication/configuration state (never store API keys, tokens, cookies, or secret environment values).
- Known RPM, daily/monthly token limits, request caps, concurrency and reset windows.
- Shared quota-pool identity and other models/routes that consume that pool.
- User-declared exclusions, reserved capacity, approval requirements, and disabled status.
- Last-known availability/cooldown with source and timestamp.
- Evidence state for each fact; do not assign one status to the entire provider if fields differ.

## Model-level fields

- Exact model id and display name.
- Documented context window and modality support, if known.
- Evidence by task class: coding, debugging, code review, research, writing, reasoning, tool use, structured output, long-context synthesis, etc.
- Sample count, task definitions, acceptance method, and measured result where a performance claim exists.
- General capability claims must remain separate from route-specific runtime evidence.

## Route-level fields

- Stable route id and exact route label exposed by Advanced Delegation, when applicable.
- Provider id, model id, and profile/endpoint identity (non-secret only).
- Whether the route is actually configured and currently exposed in the live session.
- Eligible task classes, supported execution modes, tool availability, and known restrictions.
- Shared quota identity, priority/reservation class, cooldown, and known current state.
- Latency and token usage with measurement source and sample size.
- Observed failures and failure types. Do not collapse provider rejection, transport ambiguity, model non-completion, and failed acceptance into one failure count.

## Task-class evidence

A quality claim is meaningful only with its evaluation basis. Record:
- task class and bounded scenario description;
- model/provider route used;
- sample size and date;
- acceptance criteria and whether acceptance was objective, user-rated, or model-judged;
- quality result, elapsed time, observed tokens, retries, and limitations.

Do not run an automatic LLM judge on the normal request path. Historical or benchmark scores may inform the registry, but they are not a hidden runtime scoring formula and must not be presented as Scheduler policy.

## Update discipline

- Populate from authoritative docs, configuration the user authorizes you to inspect, and naturally collected execution evidence.
- Do not make quota probes, model probes, or synthetic benchmark calls just to fill blank cells.
- Do not overwrite a verified fact with an unsupported guess.
- Keep conflicting observations side by side with dates and scope; do not average incompatible task classes.
- Treat undocumented or missing values as UNKNOWN.
- Require explicit user review before changing protected/reserved route status or user restrictions.
- Record facts, not conclusions. The Skill makes per-request choices; it must not silently mutate policy because a registry entry changed.
