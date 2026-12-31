"""Offline installed-source capability inventory; never imports Hermes or reads credentials.

Usage (CMD/PowerShell): python scripts/native_boundary_probe.py --source-root <installed-source>
Exit 2 means missing/unproven physical-send guarantees, not a broken provider.
This is static evidence, NOT live qualification or proof that a plugin is enabled.
Proposed upstream contract below is a requirement, not an API claimed to exist.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

# Explicit input avoids importing Hermes (which may discover plugins/read profile secrets).
# Each symbol is inspected in its declaring class, not matched in comments or strings.
CAPABILITIES = {
    "native_lifecycle": ("agent/subagent_lifecycle.py", "SubagentLifecycleService.launch"),
    "plugin_lifecycle": ("hermes_cli/plugins_context.py", "PluginContext.subagent_lifecycle"),
    "provider_registration": ("providers/__init__.py", "register_provider"),
    "provider_client": ("providers/base.py", "ProviderProfile.create_client"),
    "provider_client_defaults": ("providers/base.py", "ProviderProfile.build_client_kwargs_extras"),
    "sdk_http_helper": ("hermes_sdk/models.py", "provider_http_client"),
    "sdk_provider_registration": ("hermes_sdk/plugin.py", "Plugin.provider"),
    "sdk_model_factory": ("hermes_sdk/plugin.py", "Plugin.model_provider"),
    "sdk_model_declaration": ("providers/model.py", "ModelProvider"),
    "sdk_http_endpoint": ("providers/model.py", "ApiEndpoint"),
    "sdk_execution": ("hermes_sdk/middleware.py", "llm_execution"),
    "primary_client_construction": ("agent/agent_runtime_helpers.py", "create_openai_client"),
    "auxiliary_client_construction": ("agent/auxiliary_client.py", "_create_openai_client"),
    "auxiliary_profile_client": ("agent/auxiliary_client.py", "_api_key_profile_supplied_client"),
    "native_http_builder": ("agent/process_bootstrap.py", "build_keepalive_http_client"),
}

UPSTREAM_CONTRACT = {
    "status": "PROPOSED_NOT_SHIPPED_API",
    "registration": "Public managed-scope physical-send policy negotiated before child launch; absent capability fails managed launch closed, ordinary inference unchanged.",
    "before_send": "Synchronous/async fail-closed admit(context) -> grant immediately before EACH physical dispatch; durable pre-send failure/deny sends nothing and cannot become retryable transport failure.",
    "identity": ["job_id", "task_id", "attempt_id", "native_child_id", "session_id", "logical_request_id", "physical_send_id", "retry_parent_id", "purpose", "provider_id", "model_id", "configured_route_id", "endpoint_deployment_id", "protocol_adapter_id", "account_pool_id", "grant_id"],
    "privacy": "Opaque route/account identities, never credentials, headers, prompts or response bodies in admission evidence.",
    "coverage": ["primary", "continuation", "native_retry", "stream_reconnect", "diagnostic_reissue", "codex_replay", "cache_warm", "auxiliary_sync", "auxiliary_async", "credential_rotation", "client_rebuild", "provider_switch"],
    "completion": "Host invokes settle(grant, result) after body/stream terminal or abort, not merely response headers; separate status, dispatch certainty, native terminal classification, actual/estimated/unknown input/output usage and source. HTTP 500/503 counts as sent failure.",
    "unknown": "Possible send or partial/lost stream persists UNKNOWN exposure and stops replay/reconnect/fallback/tools for that unresolved operation until explicit reconciliation; observer exceptions cannot erase it.",
    "retry_owner": "Hermes retains native retry classification/schedule/count independently of Router fallback consent; every safe native retry gets fresh admission, no second Router retry loop.",
    "fallback_owner": "Public per-launch binding freezes Scheduler-selected exact route and suppresses native cross-route/account-pool fallback for managed scope; native same-route retries stay intact. Definitive native exhaustion with no unresolved sends/effects returns to Scheduler for qualified fallback/new Attempt; Main remains pinned and last/authorized.",
    "concurrency": "Managed context propagates into threads/background tasks and async calls without cross-task leakage; auxiliary calls on another route require independent qualified admission or explicit safe refusal.",
    "verification": "Public CLI offline counting transport tests for every coverage path: deny and ledger failure zero sends, two native retries two grants, partial stream UNKNOWN zero replay, per-route identity after rotation, stream completion settlement, native exhaustion before Scheduler fallback, and ordinary unmanaged control unchanged.",
}

# API presence alone cannot establish these semantic properties. Keep them UNKNOWN until
# a versioned public contract plus independent deterministic integration evidence exists.
REQUIRED_GUARANTEES = (
    "universal_physical_send_admission",
    "stream_terminal_settlement",
    "unknown_no_replay_fence",
    "exact_route_and_managed_lineage",
    "native_retry_scheduler_fallback_separation",
)


def _symbols(tree: ast.AST, prefix: str = "") -> dict[str, int]:
    found = {}
    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            found[name] = node.lineno
            if isinstance(node, ast.ClassDef):
                found.update(_symbols(node, name + "."))
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    found[prefix + target.id] = node.lineno
    return found


def inspect_source(source_root: Path) -> dict:
    """Read allowlisted Python source only; output hashes/symbol locations, never source values."""
    source_root = Path(source_root).resolve()
    files = {}
    symbols = {}
    missing = []
    errors = []
    for relative in sorted({value[0] for value in CAPABILITIES.values()}):
        path = source_root / relative
        try:
            # Reject symlinks escaping the supplied installed-source tree.
            path.resolve().relative_to(source_root)
            raw = path.read_bytes()
            tree = ast.parse(raw.decode("utf-8-sig"), filename=relative)
        except FileNotFoundError:
            missing.append(relative)
            continue
        except (OSError, ValueError, SyntaxError, UnicodeError) as exc:
            # Exception text can contain source lines; emit only a safe category.
            errors.append({"path": relative, "error": type(exc).__name__})
            continue
        files[relative] = {"sha256": hashlib.sha256(raw).hexdigest()}
        symbols[relative] = _symbols(tree)
    capabilities = {}
    for name, (relative, symbol) in CAPABILITIES.items():
        line = symbols.get(relative, {}).get(symbol)
        capabilities[name] = {"present": line is not None, "path": relative, "symbol": symbol, "line": line}
    return {
        "schema_version": 1,
        "scope": "READ_ONLY_STATIC_INSTALLED_SOURCE_NOT_RUNTIME_CERTIFICATION",
        "status": "BLOCKED",
        "integration_ready": False,
        "inference_calls": 0,
        "imports_installed_code": False,
        "source_files": files,
        "capabilities": capabilities,
        "missing_files": missing,
        "source_errors": errors,
        "guarantees": {name: "UNVERIFIED" for name in REQUIRED_GUARANTEES},
        "findings": [
            "ProviderProfile.create_client is a supported out-of-tree provider transport seam, not universal managed-send admission.",
            "build_client_kwargs_extras can supply OpenAI http_client defaults on primary path; exceptions are caught and explicit kwargs win. Auxiliary OpenAI construction does not invoke that hook.",
            "create_client also reaches selected API-key auxiliary branches; strict_client avoids those branches silently falling through, but is not universal scope or lineage propagation.",
            "SDK ApiEndpoint declares URL/env only; ExternalProcess client factory is not an HTTP transport injection API. provider_http_client builds a client for plugin use, not a registered native client factory.",
            "httpx request hooks cannot alone prove route/task binding or stream-terminal settlement; response hooks fire at headers. Replacing default clients may drop native Codex/proxy/TLS behavior.",
            "Presence does not establish cache-warmer, stream-reconnect, diagnostic or Codex replay coverage, UNKNOWN fencing, or per-launch native fallback ownership.",
        ],
        "action": "Request upstream supported managed physical-send contract below; do not patch installed core, disable native retries, monkeypatch clients or substitute a plugin. Re-audit future source and execute deterministic coverage tests before enabling managed dispatch.",
        "upstream_contract": UPSTREAM_CONTRACT,
    }


def exit_code(report: dict) -> int:
    """Static inventory cannot certify semantic send coverage; require explicit future review."""
    return 0 if report.get("integration_ready") is True else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path, help="Installed Hermes source directory; no inference or profile reads")
    args = parser.parse_args(argv)
    report = inspect_source(args.source_root)
    print(json.dumps(report, indent=2, sort_keys=True))
    return exit_code(report)


if __name__ == "__main__":
    raise SystemExit(main())
