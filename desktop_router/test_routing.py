import sqlite3
from contextlib import closing

import pytest

from desktop_router.test_managed import child, job, reply, route  # noqa: F401
from router import registry


@pytest.mark.parametrize("status", [500, 503])
def test_server_recovery(job, status, monkeypatch):  # noqa: F811
    run, rows, wire = job
    monkeypatch.setenv("ROUTER_MAIN_MODEL", "chosen")
    rows[-1]["model_id"] = "chosen"
    wire.post.side_effect = [reply(code=status), reply(code=503), reply()]
    result = run(child(), recover=True)
    attempts = result["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "a", "chosen"]
    assert attempts[-1]["role"] == "main_worker" and result["parent_accepted"]
    assert all(a["settlement"] == "CONSUMED" for a in attempts)
    assert attempts[0]["failure_category"] == "provider_server_error"
    from pathlib import Path

    from desktop_router.delivery import validate
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        fingerprint = db.execute("SELECT fingerprint FROM host_runs").fetchone()[0]
    assert "ok" in validate(Path(registry.ROUTER_DB), result["run_id"], fingerprint, result)
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT status FROM managed_receipts ORDER BY rowid").fetchall() == [(status,), (503,), (200,)]


@pytest.mark.parametrize("codes,models", [([503, 200], ["z", "z"]),
                                          ([500, 503, 200], ["z", "z", "a"])])
def test_native_retry_before_fallback(job, monkeypatch, codes, models):  # noqa: F811
    run, _, wire = job
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"500":[0.01],"503":[0.01]}')
    wire.post.side_effect = [reply(code=code) for code in codes]
    result = run(child(), recover=True)
    attempts = result["task_outputs"]["build"]["attempts"]
    assert result["parent_accepted"] and result["retries"] == 1
    assert [a["selected_model"] for a in attempts] == models
    assert [a["kind"] for a in attempts] == ["initial", "retry", "fallback"][:len(codes)]
    assert len({a["reservation_id"] for a in attempts}) == len(codes)
    assert all(a["settlement"] == "CONSUMED" and a["grant_consumed"] for a in attempts)
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        assert db.execute("SELECT status FROM managed_receipts ORDER BY rowid").fetchall() == [(c,) for c in codes]


def test_native_retry_no_replay_on_timeout(job, monkeypatch):  # noqa: F811
    run, _, wire = job
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.01]}')
    wire.post.side_effect = [reply(code=503), TimeoutError(), reply()]
    result = run(child(), recover=True)
    assert not result["parent_accepted"] and wire.post.call_count == 2
    assert result["retries"] == 1 and result["fallbacks"] == 0
    assert result["task_outputs"]["build"]["attempts"][-1]["settlement"] == "UNKNOWN_OUTCOME"


def test_single_request_specialist_failover(job):  # noqa: F811
    import json
    run, _, wire = job
    wire.post.side_effect = [reply(code=503), reply()]
    result = run(child(), recover=True)
    assert result['parent_accepted'] and result['fallbacks'] == 1
    assert wire.post.call_count == result['model_calls'] == 2
    with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
        [(run_id, task, history)] = db.execute('SELECT run,task,attempts FROM task_history')
        assert (run_id, task) == (result['run_id'], 'build')
        first, second = json.loads(history)
        assert [first['selected_model'], second['selected_model']] == ['z', 'a']
        assert second['role'] == 'specialist' and second['kind'] == 'fallback'
        assert first['quota_identity'] != second['quota_identity']
        assert first['reservation_id'] != second['reservation_id']
        assert first['token_usage'] is None
        assert db.execute('SELECT model_id,status FROM quota_reservations WHERE run_id=? ORDER BY rowid',
                          (run_id,)).fetchall() == [('z', 'CONSUMED'), ('a', 'CONSUMED')]
        assert db.execute('SELECT status FROM managed_receipts ORDER BY rowid').fetchall() == [(503,), (200,)]


