import json
import os
import time
from pathlib import Path
from unittest.mock import Mock

import pytest

from desktop_router import SCHEMA
from desktop_router.worker import execute
from orchestrator.cliproxy_adapter import HttpResponse
from router import registry

BAD = "def inclusive(n):\n    return list(range(1, n))\n"
FIX = BAD.replace("1, n", "1, n + 1")


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    root = tmp_path / "cache/scratch/router-unit"
    root.mkdir(parents=True)
    source = root / "source.py"
    source.write_text(BAD)
    catalog = tmp_path / "registry.json"
    row = {
        "model_id": "sealion coding",
        "provider": "sealion",
        "usage_mode": "agentic",
        "verification_status": "verified",
        "capacity": {
            "observed_at": int(time.time()),
            "remaining": 10,
            "rpm": 10,
            "concurrency": 2,
            "source": "fixture",
        },
        "enabled": True,
        "evidence_source": "fixture",
        "agentic": True,
        "shared_quota_group": "sealion",
    }
    catalog.write_text(json.dumps({"models": [row]}))
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    monkeypatch.setattr(registry, "ROUTER_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(registry, "REGISTRY_PATH", str(catalog))
    wire = Mock()
    contract = {
        "root": str(root),
        "allowed": ["source.py"],
        "prohibited": "all other paths",
        "command": "python-cases",
        "function": "inclusive",
        "cases": [[0, []], [1, [1]], [4, [1, 2, 3, 4]]],
        "constraints": "pure integer function",
        "evidence": "changes and tests",
    }

    def run(content=FIX):
        wire.post.return_value = HttpResponse(
            200,
            {},
            json.dumps(
                {
                    "choices": [
                        {
                            "message": {"content": json.dumps({"source": content})},
                            "finish_reason": "stop",
                        }
                    ]
                }
            ).encode(),
        )
        return execute(
            {"task": "workspace-v1: include endpoint", "contract": contract},
            tmp_path,
            catalog,
            cfg,
            {"sealion coding"},
            wire,
        )

    return run, contract, source, wire


def test_workspace(job):
    run, _contract, source, wire = job
    out = run()
    assert out["status"] == "SUCCEEDED", out
    assert out["output"]["acceptance_outcome"] == "passed"
    assert out["workspace"]["exit"] == 0 and out["workspace"]["passed"] == 3
    assert source.read_text() == FIX
    assert (
        BAD.strip() in json.loads(wire.post.call_args.args[2])["messages"][0]["content"]
    )
    assert "root" in str(SCHEMA["parameters"])
    assert (
        "python-cases"
        in (
            Path(__file__).parents[1] / "skills/advanced-router-orc/SKILL.md"
        ).read_text()
    )


@pytest.mark.parametrize(
    "key,value",
    [
        ("allowed", ["../source.py"]),
        ("allowed", ["C:/source.py"]),
        ("allowed", ["source.py:stream"]),
        ("allowed", ["source.py", "other.py"]),
        ("command", "python-cases && other"),
        ("prohibited", ""),
        ("expected", "fake"),
        ("cases", []),
        ("cases", [[False, []]]),
        ("root", "../router-unit"),
    ],
)
def test_deny(job, key, value):
    run, contract, source, wire = job
    contract[key] = value
    with pytest.raises(ValueError):
        run()
    wire.post.assert_not_called()
    assert source.read_text() == BAD


def test_link(job):
    run, _, source, wire = job
    os.link(source, source.parent.parent / "outside.py")
    with pytest.raises(ValueError):
        run()
    wire.post.assert_not_called()


@pytest.mark.parametrize(
    "candidate",
    [
        BAD,
        "Success!",
        "import os\n" + FIX,
        FIX.replace("n + 1", "n + 2"),
        'def inclusive(n): return open("file")',
    ],
)
def test_no_false_success(job, candidate):
    run, _, source, _wire = job
    out = run(candidate)
    assert out["output"]["acceptance_outcome"] == "rejected"
    assert source.read_text() == BAD
    if "n + 2" in candidate:
        assert out["workspace"]["exit"] != 0 and out["workspace"]["exit"] is not None


def test_add_suite(job):
    run, spec, source, _wire = job
    spec["allowed"].append("tests.json")
    out = run()
    assert out["workspace"]["changed"] == spec["allowed"]
    assert json.loads(source.with_name("tests.json").read_text()) == spec["cases"]


def test_cached_schema(job):
    run, spec, source, _wire = job
    encoded = "workspace-v1:" + json.dumps(spec)
    spec.clear()
    spec["expected"] = encoded
    assert run()["status"] == "SUCCEEDED"
    assert source.read_text() == FIX
