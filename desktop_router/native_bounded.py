"""Executable compatibility proposal, NOT an installed bounded execution adapter.

Installed Hermes 1.1.2 public ingress:
  ctx.llm.complete -> PluginLlm._invoke_sync -> auxiliary_client.call_llm
  -> _call_llm_impl -> native transient retry -> _aux_recovery_ladder.

Source anchors in the inspected distribution:
  agent/plugin_llm.py:497-509, 598-624 (complete and public-call forwarding)
  agent/auxiliary_client.py:7759-7807 (public request), 7953-7983 (native
  retries), 7579-7640 (non-auth failures may hop to Main despite explicit
  provider/model and empty configured chains).

The public stream=True branch at auxiliary_client.py:7922-7929 skips the
completed-response retry/validation ladder; it is NOT a substitute with native
retry parity. sync_caller injection replaces the entire host invocation and is
explicitly not public plugin API. Neither is used here.

Smallest proposed additive public option: same_route_only=True on complete
(and async/structured siblings), forwarded to call_llm and its native recovery
ladder. It must bind the resolved provider, model, endpoint, API mode AND
credential/account surface before the first send; refuse before sending if the
host cannot honor the binding. Preserve native same-route retry/backoff and
request repairs. Suppress all cross-binding discovery/Main/fallback/key-pool
hops; never implement another retry loop in Router. Default False preserves
ordinary Hermes behavior. The option is PROPOSED, not upstream implemented or
submitted. Mere signature presence is not enforcement evidence.

Required upstream counting-transport acceptance contract:
* A200: one A send, no tools/agent loop; actual exact binding in receipt.
* A503 -> A200: native retries only, no B/Main; A503 exhaustion also no B/Main.
* Received 503 is distinct from lost receipt: a disconnected/unknown outcome
  must not authorize Router replay, fallback, or capacity release.
* Concurrent requests cannot change each other's binding; all recovery and
  credential-rebuild paths remain bound, not just the initial dispatch.
* Each usage direction retains presence/source; absent/defaulted zero UNKNOWN,
  authoritative reported zero ACTUAL. Current PluginLlmUsage defaults missing
  counts to zero (plugin_llm.py:381-401), so its counts alone are not provenance.
* Native result success/error alone certifies neither whole-attempt settlement
  nor retry exhaustion. Those receipts remain a separate integration dependency.

This module performs read-only AST inspection and refuses unsupported dispatch.
It contains no inference client, HTTP retries, lifecycle patch or registration.
E2E-04 stays BLOCKED until a real public option passes the contract above and
is integrated through the installed Windows CLI. Do not install this proposal
as a purported working ONE_SHOT adapter.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

PROPOSED_OPTION = "same_route_only"


class NativeBoundedUnavailable(RuntimeError):
    """No verified public same-route bounded contract; no send is permitted."""


@dataclass(frozen=True)
class BoundedCompatibility:
    """Source compatibility facts, never dispatch authority or a capability grant."""

    complete_parameters: tuple[str, ...]
    call_llm_parameters: tuple[str, ...]
    proposed_option_present: bool
    enforcement: str = "NOT_VERIFIED"
    dispatch_supported: bool = False


def _parameters(path: Path, name: str, owner: str | None = None) -> tuple[str, ...]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    body = tree.body
    if owner is not None:
        classes = [node for node in body if isinstance(node, ast.ClassDef) and node.name == owner]
        if len(classes) != 1:
            raise ValueError("Native bounded class definition not uniquely found")
        body = classes[0].body
    definitions = [node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and node.name == name]
    if len(definitions) != 1:
        raise ValueError("Native bounded function definition not uniquely found")
    args = definitions[0].args
    # **kwargs is deliberately not evidence for an explicitly supported option.
    return tuple(arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs)
                 if arg.arg not in {"self", "cls"})


def inspect_native_bounded(runtime_root: str | Path) -> BoundedCompatibility:
    """Read installed source without importing runtime or touching its profile.

    A future signature change reports presence only, never silent activation.
    Runtime behavior and official semantics still require independent validation.
    """
    root = Path(runtime_root)
    complete = _parameters(root / "agent/plugin_llm.py", "complete", "PluginLlm")
    call = _parameters(root / "agent/auxiliary_client.py", "call_llm")
    return BoundedCompatibility(complete, call, PROPOSED_OPTION in complete and PROPOSED_OPTION in call)


def refuse_unverified_bounded_dispatch(compatibility: BoundedCompatibility) -> None:
    """Always fail closed: source API presence does not verify enforcement.

    No callable or messages are accepted, so this proposal cannot accidentally
    dispatch through the known route-leaking facade or replay an UNKNOWN send.
    """
    reason = ("NATIVE_BOUNDED_ENFORCEMENT_NOT_VERIFIED" if compatibility.proposed_option_present
              else "NATIVE_BOUNDED_SAME_ROUTE_OPTION_MISSING")
    raise NativeBoundedUnavailable(reason)
