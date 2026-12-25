"""Run local gates in a fresh copy; legacy test path literals must never target main."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
scratch = root / "data" / "runtime"
scratch.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="hermes-accept-", dir=scratch) as folder:
    work = Path(folder).resolve()
    for package in ("router", "orchestrator", "acceptance"):
        for file in (root / package).rglob("*.py"):
            target = work / file.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            if "tests" in file.parts:
                target.write_text(file.read_text(encoding="utf-8").replace(
                    "X:/hermes-router-orchestrator", work.as_posix()), encoding="utf-8")
            else:
                shutil.copyfile(file, target)
    for file in root.glob("*.py"):
        shutil.copyfile(file, work / file.name)
    env = dict(os.environ, HERMES_ROUTER_DB=str(work / "isolated.db"),
               TMP=folder, TEMP=folder, TMPDIR=folder, PYTHONPATH=str(work))
    tests = sys.argv[1:] or ["orchestrator/tests", "router/tests"]
    args = [sys.executable, "-m", "pytest", "-ra", "-q", "--tb=short", *tests]
    print(work, args, flush=True)
    sys.exit(subprocess.call(args, cwd=work, env=env))