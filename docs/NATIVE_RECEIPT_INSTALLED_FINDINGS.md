# Installed native receipt investigation — 2027-01-01

**Refinement:** [subsequent ownership audit](EXECUTION_OWNERSHIP_TIMEOUT_AUDIT.md) proves bounded public wait is observation-only and identifies native internal deferred-cleanup completion. The early FAILED reproduction persists without a Router execution deadline, through native heartbeat staleness. Do not interpret this earlier source report as claiming Router wait expires execution or Hermes has no internal completion distinction.

Baseline: `57c098b0fc7d2bb6c2646d03dcad1f68aa120e82`. Read-only delegated source inspection, not execution or live qualification. [Request #181146](https://github.com/NousResearch/hermes-agent/issues/181146) · [submitted request](NATIVE_RECEIPT_UPSTREAM_REQUEST.md).

## Inspected build

Windows bundle `2026.8665.2170.0`; SDK `0.1.0-beta` (`hermes_sdk/__init__.py:72`). Paths below are relative to its `app/resources/agent-payload/hermes-agent/`. Child runtime model: soli xi/custom, not SeaLion. No installed core/profile/provider or fixture changes; no provider inference, tests or activation in this inspection.

## Concrete lifecycle counterexample

- `agent/subagents/child_run.py:1286–1303` returns a `timeout` entry while `future.done()` can be false, recording `close_deferred=True`.
- `agent/subagents/spawn.py:516–518,543–544` returns that entry and defers cleanup of the still-owned child.
- `agent/subagent_lifecycle.py:426–440` maps the non-completed/non-interrupted status to FAILED and constructs a ready terminal result.

Thus public FAILED/ready can coexist with an unfinished native worker. It cannot independently certify whole-attempt send/effect settlement or native retry exhaustion. This is a source-path finding, not a freshly executed timeout reproduction.

`SubagentResult` (`agent/subagent_lifecycle.py:114–127`) contains state, readiness, summary, error, usage/tool metadata and result hash, not a separate receipt. Usage/tool projections at :432–435 do not expose deferred-close evidence. Arbitrary exceptions at :437–439 also become FAILED. SDK `session.prompt.settled` (`hermes_sdk/messaging.py:125–146`) concerns viewer prompts, not managed Attempts.

## ONE_SHOT constraint

SDK LLM service signature/implementation (`hermes_sdk/services.py:383–409`, `hermes_cli/plugin_sdk/llm.py:73–114`) has no per-call route/fallback-policy restriction. Legacy provider/model overrides (`agent/plugin_llm.py:497–509,616–632`) invoke the auxiliary client. `agent/auxiliary_client.py:7579–7595` permits provider fallback on capacity-class failures even for explicit providers; :7637–7640 can select Main fallback; :7672–7700 permits provider fallback after native recovery. Empty task fallback configuration is not a same-route-only guarantee.

Pinned lifecycle children do not inherit the parent's fallback chain (`agent/subagents/config.py:618–629`, `agent/subagent_lifecycle.py:294–307`); this partial AGENTIC control does not create bounded ONE_SHOT semantics or settlement proof.

## Integration decision

No supported authoritative receipt producer was found in this inspected build; no safe Router-only activation follows. Keep UNKNOWN/no-replay. Once an actual trusted producer exists, connect it through `NativeExecutionBridge` evidence callbacks and the existing `execute_native_recovery` checks, without changing native retry ownership. Require an exact-child/Attempt receipt for settlement and a separate exhaustion record; do not derive either from FAILED, hooks or model metadata. Hidden physical-send coverage remains UNKNOWN rather than a universal integration gate.

PC2–PC7 remain OPEN; Product Complete NO. Upstream submission and source inspection are not runtime repair or public CLI acceptance.
