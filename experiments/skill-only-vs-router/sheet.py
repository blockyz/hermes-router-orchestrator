"""Offline only. Keep distinct paths and pilot observations separate."""

import csv
import json
import sys
from pathlib import Path

root = Path(__file__).parent / "measurement-data"
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(
    [
        "source",
        "arm",
        "case",
        "paired",
        "outcome",
        "seconds",
        "calls",
        "input",
        "output",
        "known_total",
        "depth",
        "width",
        "continuations",
    ]
)
for p in sorted(root.glob("*.json")):
    doc = json.loads(p.read_bytes())
    for i, d in enumerate(doc if isinstance(doc, list) else [doc]):
        src = p.stem + ":" + str(i)
        pair = src in ["live:4", "final-direct:0", "chain-A:0", "chain-B:0"]
        q = d.get("requests", [])

        def usage(k, q=q):
            return (
                sum(x[k] for x in q)
                if q and all(isinstance(x.get(k), int) for x in q)
                else "?"
            )

        a, b = usage("input"), usage("output")
        total = (
            a + b
            if isinstance(a, int) and isinstance(b, int)
            else d.get("usage", {}).get("total_tokens", "?")
        )
        chain = p.stem in ("chain-A", "chain-B")
        outcome = (
            "accepted"
            if d.get("accepted") or d.get("parent_accepted")
            else "unverified"
        )
        if (
            chain
            and d["steps"] == [["sealion-coding"] * 2]
            and d["answer"] == "1739:2581"
            and q[-1]["results"] == ["1739", "2581"]
        ):
            outcome = "accepted"
        if p.stem in ("initial-chain", "router-parent"):
            outcome = "partial"
        if p.stem == "managed":
            outcome = "blocked"
        if p.stem == "child" and d["tests"]:
            outcome = "child-only"
        nested = chain or p.stem in ("child", "compat")
        calls = len(q) if q else d["model_calls"]
        w.writerow(
            [
                src,
                d["arm"],
                d["case"],
                "yes" if pair else "no",
                outcome,
                d["seconds"],
                calls,
                a,
                b,
                total,
                int(nested),
                2 if chain else int(bool(calls)),
                1 if chain else max(0, calls - 1),
            ]
        )
