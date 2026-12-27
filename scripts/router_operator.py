"""Trusted console only. Review the exact diff before approving an overlay."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from router.intelligence import query

if __name__ == "__main__":
    op, v = sys.argv[1:]
    if (
        op not in ("approve_version", "activate_version", "rollback_to")
        or not sys.stdin.isatty()
    ):
        raise SystemExit("Interactive operator required")
    db = Path(os.environ["HERMES_HOME"]) / "advanced-router-runtime/router.db"
    print(json.dumps(query(db, {"validate_version": v}), indent=2))
    if input(f"Type {op} {v} to confirm: ") != f"{op} {v}":
        raise SystemExit("Cancelled")
    print(query(db, {op: v}, operator=True))
