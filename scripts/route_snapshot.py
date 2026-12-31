"""Rebuild the static review from redacted inputs. No runtime imports or authority."""

import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from router import scoring, scoring_math

DOCS = Path(__file__).resolve().parents[1] / "docs"
CONTRACT = "Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md"


def build(data):
    indices = defaultdict(list)
    exports = defaultdict(list)
    for i, row in enumerate(data["live"]):
        indices[row["owner"], row["alias"]].append(i)
    live = set(indices)
    matched = set()
    routes = []
    provider_review = {}
    for group, item in enumerate(data["export"]):
        host = urlsplit(item["base-url"]).hostname
        ref = next(
            (d for d in data["references"] if host == d or host.endswith("." + d)),
            "UNKNOWN",
        )
        reference = data["references"].get(ref, {})
        doc = reference.get("facts", {})
        provider_review[ref if ref != "UNKNOWN" else host] = {
            "status": reference.get("status", "UNKNOWN"),
            "url": reference.get("url", "UNKNOWN"),
            "facts": doc,
        }
        for index, pair in enumerate(item["models"]):
            alias, _, upstream = pair.partition(" -> ")
            key = (item["name"], alias)
            exports[key].append(f"export:{group}:{index}")
            if key in live:
                matched.add(key)
            routes.append(
                {
                    "id": f"export:{group}:{index}",
                    "provider": item["name"] or "UNKNOWN",
                    "base_url": item["base-url"],
                    "alias": alias,
                    "upstream": upstream or "UNKNOWN",
                    "disabled": item["disabled"]
                    if item["disabled"] is not None
                    else "UNKNOWN",
                    "listed": key in live,
                    "reference": ref,
                    "model_facts": (
                        doc.get("models", {}).get(upstream, "UNKNOWN") if upstream else "UNKNOWN"
                    ),
                    "agentic_screen": (
                        "BELOW_MINIMUM"
                        if ref == "unorouter.com" and upstream.endswith(":free")
                        else "UNKNOWN"
                    ),
                }
            )
    reconciliation = []
    for owner, alias in sorted(live | set(exports), key=repr):
        rows = indices[owner, alias]
        ids = exports[owner, alias]
        if not rows or not ids:
            status = "EXPORT_ONLY" if ids else "LIVE_ONLY"
        else:
            status = "UNIQUE_LABEL" if len(rows) == len(ids) == 1 else "AMBIGUOUS"
        reconciliation.append({
            "provider_label": owner or "UNKNOWN", "alias": alias,
            "live_rows": rows, "export_ids": ids, "status": status,
        })
    historical = {}
    for row in data["registry"]:
        for category, value in row["legacy_checks"].items():
            match = re.fullmatch(r"(\d+)/(\d+)(?: \(.*\))?", value)
            if not match:
                continue
            passed, total = map(int, match.groups())
            if not 0 <= passed <= total or not total:
                raise ValueError("invalid check counts")
            historical["/".join((row["provider"], row["model_id"], category))] = (
                passed / total
            )
    durations = defaultdict(list)
    for attempt in data["attempts"]:
        key = "/".join(
            attempt[k] for k in ("provider", "alias", "category", "mode", "kind")
        )
        durations[key].append(attempt["duration_s"])
    axes = {
        "task": [
            "IMPLEMENTATION",
            "DEBUGGING",
            "REPOSITORY_ANALYSIS",
            "ARCHITECTURE_DESIGN",
            "REVIEW.CODE_REVIEW",
            "REVIEW.SECURITY_REVIEW",
            "TESTING_VERIFICATION",
            "DOCUMENTATION_SYNTHESIS",
        ],
        "role": ["COORDINATOR", "SPECIALIST"],
        "mode": ["ONE_SHOT", "AGENTIC", "HYBRID"],
        "risk": list(scoring.RISK),
        "complexity": ["LOW", "MEDIUM", "HIGH"],
    }
    return {
        "contract": CONTRACT,
        "sha256_lf": hashlib.sha256(
            (DOCS / CONTRACT).read_text(encoding="utf8").encode()
        ).hexdigest(),
        "date": data["date"],
        "provider_review": provider_review,
        "export_sha256": hashlib.sha256(
            json.dumps(data["export"], sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest(),
        "routes": routes,
        "reconciliation": reconciliation,
        "dispatch_enabled": False,
        "unresolved_live": sorted(alias for owner, alias in live - matched),
        "unresolved_bindings": [
            {
                "provider_label": owner,
                "alias": alias,
                "base_url": "UNKNOWN",
                "upstream": "UNKNOWN",
            }
            for owner, alias in sorted(live - matched)
        ],
        "unknown_unless_sourced": [
            "rpm",
            "tpm",
            "daily",
            "monthly",
            "context",
            "output",
            "concurrency",
            "pool",
            "reset",
            "tools",
            "function_calling",
            "streaming",
            "agentic",
            "api",
            "hermes",
            "headroom",
        ],
        "axes": axes,
        "profile_count": math.prod(map(len, axes.values())),
        "profile_default": {
            "capability": "UNKNOWN",
            "evidence": "INSUFFICIENT",
            "acceptance": "UNKNOWN",
            "quality": "NOT_PRODUCED",
            "critical_failure": "UNKNOWN",
            "reliability": "UNKNOWN",
            "qualification": scoring.gate(["INDETERMINATE"]),
            "operational": "NOT_PRODUCED",
            "effective_rpm": "UNKNOWN",
            "workflow": "UNKNOWN",
        },
        "provisional_single_bound_n": {
            k: scoring_math.all_success_sample(p, alpha)
            for k, (_, p, alpha, *_) in scoring.RISK.items()
        },
        "legacy_check_fractions": historical,
        "observed_attempt_seconds": {
            k: {
                "n": len(v),
                "p50": scoring_math.nearest_rank(v, 0.5),
                "p95": scoring_math.nearest_rank(v, 0.95),
            }
            for k, v in durations.items()
            if None not in v
        },
    }


if __name__ == "__main__":
    result = build(json.loads((DOCS / "route-input.json").read_text(encoding="utf8")))
    (DOCS / "route-snapshot.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
