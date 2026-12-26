"""Install into a fresh disposable profile and exercise the installed Host offline."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    scratch = root / "data/verification"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        home = Path(tmp)
        (home / "isolated-gate.marker").touch()
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {"SYSTEMROOT", "WINDIR", "PATH", "COMSPEC", "PATHEXT", "PYTHONPATH"}
        }
        env["PYTHONUTF8"] = "1"
        for key in (
            "HERMES_HOME",
            "HOME",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "TEMP",
            "TMP",
        ):
            env[key] = tmp
        if len(sys.argv) == 2:
            env["PYTHONPATH"] = os.pathsep.join(
                filter(None, [str(Path(sys.argv[1]).resolve()), env.get("PYTHONPATH")])
            )
        for script in (
            root / "desktop_router/install.py",
            root / "scripts/host_delivery_probe.py",
        ):
            subprocess.run(
                [sys.executable, "-B", str(script)], env=env, check=True, cwd=root
            )