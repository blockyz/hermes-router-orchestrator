import json
import os
import time
from unittest.mock import Mock

import pytest

from desktop_router.worker import execute
from orchestrator.cliproxy_adapter import HttpResponse
from router import registry


def route(name, provider, mode="ONE_SHOT"):
    return {
        "provider": provider,
        "model_id": name,
        "usage_mode": "active",
        "verification_status": "verified",
        "capacity": {
            "observed_at": int(time.time()),
            "remaining": 10,
            "rpm": 10,
            "concurrency": 2,
            "source": "fixture",
        },
        "shared_quota_group": provider,
        "managed_worker": True,
        "enabled": True,
        "verified_method": mode,
        "verified_capability": "ROUTINE_CODING"
        if mode == "AGENTIC"
        else "ONE_SHOT_TEXT",
        "evidence_source": "controlled fixture",
        "tool_calling": mode == "AGENTIC",
        # Synthetic reviewed support for the contained fixture's exact tools;
        # this is not inferred from mode or projected as production capability.
        "requirement_evidence": {
            "source": "controlled synthetic named-tool fixture",
            "state": "VERIFIED",
            "valid_until": int(time.time()) + 300,
            "tools": ["check_fix", "check_fix_0", "check_fix_1"]
            if mode == "AGENTIC" else [],
        },
    }


def reply(text="ok", code=200, usage=None, calls=None):
    message = {"content": text}
    if calls:
        message["tool_calls"] = calls
    return HttpResponse(
        code,
        {},
        json.dumps(
            {
                "usage": usage,
                "choices": [
                    {
                        "message": message,
                        "finish_reason": "tool_calls" if calls else "stop",
                    }
                ],
            }
        ).encode(),
    )


def child(name="build", **kw):
    return {"id": name, "objective": "transform " + name, "expected": "ok", **kw}


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("ROUTER_MAIN_MODEL", "sealion coding")
    monkeypatch.setenv("ROUTER_ALLOW_MAIN", "1")
    catalog = tmp_path / "registry.json"
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    monkeypatch.setattr(registry, "ROUTER_DB", str(tmp_path / "ledger.db"))
    monkeypatch.setattr(registry, "REGISTRY_PATH", str(catalog))
    rows = [
        route("z", "koskon"),
        route("a", "wowrouter"),
        route("sealion coding", "sealion"),
    ]
    wire = Mock()
    wire.post.return_value = reply()

    def run(*tasks, **options):
        catalog.write_text(json.dumps({"models": rows}))
        return execute(
            {"task": "release", "contract": {"tasks": list(tasks), **options}},
            tmp_path,
            catalog,
            cfg,
            {r["model_id"] for r in rows},
            wire,
        )

    return run, rows, wire


def test_join_uses_exact_children_whitespace_policy(job):
    run, _rows, wire = job
    wire.post.side_effect = [reply('\n\nALPHA'), reply('\n\nBETA')]
    report = run(child('a', expected='ALPHA'), child('b', expected='BETA'),
                 joined='ALPHA\nBETA')
    assert report['parent_accepted']
    assert report['joined_output'] == chr(10).join(['ALPHA', 'BETA'])
    assert report['task_outputs']['a']['content'] == chr(10) * 2 + 'ALPHA'
    import sqlite3
    from pathlib import Path

    from desktop_router.delivery import validate
    with sqlite3.connect(registry.ROUTER_DB) as db:
        fingerprint = db.execute('SELECT fingerprint FROM host_runs').fetchone()[0]
    assert validate(Path(registry.ROUTER_DB), report['run_id'], fingerprint, report) == 'ALPHA' + chr(10) + 'BETA'
    from copy import deepcopy

    from desktop_router.delivery import UNKNOWN
    args = {'task': 'release', 'contract': {'tasks': [child('a', expected='ALPHA'),
            child('b', expected='BETA')], 'joined': 'ALPHA\nBETA'}}
    assert validate(Path(registry.ROUTER_DB), report['run_id'], fingerprint, report, args) == 'ALPHA\nBETA'
    wrong_args = deepcopy(args)
    wrong_args['contract']['joined'] = 'BETA\nALPHA'
    assert validate(Path(registry.ROUTER_DB), report['run_id'], fingerprint, report, wrong_args) == UNKNOWN
    for mutation in ({'joined_parts': [['b', 'BETA'], ['a', 'ALPHA']], 'joined_output': 'BETA\nALPHA'},
                     {'joined_output': None}, {'joined_output': '\n\nALPHA\nBETA',
                     'joined_parts': [['a', '\n\nALPHA'], ['b', 'BETA']]}):
        corrupt = deepcopy(report)
        corrupt.update(mutation)
        with sqlite3.connect(registry.ROUTER_DB) as db:
            db.execute('UPDATE host_runs SET report=?', (json.dumps(corrupt),))
        assert validate(Path(registry.ROUTER_DB), report['run_id'], fingerprint, corrupt, args) == UNKNOWN
    for replacement in (None, [['a', 'ALPHA'], ['a', 'BETA']],
                        [['a', 'ALTERED'], ['b', 'BETA']]):
        corrupt = deepcopy(report)
        corrupt['joined_parts'] = replacement
        with sqlite3.connect(registry.ROUTER_DB) as db:
            db.execute('UPDATE host_runs SET report=?', (json.dumps(corrupt),))
        assert validate(Path(registry.ROUTER_DB), report['run_id'], fingerprint, corrupt) == UNKNOWN


