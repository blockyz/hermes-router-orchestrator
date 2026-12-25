"""Route liveness check — PROPOSED module (additive; not wired into any
production path until the owner authorizes the B0/repair step).

Closes the boundary gap documented in
docs/koskon-route-mismatch-and-b0-preparation.md (task 2):

    model_map option --(hermes config)--> model name
                                        |
                     (nothing today validates this against the live
                      CLIProxyAPI catalog, so a route stays "active" in
                      E:/hermes/config.yaml after its provider is
                      disabled in D:/cliproxy/config.yaml)

This module provides PURE, deterministic checks over caller-supplied
inputs (no I/O, no network, no secrets). It is the unit-testable core
of the proposed Router-boundary liveness gate.

Architecture alignment (Hermes Router & Orchestrator responsibilities):
the Router decides recovery/availability; this module is a Router-level
validation concern (route <-> live catalog consistency), evaluated at
dispatch time by the enforcement hook and at sync time by sync_models.
"""
from __future__ import annotations

import json
import re
from typing import Dict, Iterable, List, Optional, Set

__all__ = [
    "parse_model_map_options",
    "load_catalog_ids",
    "stale_routes",
    "LIVENESS",
]

# Liveness states
LIVE = "live"                # model present in live catalog
STALE_DISABLED = "stale"     # model absent from live catalog (provider disabled or model removed)
UNRESOLVED = "unresolvable"  # option has no model mapping in hermes config
UNKNOWN = "unknown"          # catalog input was empty/missing (fail closed: treat as stale)

_OPTION_RE = re.compile(r"^\s*- name:\s*(\S+)")
# model values may contain spaces ("coder flash koskon") or quotes:
# capture the ENTIRE rest of the line, mirroring the enforcement hook's
# `stripped.split(":", 1)[1].strip()` semantics (pre_tool_call_enforce.py L78).
_MODEL_RE = re.compile(r"^\s*model:\s*(\S.*)$")
_NAME_PLAIN_RE = re.compile(r"^\s*name:\s*(\S+)")


def parse_model_map_options(hermes_config_text: str) -> Dict[str, str]:
    """Parse delegation.backends.model_map.options from Hermes config text.

    Returns {option_name: model_name}. Replicates the minimal YAML
    semantics of the enforcement hook's manual parser (options live under
    `delegation.backends.model_map.options`, entries are `- name: X` with
    a `model: Y` line). Deterministic; empty on malformed input.
    """
    mapping: Dict[str, str] = {}
    in_model_map = False
    in_options = False
    current: Optional[str] = None
    for line in hermes_config_text.splitlines():
        stripped = line.strip()
        if not in_model_map:
            if stripped.startswith("model_map:"):
                in_model_map = True
            continue
        if stripped.startswith("options:"):
            in_options = True
            continue
        if not in_options:
            # dedent out of options -> leave model_map
            if stripped and not stripped.startswith("#"):
                in_model_map = False
                in_options = False
            continue
        m = _OPTION_RE.match(line)
        if m:
            current = m.group(1).strip().strip("'\"")
            mapping[current] = ""
            continue
        m = _MODEL_RE.match(line)
        if m and current is not None:
            mapping[current] = m.group(1).strip().strip("'\"")
    # drop entries without a resolvable model (hook semantics: `if v`)
    return {k: v for k, v in mapping.items() if v}


def load_catalog_ids(catalog_source) -> Set[str]:
    """Return the set of model IDs exposed by a CLIProxyAPI catalog.

    catalog_source: a JSON string (as returned by GET /v1/models), a path
    to a saved catalog file, or an already-parsed dict (our evidence-dump
    shape {"tag","ts","count","ids":[...]} or OpenAI {"data":[{id}]}).
    Never mutates or writes anything.
    """
    if isinstance(catalog_source, dict):
        d = catalog_source
    elif isinstance(catalog_source, (str, bytes)):
        if isinstance(catalog_source, str) and not catalog_source.lstrip().startswith(("{", "[")):
            with open(catalog_source, encoding="utf-8") as f:
                d = json.loads(f.read())
        else:
            d = json.loads(catalog_source)
    else:
        raise TypeError(f"unsupported catalog source: {type(catalog_source)!r}")
    if isinstance(d, dict) and "ids" in d and isinstance(d["ids"], list):
        # our evidence-dump shape: {"tag","ts","count","ids":[...]}
        return set(d["ids"])
    data = d.get("data", []) if isinstance(d, dict) else d
    return {m["id"] for m in data if isinstance(m, dict) and "id" in m}


def stale_routes(
    options: Dict[str, str],
    catalog: Iterable[str],
    registry: Optional[Dict[str, Dict]] = None,
) -> List[dict]:
    """Classify every model_map option against the live catalog.

    Returns a list of finding dicts, one per option:
      {"option","model","state","reason"}
    with state in {LIVE, STALE_DISABLED, UNRESOLVED, UNKNOWN}.

    Fail closed: an empty/absent catalog yields UNKNOWN for every option
    (never silently "live").
    """
    ids = set(catalog)
    results: List[dict] = []
    for option, model in options.items():
        if not model:
            results.append({"option": option, "model": model, "state": UNRESOLVED,
                           "reason": "no model mapping in hermes config"})
            continue
        if not ids:
            results.append({"option": option, "model": model, "state": UNKNOWN,
                           "reason": "catalog empty/missing; fail closed"})
            continue
        if model in ids:
            results.append({"option": option, "model": model, "state": LIVE,
                           "reason": "present in live catalog"})
        else:
            reason = "absent from live catalog (provider disabled or model removed)"
            if registry is not None:
                reg = registry.get(model)
                if reg:
                    removed = reg.get("removed")
                    mode = reg.get("usage_mode")
                    reason += (f"; registry: removed={removed} usage_mode={mode}")
            results.append({"option": option, "model": model, "state": STALE_DISABLED,
                           "reason": reason})
    return results


def dead_route_options(options: Dict[str, str], catalog: Iterable[str]) -> Set[str]:
    """Option names that must NOT be dispatchable right now (fail-closed set)."""
    return {r["option"] for r in stale_routes(options, catalog)
            if r["state"] in (STALE_DISABLED, UNRESOLVED, UNKNOWN)}
