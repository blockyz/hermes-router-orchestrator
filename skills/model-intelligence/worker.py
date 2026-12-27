"""Standalone offline CLI for the current profile. No network or ambient catalog edits."""

import json
import os
import sys
from pathlib import Path


def main():
    home = Path(os.environ["HERMES_HOME"]).resolve()
    runtime = Path(__file__).resolve().parents[2]
    if runtime == home:
        runtime = home / "plugins/advanced-router-orc/runtime"
    sys.path.insert(0, str(runtime))
    from router.intelligence import query
    from router.liveness import _unique

    db = home / "advanced-router-runtime/router.db"
    db.parent.mkdir(exist_ok=True)
    request = json.loads(sys.stdin.read(), object_pairs_hook=_unique)
    if set(request) & {"approve_version", "activate_version", "rollback_to"}:
        raise ValueError("Use a trusted operator console, not Skill input")
    print(json.dumps(query(db, request), indent=2))


if __name__ == "__main__":
    main()
