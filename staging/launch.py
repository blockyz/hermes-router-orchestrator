"""Run with ordinary Python and an explicit installed Hermes agent-payload path."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
payload = Path(sys.argv[1]).resolve(strict=True)
python = Path(sys.executable).resolve()
root = Path(tempfile.mkdtemp(prefix="run-", dir=repo.parent)).resolve()
print(root, flush=True)
env = {
    k: os.environ[k]
    for k in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")
    if k in os.environ
}
for name, keys in [
    ("tmp", "TEMP TMP TMPDIR"),
    ("home", "HERMES_HOME"),
    ("profile", "HOME USERPROFILE APPDATA LOCALAPPDATA"),
    ("logs", "STAGE_LOGS"),
]:
    path = root / name
    path.mkdir()
    env.update(dict.fromkeys(keys.split(), str(path)))
env.update(
    PATH=str(python.parent) + os.pathsep + env["SYSTEMROOT"] + r"\System32",
    PYTHONPATH=os.pathsep.join(
        map(
            str,
            [
                repo / "staging/instrument",
                repo,
                payload / "hermes-agent",
                payload / "venv/Lib/site-packages",
            ],
        )
    ),
    PYTHONNOUSERSITE="1",
    PYTHONDONTWRITEBYTECODE="1",
    PYTHONUTF8="1",
    NO_PROXY="*",
    STAGE_ROOT=str(root),
)
raise SystemExit(subprocess.call([python, "-m", "staging.host"], cwd=root, env=env))
