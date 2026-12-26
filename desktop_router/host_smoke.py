"""Run with the Hermes interpreter -IB. Disposable home and controlled HTTP only."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def main(home):
    system = {
        k: os.environ[k] for k in ("WINDIR", "SYSTEMROOT", "PATH") if k in os.environ
    }
    os.environ.clear()
    os.environ.update(system)
    for key in (
        "HOME",
        "USERPROFILE",
        "HERMES_HOME",
        "APPDATA",
        "LOCALAPPDATA",
        "TEMP",
        "TMP",
        "TMPDIR",
    ):
        os.environ[key] = str(home)
    os.chdir(home)
    subprocess.run([sys.executable, "-IB", str(HERE / "install.py")], check=True)
    if len(sys.argv) == 2:
        # Optional matching bundled host source when the venv ships older APIs.
        sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from hermes_cli.plugins import (
        PluginContext,
        PluginManifest,
        get_plugin_manager,
        invoke_hook,
    )
    from hermes_constants import get_hermes_home
    from tools.calls import handle_function_call

    assert get_hermes_home().resolve() == home.resolve()
    name = "advanced-router-orc"
    folder = home / "plugins" / name
    spec = importlib.util.spec_from_file_location("proof", folder / "__init__.py")
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    native.register(
        PluginContext(
            PluginManifest(name=name, source="user", path=str(folder)),
            get_plugin_manager(),
        )
    )
    catalog = home / "skills/model-routing-policy/registry.json"
    catalog.parent.mkdir(exist_ok=True)
    rows = [
        {
            "model_id": m,
            "provider": p,
            "shared_quota_group": p,
            "verification_status": "verified",
            "capacity": {
                "observed_at": int(time.time()),
                "remaining": 10,
                "rpm": 10,
                "concurrency": 2,
                "source": "fixture",
            },
            "enabled": True,
            "managed_worker": True,
            "usage_mode": "active",
            "verified_method": mode,
            "verified_capability": "ROUTINE_CODING"
            if mode == "AGENTIC"
            else "ONE_SHOT_TEXT",
            "tool_calling": mode == "AGENTIC",
            "evidence_source": "offline proof",
        }
        for m, p, mode in [
            ("z", "koskon", "ONE_SHOT"),
            ("sealion coding", "sealion", "ONE_SHOT"),
            ("fixer", "wowrouter", "AGENTIC"),
        ]
    ]
    catalog.write_text(json.dumps({"models": rows}))
    config = {
        "model": {
            "default": "sealion coding",
            "provider": "cli-proxy",
            "base_url": native.BASE,
            "key_env": native.KEY,
        }
    }
    (home / "config.yaml").write_text(json.dumps(config))
    os.environ[native.KEY] = "fixture"
    root = home / "cache/scratch/router-smoke"
    root.mkdir(parents=True, exist_ok=True)
    path = root / "source.py"
    path.write_text("def inc(n): return n")
    workspace = {
        "root": str(root),
        "allowed": ["source.py"],
        "prohibited": "all other paths",
        "command": "python-cases",
        "function": "inc",
        "cases": [[1, 2]],
        "constraints": "pure integer function",
        "evidence": "changes and tests",
    }
    args = {
        "task": "repair and verify",
        "contract": {
            "tasks": [
                {"id": "fix", "objective": "increment", "workspace": workspace},
                {
                    "id": "report",
                    "objective": "confirm",
                    "expected": "ok",
                    "dependencies": ["fix"],
                },
            ],
            "recover": True,
        },
    }
    original = subprocess.run

    def isolated(cmd, **kwargs):
        assert Path(cmd[-1]) == folder / "worker.py"
        return original([*cmd[:-1], "-c", WIRE, cmd[-1]], **kwargs)

    with patch.object(subprocess, "run", isolated):
        for turn in ("plain", "explicit"):
            ids = {"session_id": "proof", "turn_id": turn}
            invoke_hook(
                "pre_llm_call",
                user_message=("/advanced-router-orc " if turn == "explicit" else "")
                + args["task"],
                **ids,
            )
            result = json.loads(
                handle_function_call(
                    native.TOOL,
                    args,
                    task_id=turn,
                    tool_call_id=turn,
                    enabled_tools=[native.TOOL],
                    enabled_toolsets=["advanced_router"],
                    **ids,
                )
            )
            if turn == "plain":
                assert (
                    "error" in result
                    and not (home / "advanced-router-runtime").exists()
                ), result
                continue
            assert result.get("parent_accepted"), result
            assert result["model_calls"] == 4 and result["fallbacks"] == 1
            assert (
                result["task_outputs"]["fix"]["attempts"][0]["tools"][0]["status"]
                == "completed"
            )
            assert (
                result["task_outputs"]["report"]["attempts"][-1]["role"]
                == "main_worker"
            )
            assert "n + 1" in path.read_text()
            print(
                "ordinary blocked; checked hybrid accepted; calls=4 fallback=1",
                result["settlement"],
            )


WIRE = r"""
import http.client, json, runpy, sys
from unittest.mock import Mock
class Wire:
    def request(self, method, path, body=None, headers=None):
        self.payload = json.loads(body) if body else None
    def getresponse(self):
        data = {"data":[{"id":m} for m in ("z","sealion coding","fixer")]}
        status = 200
        if self.payload:
            model = self.payload["model"]
            status = 402 if model == "z" else 200
            messages = self.payload["messages"]
            candidate = json.dumps({"source":"def inc(n): return n + 1"})
            msg = {"content":"ok"}
            if model == "fixer":
                if len(messages)==1:
                    msg = {"content":None,"tool_calls":[{"id":"one","type":"function","function":{"name":"check_fix","arguments":candidate}}]}
                elif json.loads(messages[-1]["content"])["passed"]:
                    msg = {"content":candidate}
            else:
                assert json.loads(messages[-1]["content"])["inputs"][0]["producer"] == "fix"
            data = {"choices":[{"message":msg,"finish_reason":"tool_calls" if "tool_calls" in msg else "stop"}]}
        return Mock(status=status, read=lambda n:json.dumps(data).encode(), getheaders=lambda:[])
    def close(self): pass
http.client.HTTPConnection = lambda *a, **k: Wire()
runpy.run_path(sys.argv[1],run_name="__main__")
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        before = Path.cwd()
        try:
            main(Path(tmp))
        finally:
            os.chdir(before)
