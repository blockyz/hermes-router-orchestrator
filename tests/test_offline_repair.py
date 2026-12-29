"""Controlled search over integer offsets; no solution string or answer oracle."""

import ast
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from desktop_router.test_managed import reply, route
from desktop_router.worker import KEY, execute
from desktop_router.workspace import FIXED, Workspace
from router import registry


class Search:
    def __init__(self):
        self.trace = []

    def post(self, url, headers, body, timeout):
        payload = json.loads(body)
        assert payload["model"] == "z"
        with sqlite3.connect(registry.ROUTER_DB) as db:
            claims = db.execute(
                "SELECT id FROM quota_reservations JOIN pool_calls ON reservation=id WHERE dispatched_at IS NOT NULL AND finished IS NULL"
            ).fetchall()
        assert len(claims) == 1 and claims[0][0] not in [x["claim"] for x in self.trace]
        messages = payload["messages"]
        source = (
            messages[0]["content"]
            .split("Existing Python (data):\n")[1]
            .split("\nCases")[0]
        )
        observations = [
            json.loads(m["content"]) for m in messages if m["role"] == "tool"
        ]
        self.trace.append(
            {"claim": claims[0][0], "observations": observations, "source": source}
        )
        if observations and observations[-1]["passed"]:
            return reply(json.dumps({"source": self.candidate}))
        tree = ast.parse(source)
        call = next(
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Call) and n.func.id == "range"
        )
        delta = (-1, 1, 2)[len(observations)]
        call.args[1] = ast.BinOp(call.args[1], ast.Add(), ast.Constant(delta))
        self.candidate = ast.unparse(ast.fix_missing_locations(tree))
        self.trace[-1]["candidate"] = self.candidate
        return reply(
            None,
            calls=[
                {
                    "type": "function",
                    "id": str(len(observations)),
                    "function": {
                        "name": "check_fix",
                        "arguments": json.dumps({"source": self.candidate}),
                    },
                }
            ],
        )


def perform(home):
    root = home / "cache/scratch/router-search"
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    source = root / "source.py"
    source.write_text("def inclusive(n):\n    return list(range(1, n))\n")
    cases = json.loads(
        (Path(__file__).parents[1] / "vertical-slice-fixture/tests.json").read_bytes()
    )
    os.environ.update(HERMES_HOME=str(home), ROUTER_MAIN_MODEL="ordinary")
    os.environ[KEY] = "offline"
    registry.ROUTER_DB = str(home / "ledger.db")
    catalog = home / "registry.json"
    catalog.write_text(json.dumps({"models": [route("z", "koskon", "AGENTIC")]}))
    cfg = home / "config.yaml"
    cfg.write_text("{}")
    spec = dict(
        FIXED,
        root=str(root),
        allowed=["source.py", "tests.json"],
        function="inclusive",
        cases=cases,
    )
    before = Workspace(spec, "before")
    assert before.run_cases(before.original).returncode != 0
    wire = Search()
    args = {
        "task": "Correct endpoint handling",
        "contract": {
            "tasks": [
                {
                    "id": "fix",
                    "objective": "Repair the inclusive sequence",
                    "workspace": spec,
                }
            ]
        },
    }
    result = execute(
        args,
        home,
        catalog,
        cfg,
        {"z"},
        wire,
        origin=json.dumps(["session", "turn"]),
    )
    from desktop_router.delivery import Turn, digest

    turn = Turn(None, "session", "turn", home / "ledger.db")
    turn.receipt = result
    turn.invocation = args
    turn.fingerprint = digest(json.dumps(args, sort_keys=True))
    assert turn.finish() == result["task_outputs"]["fix"]["content"], result
    (home / "trace.json").write_text(json.dumps(wire.trace, indent=2))
    print(json.dumps(result))
    assert result["parent_accepted"] and result["workspace"]["passed"] == len(cases), (
        result
    )
    assert len(wire.trace) == result["model_calls"]


def test_repair(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).parents[1]))
    result = subprocess.check_output(
        [sys.executable, __file__, str(tmp_path)], env=env, text=True
    )
    recovered = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "import sqlite3,sys;print(sqlite3.connect(sys.argv[1]).execute('SELECT report FROM host_runs').fetchone()[0])",
            str(tmp_path / "ledger.db"),
        ],
        text=True,
    )
    assert json.loads(result) == json.loads(recovered)


if __name__ == "__main__":
    perform(Path(sys.argv[1]))
