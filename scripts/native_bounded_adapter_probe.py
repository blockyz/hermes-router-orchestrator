"""Provider-free installed API check; emits facts, never attempts inference.

Run: python scripts/native_bounded_adapter_probe.py --runtime-root <installed-root>
Exit 0 means inspection succeeded, NOT E2E-04 acceptance. The JSON explicitly
reports BLOCKED; --require-supported returns 2 for automation expecting support.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from dataclasses import asdict
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--require-supported", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "desktop_router/native_bounded.py"
    # Load only this source proposal, not plugin __init__ or installed Hermes.
    import sys
    spec = importlib.util.spec_from_file_location("native_bounded_proposal_probe", source)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = module.inspect_native_bounded(args.runtime_root)
    paths = [source, args.runtime_root / "agent/plugin_llm.py",
             args.runtime_root / "agent/auxiliary_client.py"]
    print(json.dumps({
        "e2e_04": "BLOCKED", "surface": "READ_ONLY_INSTALLED_SOURCE_COMPATIBILITY",
        "native_http_scenarios": "NOT_RUN_NO_SUPPORTED_SAME_ROUTE_OPTION",
        "native_retry_owner": "Hermes (unchanged; no Router retry implementation)",
        "live_inference": "NOT_TESTED", "compatibility": asdict(result),
        "sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
        "next_required_change": "Public same_route_only option with native counting-transport contract",
    }, indent=2))
    return 2 if args.require_supported else 0


if __name__ == "__main__":
    raise SystemExit(main())