def test_capacity_released_between_admission_checks_is_retried(job, monkeypatch):
    from orchestrator.operational_slice import Scheduler

    run, rows, wire = job
    rows[:] = [rows[-1]]
    original = Scheduler._pool_open
    checks = []

    def released(self, conn, pool, now):
        checks.append(pool)
        return False if len(checks) == 1 else original(self, conn, pool, now)

    monkeypatch.setattr(Scheduler, '_pool_open', released)
    result = run(child(), recover=True, wait=True)
    assert result['parent_accepted'], result
    assert wire.post.call_count == 1


def test_post_context_failure_stays_unknown(job, monkeypatch):
    import sqlite3

    from desktop_router import worker
    run, _rows, wire = job

    def uncertain(*args):
        with sqlite3.connect(registry.ROUTER_DB) as db:
            db.execute("UPDATE host_runs SET context='{}'")
        raise ValueError('after dispatch boundary')

    monkeypatch.setattr(worker, '_execute', uncertain)
    with pytest.raises(ValueError):
        run(child())
    with sqlite3.connect(registry.ROUTER_DB) as db:
        assert db.execute('SELECT report FROM host_runs').fetchone()[0] is None
    wire.post.assert_not_called()


def test_invalid_plan_is_durably_rejected_before_dispatch(job):
    import sqlite3

    from router import registry
    run, _rows, wire = job
    with pytest.raises(ValueError):
        run(child(workspace={'project': 'absent'}))
    with sqlite3.connect(registry.ROUTER_DB) as db:
        report = json.loads(db.execute('SELECT report FROM host_runs').fetchone()[0])
    assert report['status'] == 'BLOCKED'
    assert report['model_calls'] == 0
    wire.post.assert_not_called()


@pytest.mark.parametrize("failures", range(4))
def test_recovery_chain(job, failures):
    run, _, wire = job
    wire.post.side_effect = [reply(code=429)] * failures + [reply()]
    result = run(child(), recover=True)
    attempts = result["task_outputs"]["build"]["attempts"]
    names = ["z", "a", "sealion coding"][: failures + 1]
    assert [a["selected_model"] for a in attempts] == names
    assert all(a["task_id"] == "build" and a["grant_consumed"] for a in attempts)
    assert all(
        json.loads(c.args[2])["messages"]
        == [{"role": "user", "content": "transform build"}]
        for c in wire.post.call_args_list
    )
    assert (attempts[-1]["role"] == "main_worker") == (failures >= 2)
    assert (result["status"] == "SUCCEEDED") == (failures < 3)
    assert result["model_calls"] == len(names) == len(result["settlement"])
    assert result["fallbacks"] == len(names) - 1
    assert attempts[0]["routing"]["upstream_quota"] == "UNKNOWN"


