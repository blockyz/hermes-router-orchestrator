"""The documented default/session-Main exemption needs no legacy Router DB."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("tool,args", [
    ("delegate_task", {"tasks": [{"goal": "review only"}]}),
    ("ask_model_once", {"task": "bounded question"}),
])
def test_default_main_exemption_before_missing_database(tmp_path, tool, args):
    script = Path(__file__).resolve().parents[1] / "hooks/pre_tool_call_enforce.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script)],
        input=json.dumps({"tool_name": tool, "tool_input": args}),
        capture_output=True, text=True, check=True,
        env=dict(os.environ, HERMES_ROUTER_DB=str(tmp_path / "absent.db")),
    )
    assert not result.stdout.strip(), result.stdout


def test_explicit_route_still_blocks_without_database(tmp_path):
    script = Path(__file__).resolve().parents[1] / "hooks/pre_tool_call_enforce.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script)],
        input=json.dumps({"tool_name": "delegate_task", "tool_input": {
            "tasks": [{"goal": "review", "option": "unapproved"}]}}),
        capture_output=True, text=True, check=True,
        env=dict(os.environ, HERMES_ROUTER_DB=str(tmp_path / "absent.db")),
    )
    assert json.loads(result.stdout)["action"] == "block"
