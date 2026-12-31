# Native managed-send SDK seam — upstream integration requirements

Status: required external integration capability, **not implemented**. Minimal current receipt request submitted as [upstream #181146](https://github.com/NousResearch/hermes-agent/issues/181146); [exact request](NATIVE_RECEIPT_UPSTREAM_REQUEST.md). Submission is not implementation or acceptance. Historical broader proposal below remains non-normative. Based on fresh official documentation/installed-source review on 2026-12-31 at Router baseline `d507684650124314089da8c40c04a8eda63431da`. [Backlog PC2](PRODUCT_COMPLETION_BACKLOG.md) · [gap report](NATIVE_OWNERSHIP_GAPS.md).

## Latest owner decision

The global every-backend interception prerequisite below is superseded for native integration by the simplified decision in PRODUCT_CONTRACT.md. This document remains a precise higher-coverage upstream proposal, not a reason to stop all route-specific integration. Known physical rate limits must still be enforced by an actual native/provider/transport boundary; telemetry alone is not enforcement.

## Reuse what already exists

Public `ctx.subagent_lifecycle.launch` supports explicit configured provider/model selection before child construction. Pinned children do **not** inherit the parent's cross-provider fallback chain. Thus lack of a separate fallback-policy field does not mean absence of all fallback control. Keep native same-route retries and verify pinned-child behavior; do not request a second fallback engine. Exact account/endpoint/shared-pool binding and auxiliary/credential rotation remain separate predicates.

Sources: [lifecycle](https://hermesagent.com/docs/developer-guide/subagent-lifecycle-api), [fallback pinning](https://hermesagent.com/docs/user-guide/features/fallback-providers#where-fallback-works). Installed source: `agent/subagent_lifecycle.py:294–307`, `agent/subagents/config.py:618–629,758–762`, `hermes_cli/fallback_config.py:264–285`.

## Counterexamples requiring a mandatory lower boundary

- `agent/turn_api_call.py:108–160` wraps one streaming operation; `agent/chat_completion_helpers.py:3654–3688` performs internal stream attempts.
- `agent/codex_headers.py:175–210` can call `super().send` twice per client operation in sync/async paths.
- `agent/auxiliary_hooks.py:233–257,274–309` catches observer failures and continues execution.
- [NeMo Relay](https://hermesagent.com/docs/integrations/nemo-relay) is a supported lower-level option, but its documented enforcement coverage permits bypass on initialization failure, overlapping turns and nested managed callbacks. Installed `agent/relay_llm.py:67–215` therefore cannot alone establish mandatory admission for every operation.

All installed-source paths above are relative to `C:/Program Files/WindowsApps/NousResearch.HermesBundled_2026.8665.2170.0_x64__e60prshbsznhj/app/resources/agent-payload/hermes-agent`. They are source evidence, not live transport qualification. No provider was called in this review.

## Fresh continuation review — baseline d06f5f9

Independent read-only review again found the internal stream reconnect and Codex replay counterexamples, and documented Relay bypasses. PC2 remains blocked for this reviewed installation, not permanently unsupported. Primary OpenAI construction already sets `max_retries=0` (`agent/agent_runtime_helpers.py:1552–1554`); do not claim generic primary SDK retries are occurring. Native internal reconnect/replay still requires separate admission. The static probe's BLOCKED verdict is deliberately hard-coded: its 15 present symbols and five UNVERIFIED guarantees are inventory evidence, not independent proof of API absence. The concrete source counterexamples supply that evidence. No upstream issue posted, no core edit or replacement plugin authorized by this review.

## Minimal additive public contract

1. Attach an inherited managed Task/Attempt scope before child construction or any possible send. Missing enforcement fails managed work closed, leaving ordinary unmanaged requests unchanged.
2. `admit(send_context) -> grant` before **each physical send**, including reconnect/reissue, SDK replay, credential/client rebuild, cache warming and sync/async auxiliary work. Denial or persistence failure must produce zero sends without fall-through.
3. Supply exact opaque route identity (provider, model, endpoint/deployment, protocol, account/shared pool), unique physical-send ID and retry-parent ID. Validate rotations through fresh admission.
4. `settle(grant, outcome)` at complete body/stream termination or abort; distinguish NOT_SENT, definitive completion and UNKNOWN, retain attributable ACTUAL/ESTIMATED/UNKNOWN usage. Possible-send uncertainty fences replay and unsafe dependent effects.
5. Emit definitive native exhaustion evidence distinct from unresolved sends/effects. Hermes retains retries; Router asks Scheduler for a qualified new Attempt only after proven settlement/exhaustion.
6. Guarantee this across threads, nested and auxiliary/background calls. An observer or optional Relay wrapper with documented bypass does not satisfy it.

No private imports/monkeypatch, installed core edit, replacement provider/plugin, proxy recreation of native lifecycle or disabled-native-retry workaround is accepted.

## Offline upstream acceptance contract

Use actual Windows `hermes.exe` through CMD/PowerShell with contained counting transport, not direct AIAgent only:

- denied admission and pre-send ledger failures: zero physical sends;
- reconnect/replay: distinct send identity and fresh grant for every send;
- partial/lost stream: durable UNKNOWN and zero unsafe replay;
- pinned child: no inherited parent cross-provider fallback;
- native same-route retries: unchanged with Router fallback consent disabled;
- terminal child with unsettled auxiliary/effect: no accepted result or dependent dispatch;
- ordinary unmanaged control: unchanged.

[Official SDK guidance for missing seams](https://hermesagent.com/docs/developer-guide/plugins/sdk-guide#outside-the-current-sdk) directs an upstream feature request. The minimal current receipt request has now been submitted and independently verified OPEN as [#181146](https://github.com/NousResearch/hermes-agent/issues/181146); [submitted body](NATIVE_RECEIPT_UPSTREAM_REQUEST.md). This is not an implemented API or external acceptance. Until a supported seam is verified, continue independent work without inferring settlement/exhaustion or claiming Product Complete.