@pytest.mark.parametrize("parallel", [True, False])
def test_fan_in(job, parallel):
    from threading import Barrier

    run, _, wire = job
    gate = Barrier(2, timeout=3)

    def respond(url, headers, body, timeout):
        messages = json.loads(body)["messages"]
        if len(messages) == 1:
            if parallel:
                gate.wait()
            return reply(
                usage={"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3}
            )
        inputs = json.loads(messages[-1]["content"])["inputs"]
        assert {i["producer"]: i["content"] for i in inputs} == {"x": "ok", "y": "ok"}
        return reply("done")

    wire.post.side_effect = respond
    result = run(
        child("x"),
        child("y"),
        child("report", dependencies=["x", "y"], expected="done"),
        parallel=parallel,
        joined="ok\nok\ndone",
    )
    assert result["status"] == "SUCCEEDED", result["task_outputs"]
    assert result["parent_accepted"] and result["model_calls"] == 3
    assert result["usage"] == {
        "accounting": "UNKNOWN",
        "known_tokens": 6,
        "total_tokens": None,
    }
    assert result["parallel_width"] == (2 if parallel else 1)


def test_parent_oracle(job):
    run, _, _ = job
    result = run(child(), joined="different")
    assert result["status"] == "FAILED" and not result["parent_accepted"]
    assert result["artifacts"]["build"]["content"] == "ok"


@pytest.mark.parametrize(
    "case", ["shared", "reserved", "disabled", "mode", "ambiguous", "no_recovery"]
)
def test_protected_main(job, case):
    run, rows, wire = job
    rows.pop(1)
    if case == "shared":
        rows[0] = route("other", "sealion")
    if case == "reserved":
        rows[-1]["reserved"] = True
    if case == "disabled":
        rows[-1]["enabled"] = False
    if case == "mode":
        rows[-1] = route("sealion coding", "sealion", "AGENTIC")
    wire.post.side_effect = [TimeoutError() if case == "ambiguous" else reply(code=402), reply()]
    result = run(child(), recover=case != "no_recovery")
    assert result["status"] == "FAILED" and result["model_calls"] == 1
    assert result["settlement"][0][0] == (
        "UNKNOWN_OUTCOME" if case == "ambiguous" else "RELEASED"
    )


def test_feedback_and_summary(job, tmp_path):
    from desktop_router.test_workspace import BAD, FIX

    run, rows, wire = job
    rows[0] = route("z", "koskon", "AGENTIC")
    root = tmp_path / "cache/scratch/router-fix"
    root.mkdir(parents=True)
    source = root / "source.py"
    source.write_text(BAD)
    spec = {
        "root": str(root),
        "allowed": ["source.py", "tests.json"],
        "prohibited": "all other paths",
        "command": "python-cases",
        "function": "inclusive",
        "cases": [[1, [1]], [2, [1, 2]]],
        "constraints": "pure integer function",
        "evidence": "changes and tests",
    }

    def respond(url, headers, body, timeout):
        payload = json.loads(body)
        messages = payload["messages"]
        if payload["model"] == "a":
            assert (
                FIX
                in json.loads(
                    json.loads(messages[-1]["content"])["inputs"][0]["content"]
                )["source"]
            )
            return reply("verified")
        observations = [
            json.loads(m["content"]) for m in messages if m["role"] == "tool"
        ]
        if observations and observations[-1]["passed"]:
            return reply(json.dumps({"source": FIX}))
        assert source.read_text() == BAD
        code = FIX if observations else FIX.replace("n + 1", "n + 2")
        return reply(
            None,
            calls=[
                {
                    "type": "function",
                    "id": str(len(observations)),
                    "function": {
                        "name": "check_fix",
                        "arguments": json.dumps({"source": code}),
                    },
                }
            ],
        )

    wire.post.side_effect = respond
    result = run(
        {"id": "fix", "objective": "repair inclusive", "workspace": spec},
        child("summary", dependencies=["fix"], expected="verified"),
    )
    assert result["status"] == "SUCCEEDED", result["task_outputs"]
    assert source.read_text() == FIX and result["workspace"]["passed"] == 2
    assert result["model_calls"] == 4 and result["fallbacks"] == 0
    assert [a["kind"] for a in result["task_outputs"]["fix"]["attempts"]] == [
        "initial",
        "continuation",
        "continuation",
    ]
    assert result["task_outputs"]["summary"]["execution_mode"] == "ONE_SHOT"


def test_installed_handler(tmp_path, monkeypatch):
    import importlib.util
    import subprocess
    import sys
    from pathlib import Path

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    install = Path(__file__).with_name("install.py")
    subprocess.run([sys.executable, "-IB", str(install)], check=True)
    plugin = tmp_path / "plugins/advanced-router-orc"
    spec = importlib.util.spec_from_file_location(
        "installed_router", plugin / "__init__.py"
    )
    native = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, native)
    spec.loader.exec_module(native)
    ctx = Mock()
    native.register(ctx)
    tool = ctx.register_tool.call_args.kwargs
    assert "tasks" in str(tool["schema"])
    hooks = {call.args[0]: call.args[1] for call in ctx.register_hook.call_args_list}
    ids = {"session_id": "s", "turn_id": "t", "tool_call_id": "c"}
    args = {
        "task": "convert and check",
        "contract": {
            "tasks": [child(), child("review", dependencies=["build"])],
            "recover": True,
        },
    }
    hooks["pre_llm_call"]("/advanced-router-orc --allow-main convert and check", **ids)
    assert hooks["pre_tool_call"](tool["name"], args, **ids) is None
    config = Mock()
    config.load_config.return_value = {
        "model": {
            "default": "sealion coding",
            "provider": "cli-proxy",
            "base_url": native.BASE,
            "key_env": native.KEY,
        }
    }
    config.get_env_value.return_value = "fixture"
    for key, module in {
        "hermes_cli.config": config,
        "approval.context": Mock(current_tool_call_id=lambda: "c"),
        "hermes_constants": Mock(get_hermes_home=lambda: tmp_path),
    }.items():
        monkeypatch.setitem(sys.modules, key, module)
    catalog = tmp_path / "skills/model-routing-policy/registry.json"
    catalog.parent.mkdir()
    catalog.write_text(
        json.dumps(
            {"models": [route("z", "koskon"), route("sealion coding", "sealion")]}
        )
    )
    (tmp_path / "config.yaml").write_text("{}")
    # Only the installed process's HTTP connection is replaced, never its policy or runtime.
    original = subprocess.run

    def isolated(cmd, **kwargs):
        bootstrap = """
import http.client, json, runpy, sys
from unittest.mock import Mock
class Wire:
    def request(self, method, path, body=None, headers=None):
        self.method = method
        self.body = body
    def getresponse(self):
        data = {'data':[{'id':'z'},{'id':'sealion coding'}]}
        status = 200
        if self.method == 'POST':
            status = 402 if json.loads(self.body)['model'] == 'z' else 200
            data = {'choices':[{'message':{'content':'ok'},'finish_reason':'stop'}]}
        return Mock(status=status, read=lambda n:json.dumps(data).encode(), getheaders=lambda:[])
    def close(self): pass
http.client.HTTPConnection = lambda *a, **k: Wire()
runpy.run_path(sys.argv[1],run_name='__main__')
"""
        return original([*cmd[:-1], "-c", bootstrap, cmd[-1]], **kwargs)

    monkeypatch.setattr(subprocess, "run", isolated)
    result = json.loads(tool["handler"](args, session_id="s"))
    assert result["status"] == "SUCCEEDED", result
    assert result["task_outputs"]["review"]["attempts"][-1]["role"] == "main_worker"
    assert "error" in json.loads(tool["handler"](args, session_id="s"))


