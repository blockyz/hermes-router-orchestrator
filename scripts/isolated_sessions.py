"""Reopen the completed available scenario in a fresh installed Host process."""

import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    home = Path(os.environ["HERMES_HOME"])
    if not (home / "isolated-gate.marker").is_file() or (home / "state.db").exists():
        raise SystemExit("Use a fresh marked test profile with both Skills installed")
    probe = Path(__file__).with_name("host_delivery_probe.py")
    for case in ("available", "resume"):
        subprocess.run([sys.executable, "-B", str(probe), case], check=True)
        (home / "delivery-evidence.json").rename(home / f"{case}-evidence.json")