def test_native_retry_two_mixed_failures(job, monkeypatch):  # noqa: F811
    run, _, wire = job
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"500":[0.01,0.01],"503":[0.01,0.01]}')
    wire.post.side_effect = [reply(code=500), reply(code=503), reply(code=500), reply()]
    result = run(child(), recover=True)
    attempts = result["task_outputs"]["build"]["attempts"]
    assert result["parent_accepted"] and result["retries"] == 2
    assert [a["selected_model"] for a in attempts] == ["z", "z", "z", "a"]
    assert len({a["reservation_id"] for a in attempts}) == 4
    assert all(a["settlement"] == "CONSUMED" for a in attempts)


def test_receipt_loss(job, monkeypatch):  # noqa: F811
    monkeypatch.setenv("ROUTER_NATIVE_RETRY", '{"503":[0.01]}')
    run, _, wire = job
    def lost(*args):
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            db.execute("DROP TABLE IF EXISTS managed_receipts")
        return reply(code=503)
    wire.post.side_effect = lost
    result = run(child(), recover=True)
    assert wire.post.call_count == 1
    assert result["settlement"][0][0] == "UNKNOWN_OUTCOME"


def test_uno_single(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [dict(route("one", "uno"), usage_mode="oneshot", rpm=1, shared_quota_group="uno-free")]
    assert run(child())["parent_accepted"]
    assert not run(child())["parent_accepted"]
    assert wire.post.call_count == 1


def test_agent_floor(job, tmp_path):  # noqa: F811
    from desktop_router.test_workspace import BAD

    run, rows, _ = job
    rows[:] = [dict(route("slow", "koskon", "AGENTIC"), rpm=4),
               dict(route("fast", "sealion", "AGENTIC"), rpm=5)]
    root = tmp_path / "cache/scratch/router-floor"
    root.mkdir(parents=True)
    (root / "source.py").write_text(BAD)
    spec = {"root": str(root), "allowed": ["source.py"], "prohibited": "all other paths",
            "command": "python-cases", "function": "inclusive", "cases": [[1, [1]]],
            "constraints": "pure integer function", "evidence": "changes and tests"}
    result = run({"id":"fix", "workspace":spec, "objective":"fix"})
    assert result["task_outputs"]["fix"]["attempts"][0]["selected_model"] == "fast"


def test_width_queue(job):  # noqa: F811
    import time
    run, rows, wire = job
    rows[:] = [route("solo", "koskon")]
    rows[0]["capacity"]["concurrency"] = 1
    def delayed(*args):
        time.sleep(.15)
        return reply()
    wire.post.side_effect = delayed
    result = run(child("x"), child("y"), parallel=True)
    assert result["parent_accepted"] and wire.post.call_count == 2, result


def test_category_and_evidence(job):  # noqa: F811
    from router.intelligence import query

    run, rows, wire = job
    rows[0]["task_categories"] = ["summarization"]
    rows[1]["task_categories"] = ["code-review"]
    rows[-1]["task_categories"] = ["code-review"]
    wire.post.side_effect = [reply(code=503), reply()]
    result = run(child(category="code-review"), recover=True)
    assert result["parent_accepted"]
    sample = query(registry.ROUTER_DB, {"evidence_review": "a"})["observed"][0]
    assert sample["category"] == "code-review" and sample["duration_s"] >= 0
    assert sample["http_status"] == 503 and sample["failure_category"] == "provider_server_error"
    assert sample["role"] == "specialist"


def test_turn_pins_session_model():
    from types import SimpleNamespace

    from desktop_router.delivery import Turn

    agent = SimpleNamespace(model="session-model")
    turn = Turn(agent, "session", "turn", None)
    agent.model = "other"
    assert turn.main_model == "session-model"


def test_rejected_answer_uses_next_qualified_route(job):  # noqa: F811
    run, rows, wire = job
    rows.insert(1, route("tool-only", "wowrouter", "AGENTIC"))
    wire.post.side_effect = [reply("wrong"), reply()]
    result = run(child(), recover=True)
    attempts = result["task_outputs"]["build"]["attempts"]
    assert [a["selected_model"] for a in attempts] == ["z", "a"]
    assert attempts[0]["failure_category"] == "quality_validation_failure"
    assert result["parent_accepted"]


def test_child_report_before_parent_completion(job):  # noqa: F811
    run, _, wire = job
    records = []
    def observe(*args):
        if wire.post.call_count == 2:
            with closing(sqlite3.connect(registry.ROUTER_DB)) as db:
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='task_history'").fetchone():
                    records.extend(db.execute("SELECT task,category,status FROM task_history"))
        return reply()
    wire.post.side_effect = observe
    result = run(child("first"), child("last", dependencies=["first"]))
    assert result["parent_accepted"]
    assert records == [("first", "consultation", "success")]


def test_auto_direct_is_explicit_and_durable(tmp_path):
    from types import SimpleNamespace

    from desktop_router.delivery import UNAVAILABLE, Turn
    agent = SimpleNamespace(model="session-model")
    db = tmp_path / "ledger.db"
    plain = Turn(agent, "s", "t", db)
    assert plain.finish() == UNAVAILABLE
    auto = Turn(agent, "s", "auto", db)
    auto.auto = True
    assert auto.direct("answer") == "answer"
    assert auto.finish() == "answer"
    with closing(sqlite3.connect(db)) as conn:
        report = conn.execute("SELECT report FROM host_runs WHERE run=?", (auto.run,)).fetchone()[0]
        assert "session-model" in report and "answer" not in report
    again = Turn(agent, "s", "auto", db)
    again.auto = True
    assert again.direct("different") != "different"


def test_auto_tool_round(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace as NS
    from unittest.mock import Mock

    import desktop_router as plugin

    ctx = Mock()
    agent = NS(model="session-model", session_id="s", _relay_pending_turn_id="t")
    ids = {"session_id": "s", "turn_id": "t", "tool_call_id": "call"}
    args = {"task": "sum", "contract": {"direct": "17"}}
    loop = NS(held_stream_transforms=lambda: ())
    def tools(agent, **kw):
        assert hooks["pre_tool_call"](plugin.TOOL, args, **ids) is None
        handler(args, session_id="s")
        return NS(messages=[], final_response=None)
    def original(agent, message, **kw):
        hooks["pre_llm_call"](message, **ids)
        msg = NS(tool_calls=[NS(function=NS(name=plugin.TOOL))])
        result = loop.run_tool_round(agent, assistant_message=msg)
        return {"final_response": result.final_response}
    loop.run_conversation = original
    loop.run_tool_round = tools
    for name, module in {
        "agent": NS(conversation_loop=loop),
        "agent.message_metadata": NS(append_message=list.append),
        "hermes_constants": NS(get_hermes_home=lambda:tmp_path),
        "approval.context": NS(current_tool_call_id=lambda:"call"),
    }.items():
        monkeypatch.setitem(sys.modules,name,module)
    launch = Mock(side_effect=AssertionError("no worker"))
    monkeypatch.setattr(plugin,"launch",launch)
    plugin.register(ctx)
    hooks = {c.args[0]: c.args[1] for c in ctx.register_hook.call_args_list}
    handler = ctx.register_tool.call_args.kwargs["handler"]
    result = loop.run_conversation(agent,"/advanced-router-orc --allow-main --auto 8+9")
    assert result["final_response"] == "17"
    launch.assert_not_called()

def test_wait_for_rolling_capacity(job, monkeypatch):  # noqa: F811
    from router import capacity

    run, rows, wire = job
    rows[:] = [dict(route("one", "uno"), usage_mode="oneshot", rpm=1, shared_quota_group="uno-free")]
    clock = [rows[0]["capacity"]["observed_at"] + .5]
    monkeypatch.setattr(capacity,"time",type("Clock",(),{"time":lambda:clock[0]}))
    assert run(child())["parent_accepted"]
    def sleep(seconds):
        clock[0] += seconds
    monkeypatch.setattr("orchestrator.operational_slice.time.sleep", sleep)
    result = run(child(), wait=True)
    assert result["parent_accepted"] and wire.post.call_count == 2
    assert clock[0] > rows[0]["capacity"]["observed_at"] + 60