def test_timeout_after_tool(job, tmp_path):
    from desktop_router.test_workspace import BAD, FIX

    run, rows, wire = job
    rows[:] = [
        route("z", "koskon", "AGENTIC"),
        route("sealion coding", "sealion", "AGENTIC"),
    ]
    root = tmp_path / "cache/scratch/router-timeout"
    root.mkdir(parents=True)
    path = root / "source.py"
    path.write_text(BAD)
    spec = {
        "root": str(root),
        "allowed": ["source.py"],
        "prohibited": "all other paths",
        "command": "python-cases",
        "function": "inclusive",
        "cases": [[1, [1]]],
        "constraints": "pure integer function",
        "evidence": "changes and tests",
    }
    wire.post.side_effect = [
        reply(
            None,
            calls=[
                {
                    "type": "function",
                    "id": "first",
                    "function": {
                        "name": "check_fix",
                        "arguments": json.dumps({"source": FIX}),
                    },
                }
            ],
        ),
        TimeoutError(),
    ]
    result = run({"id": "fix", "objective": "fix", "workspace": spec}, recover=True)
    assert result["model_calls"] == 2 and result["fallbacks"] == 0
    assert not result["parent_accepted"] and path.read_text() == BAD
    attempts = result["task_outputs"]["fix"]["attempts"]
    assert attempts[-1]["transport"] == "timeout"
    assert attempts[-1]["settlement"] == "UNKNOWN_OUTCOME"


def test_required_rejection(job):
    run, _, wire = job
    result = run(
        child("a"),
        child("b", expected="wrong", dependencies=["a"]),
        child("c", dependencies=["b"]),
    )
    assert not result["parent_accepted"] and wire.post.call_count == 2
    assert result["task_outputs"]["c"]["status"] == "blocked"
    assert list(result["artifacts"]) == ["a"]


def test_inventory_property():
    from hypothesis import given
    from hypothesis import strategies as st

    @given(st.booleans(), st.booleans(), st.booleans(), st.booleans())
    def check(enabled, reserved, removed, verified):
        row = route("candidate", "sealion")
        row.update(
            enabled=enabled,
            reserved=reserved,
            removed=removed,
            verification_status="verified" if verified else "unknown",
        )
        assert bool(registry.managed_evidence(row)) == (
            enabled and verified and not removed and not reserved
        )

    check()


