# SDK seam request: attributable native attempt completion receipts

## Feature request

Expose a supported Python plugin SDK service for a native child Attempt's independent send/effect settlement and native retry exhaustion. This is a request for a missing public integration seam, not a claim of a Hermes defect or a request to replace Hermes retries/tools/permissions.

## Use case

An opt-in Router plugin uses `ctx.subagent_lifecycle.launch/wait/result` with explicitly selected provider/model, a stable parent/session/correlation identity and a durable launch reservation. Hermes owns native planning, tools, permissions and same-route retries. After a definitively failed native Attempt, an external Scheduler may select a different qualified route under the unchanged Task contract. It must not do so while a previous send/effect is unresolved, or merely because a terminal state says FAILED.

Current official documentation describes terminal lifecycle results, but does not document a separate whole-attempt settlement/exhaustion receipt. `ready`, terminal state, result hash, error hooks and usage totals are useful observations; our integration cannot interpret them as independent proof of all pending sends/effects being resolved or retry exhaustion. We currently retain UNKNOWN exposure and refuse automatic fallback rather than invent that evidence.

Documentation reviewed: https://hermesagent.com/docs/developer-guide/subagent-lifecycle-api and https://hermesagent.com/docs/developer-guide/plugins/sdk-guide#outside-the-current-sdk . Please point to an existing supported seam if one already supplies these semantics.

## Proposed minimal contract (names illustrative)

A versioned, non-payload receipt available through the SDK and plugin-host wire service, correlated to the exact immutable child handle, parent, Attempt correlation and selected route:

- Settlement independently distinguishes definitive settled completion, NOT_SENT and UNKNOWN, and states its scope (including unresolved auxiliary operations or tool effects). An unresolved effect must not become settled solely because the child ended.
- Native failure/exhaustion is a separate field and reason emitted after native recovery decisions finish; an intermediate error hook is not sufficient. Cancellation/interruption are not automatically exhaustion.
- Receipt contains an opaque authoritative reference, timestamps, route identity and attributable usage with ACTUAL/ESTIMATED/UNKNOWN semantics. No transcript, credentials or hidden reasoning is needed.
- Read/reconnect is idempotent and never starts/replays a child. If durable recovery is unsupported, report that limitation explicitly; process-local terminal visibility must not imply replay permission.
- Preserve native retries independently of whether external cross-route fallback is enabled. The receipt authorizes neither dispatch nor capacity: the plugin rechecks Scheduler qualification and fresh admission.

This request does NOT require a universal interception framework for every backend. Launch/exposed-invocation admission and hidden physical-send coverage are separate claims; unexposed coverage remains UNKNOWN. For routes with known physical rate limits, a separately trusted native/provider/transport enforcing boundary is still needed.

## Bounded ONE_SHOT related question

Is there a supported per-call bounded LLM service option that keeps native same-route retries but forbids auxiliary cross-route fallback? Provider/model overrides alone should not be treated as such a guarantee. An explicit documented option or supported refusal would let the Router preserve Scheduler-exclusive cross-route selection without a custom HTTP loop.

## Acceptance evidence requested

Use the public Windows `hermes.exe` via CMD/PowerShell, disposable homes and contained counting transport; direct AIAgent tests are supplemental:

1. Pinned child, native same-route transient failure then success: native retries unchanged with Router fallback disabled.
2. Definitive exhausted failure: independent settled and exhausted receipt; external Scheduler admits a new Attempt once, preserving prior costs and contract.
3. Lost/partial response, unresolved tool effect, or post-send receipt persistence failure: UNKNOWN, zero unsafe replay/fallback/dependent dispatch.
4. Success, failure, cancellation and interruption each preserve accurate independent settlement semantics.
5. Receipt identity substitution and stale/forged references fail closed; repeated reads do not dispatch.
6. Ordinary unmanaged execution remains unchanged.

## Environment and limits of evidence

Inspected Windows bundled distribution identifier: `2026.8665.2170.0`. Router repository baseline: `57c098b0fc7d2bb6c2646d03dcad1f68aa120e82` (https://github.com/blockyz/hermes-router-orchestrator). Existing contained public CLI tests establish a narrow AGENTIC launch/delivery path, not whole-attempt receipts, live provider qualification or general SDK absence. No provider traffic is required to reproduce the integration question. No installed core modification, retry disabling, monkeypatch or replacement plugin is proposed.