def test_no_main_permission(job):
    run, rows, wire = job
    rows[-1]["reserved"] = True
    wire.post.side_effect = [reply(code=402), reply(code=402)]
    result = run(child(), recover=True)
    assert result["main_eligibility"] == "reserved"
    assert not result["parent_accepted"] and result["model_calls"] == 2


def test_restricted_inventory(job):
    run, _, wire = job
    result = run(child(), providers=["wowrouter"])
    assert result["task_outputs"]["build"]["selected_model"] == "a"
    wire.post.assert_called_once()


def test_no_unnecessary_second_quota_failure(job):
    run, _, wire = job
    wire.post.side_effect = [reply(code=402), reply(), reply()]
    result = run(child("first"), child("second", dependencies=["first"]), recover=True)
    assert result["parent_accepted"]
    assert [json.loads(c.args[2])["model"] for c in wire.post.call_args_list] == [
        "z",
        "a",
        "a",
    ]


def test_invalid_graph_no_grant(job):
    import sqlite3
    from pathlib import Path

    run, _, wire = job
    with pytest.raises(ValueError):
        run(child("cycle", dependencies=["cycle"]))
    wire.post.assert_not_called()
    if Path(registry.ROUTER_DB).exists():
        with sqlite3.connect(registry.ROUTER_DB) as conn:
            assert not conn.execute("SELECT 1 FROM grants").fetchall()


def test_method_alone_does_not_verify_capability(job):
    run, rows, wire = job
    for row in rows:
        row.pop("verified_capability", None)
    result = run(child(), recover=True)
    assert result["status"] == "BLOCKED"
    wire.post.assert_not_called()


@pytest.mark.parametrize(
    "text,accepted", [('a,"b,c"', True), ("a,b,c", False), ('a,"b,c"\nextra', False)]
)
def test_csv(job, text, accepted):
    run, _, wire = job
    wire.post.return_value = reply(text)
    result = run(
        {
            "id": "csv",
            "objective": 'Convert {"x":"a","y":"b,c"} to CSV',
            "csv_row": ["a", "b,c"],
        }
    )
    assert result["parent_accepted"] is accepted
    assert result["model_calls"] == 1
    assert result["task_outputs"]["csv"]["execution_mode"] == "ONE_SHOT"


def test_main_worker_incompatible_tools(job, tmp_path):
    from desktop_router.test_workspace import BAD

    run, rows, wire = job
    rows[:] = [
        route("z", "koskon", "AGENTIC"),
        route("sealion coding", "sealion", "AGENTIC"),
    ]
    rows[-1]["tool_calling"] = False
    root = tmp_path / "cache/scratch/router-block"
    root.mkdir(parents=True)
    (root / "source.py").write_text(BAD)
    spec = {
        "root": str(root),
        "allowed": ["source.py"],
        "prohibited": "all other paths",
        "command": "python-cases",
        "function": "inclusive",
        "cases": [[1, [1]]],
        "constraints": "pure integer function",
        "evidence": "changes and tests",
    }
    wire.post.return_value = reply(code=402)
    result = run({"id": "fix", "objective": "fix", "workspace": spec}, recover=True)
    assert not result["parent_accepted"] and result["model_calls"] == 1
    rejected = result["task_outputs"]["fix"]["recovery_routing"]["rejected"]
    assert any(
        r["model_id"] == "sealion coding" and "unverified_tool_route" in r["reasons"]
        for r in rejected
    )


def test_inventory_with_shared_credential_across_bindings(job):
    run, rows, wire = job
    rows.pop(1)
    for row in rows:
        row["shared_quota_group"] = "common"
    wire.post.side_effect = [reply(code=429), reply()]
    result = run(child(), recover=True)
    assert result["model_calls"] == 1 and not result["parent_accepted"]
    assert result["task_outputs"]["build"]["attempts"][0]["quota_identity"] == "common"


def test_main_grant_not_issued_without_consent(job):
    import sqlite3

    run, _, _ = job
    result = run(child())
    with sqlite3.connect(registry.ROUTER_DB) as conn:
        assert not conn.execute(
            "SELECT grant_id FROM grants WHERE run_id=? AND model_id=?",
            (result["run_id"], "sealion coding"),
        ).fetchall()


def test_graph_beyond_eight_children(job):
    run, _rows, wire = job
    tasks = [child(f'step{i}', dependencies=[f'step{i-1}'] if i else []) for i in range(9)]
    result = run(*tasks)
    assert result['parent_accepted'], result
    assert wire.post.call_count == 9
    assert list(result['task_outputs']) == [task['id'] for task in tasks]