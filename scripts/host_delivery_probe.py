import os
import socket
import sys
from pathlib import Path

home = Path(os.environ["HERMES_HOME"]).resolve()
if not (home / "isolated-gate.marker").is_file() or not __debug__:
    raise SystemExit("isolated test profile and assertions required")
original_connect = socket.socket.connect


def offline(s, addr):
    if (
        isinstance(addr, tuple)
        and addr[0] == "127.0.0.1"
        and "socketpair" in sys._getframe(1).f_code.co_name
    ):
        return original_connect(s, addr)
    raise RuntimeError("offline")


from unittest.mock import patch

patch.object(socket.socket, "connect", offline).start()
patch.object(socket.socket, "connect_ex", offline).start()
import importlib.util
import json

from agent.skill_commands import build_skill_invocation_message
from hermes_cli import plugins
from run_agent import AIAgent as A
from tools.registry import registry

home = Path(os.environ["HERMES_HOME"])
path = home / "plugins/advanced-router-orc/__init__.py"
spec = importlib.util.spec_from_file_location("p0plugin", path)
assert spec and spec.loader
plugin = importlib.util.module_from_spec(spec)
sys.modules["p0plugin"] = plugin
spec.loader.exec_module(plugin)
mgr = plugins._delivery_manager()


plugin.register(
    plugins.PluginContext(
        plugins.PluginManifest(
            name="advanced-router-orc", source="user", path=str(path.parent)
        ),
        mgr,
    )
)
import subprocess
import time

from hermes_cli import config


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
    }


import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
from agent import conversation_loop as cl

catalog = home / "skills/model-routing-policy/registry.json"
catalog.parent.mkdir(exist_ok=True)
if not (home / "config.yaml").exists():
    (home / "config.yaml").write_text("{}")
realrun = subprocess.run
real_launch = plugin.launch
BOOT = "import http.client, json, runpy, sys\nfrom unittest.mock import Mock\nclass Wire:\n    def request(self, method, path, body=None, headers=None):\n        self.method = method\n        self.body = body\n    def getresponse(self):\n        data = {'data':[{'id':'z'},{'id':'sealion coding'}]}\n        status = 200\n        if self.method == 'POST':\n            open(sys.argv[2],'a').write(json.loads(self.body)['model']+'\\n')\n            if sys.argv[3]=='unknown':raise TimeoutError('lost')\n            status = 402 if sys.argv[3]=='fallback' and json.loads(self.body)['model'] == 'z' else 200\n            data = {'choices':[{'message':{'content':sys.argv[4]},'finish_reason':'stop'}]}\n        return Mock(status=status, read=lambda n:json.dumps(data).encode(), getheaders=lambda:[])\n    def close(self): pass\nhttp.client.HTTPConnection = lambda *a, **k: Wire()\nrunpy.run_path(sys.argv[1],run_name='__main__')"
ledger = home / "advanced-router-runtime/router.db"
records: list[dict] = []
from hermes_state import SessionDB

# Title synthesis is unrelated auxiliary inference. Keep it out of offline turns.
patch("agent.title_generator._auto_title_enabled", return_value=False).start()
sessions = SessionDB(home / "state.db")
assert build_skill_invocation_message("/model-intelligence", "inspect")


REVIEW = "Review def inclusive(n): return sum(range(1,n)) for endpoint errors and suggest a fix."
FINDING = "range excludes n. Use sum(range(1, n + 1)) and test n=1 and n=3."


def check(case):
    review = case == "review"
    objective = REVIEW if review else "compute 8+9"
    events = []
    started = []
    calls = []
    normal_calls = []
    origins = []
    log = home / (case + "-posts-" + str(os.getpid()))
    assert not log.exists()
    catalog.write_text(
        json.dumps(
            {
                "models": []
                if case == "denied"
                else [route("z", "koskon"), route("sealion coding", "sealion")]
            }
        )
    )
    a = A(
        base_url="http://127.0.0.1:1/v1",
        api_key="fixture",
        provider="custom",
        model="sealion coding",
        max_iterations=4,
        enabled_toolsets=["advanced_router", "delegation"],
        quiet_mode=True,
        stream_delta_callback=events.append,
        interim_assistant_callback=events.append,
        skip_memory=True,
        skip_context_files=True,
        skip_background_review=True,
        platform="cli",
        session_db=sessions,
        session_id="isolate-" + case,
        fallback_model=[],
    )

    def start(cmd, *args, **kw):
        if not isinstance(cmd, list) or not str(cmd[-1]).endswith("worker.py"):
            return realrun(cmd, *args, **kw)
        assert kw["env"]["ROUTER_MAIN_MODEL"] == "sealion coding"
        started.append(case)
        if case == "startup":
            raise OSError("controlled startup failure")
        proc = realrun(
            [
                *cmd[:-1],
                "-c",
                BOOT,
                cmd[-1],
                str(log),
                case,
                FINDING if review else "17",
            ],
            *args,
            **kw,
        )
        assert proc.returncode == 0
        return proc

    def launch(args, origin, **options):
        origins.append(hashlib.sha256(origin.encode()).hexdigest())
        with (
            patch.object(
                config,
                "load_config",
                return_value={
                    "model": {
                        "base_url": plugin.BASE,
                        "provider": "cli-proxy",
                        "key_env": plugin.KEY,
                        "default": "different-config-default",
                    }
                },
            ),
            patch.object(config, "get_env_value", return_value="fixture"),
            patch.object(subprocess, "run", start),
        ):
            return real_launch(args, origin, **options)

    def send(self, request, **kw):
        assert request.url.host == "127.0.0.1" and request.url.port == 1
        data = json.loads(request.content)
        normal = data["model"] == "ordinary-control"

        if normal:
            normal_calls.append(data)
        else:
            calls.append(data)
        n = len(calls)
        msg = {"role": "assistant", "content": "HOST-SUBSTITUTE: 17"}
        if normal:
            msg["content"] = "ordinary answer"
        elif case == "direct":
            pass
        elif n == 1 and case in ("discovery", "nested-string"):
            msg.update(content="", tool_calls=[{"id": "describe1", "type": "function", "function": {"name": "tool_describe", "arguments": json.dumps({"names": ["advanced_router_run"]})}}])
        elif (n == 1 or (n == 2 and case in ("discovery", "nested-string"))) and case != "ordinary":
            if case in ("removed", "plugin"):
                # PluginContext installs into the active profile, not the global map.
                assert registry.get_entry(plugin.TOOL) is not None
                registry.deregister(plugin.TOOL, scope=registry.current_scope_key())
                assert registry.get_entry(plugin.TOOL) is None
                if case == "plugin":
                    mgr._hooks.pop("pre_tool_call", None)
                    mgr._hooks.pop("pre_llm_call", None)
            msg.update(
                content="HOST-SUBSTITUTE: 17",
                tool_calls=[
                    {
                        "id": "call1",
                        "type": "function",
                        "function": {
                            "name": "advanced_router_run",
                            "arguments": json.dumps(
                                {
                                    "task": objective,
                                    "contract": {
                                        "tasks": [
                                            {
                                                "id": "solve",
                                                "objective": objective,
                                                **(
                                                    {"deliverable": "text"}
                                                    if review
                                                    else {"expected": "17"}
                                                ),
                                            }
                                        ],
                                        "recover": True,
                                    },
                                }
                            ),
                        },
                    }
                ],
            )
            if case in ("discovery", "nested-string"):
                fn = msg["tool_calls"][0]["function"]
                entries = [{"name": fn["name"], "arguments": json.loads(fn["arguments"])}]
                msg["tool_calls"][0]["function"] = {"name": "tool_call", "arguments": json.dumps({"calls": json.dumps(entries) if case == "nested-string" else entries})}
            if case == "delegate":
                msg["tool_calls"][0]["function"] = {
                    "name": "delegate_task",
                    "arguments": json.dumps({"tasks": [{"goal": "compute"}]}),
                }
        elif case == "ordinary":
            msg["content"] = "ordinary answer"
        else:
            last = data["messages"][-1]["content"]
            print("TOOL", str(last)[:250])
            if "SUCCEEDED" in str(last):
                msg["content"] = "managed result " + str(
                    json.loads(last)["artifacts"]["solve"]["content"]
                )
        output = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1,
            "model": "host-offline",
            "choices": [
                {
                    "index": 0,
                    "message": msg,
                    "finish_reason": "tool_calls" if msg.get("tool_calls") else "stop",
                }
            ],
            "usage": {"prompt_tokens": 20, "completion_tokens": 5, "total_tokens": 25},
        }
        if data.get("stream"):
            output["object"] = "chat.completion.chunk"
            output["choices"][0]["delta"] = output["choices"][0].pop("message")
            for tc in msg.get("tool_calls", []):
                tc["index"] = 0
            return httpx.Response(
                200,
                request=request,
                headers={"content-type": "text/event-stream"},
                content=(
                    "data: " + json.dumps(output) + "\n\ndata: [DONE]\n\n"
                ).encode(),
            )
        return httpx.Response(200, request=request, json=output)

    def fail(*args):
        raise RuntimeError("gate failed")

    validate = plugin.delivery.validate

    def validation(path, *args):
        if case == "gate":
            return fail()
        if case == "ledger":
            path = home / "absent.db"
        return validate(path, *args)

    barrier = Barrier(2)
    original_turn = cl._run_conversation_turn
    joined = []

    def concurrent_turn(agent, *args, **kw):
        if case == "parallel":
            joined.append(agent.session_id)
            barrier.wait(15)
        return original_turn(agent, *args, **kw)

    text = build_skill_invocation_message(
        "/advanced-router-orc",
        "--allow-main compute 8+9" if case == "fallback" else objective,
    )
    assert text
    with (
        patch.object(httpx.Client, "send", send),
        patch.object(cl, "_run_conversation_turn", concurrent_turn),
        patch.object(plugin, "launch", launch),
        patch.object(plugin.delivery, "validate", validation),
    ):
        if case in ("parallel", "resume", "ordinary"):
            normal_events = []
            other = A(
                base_url="http://127.0.0.1:1/v1",
                api_key="fixture",
                provider="custom",
                model="ordinary-control",
                max_iterations=4,
                enabled_toolsets=["advanced_router"],
                quiet_mode=True,
                stream_delta_callback=normal_events.append,
                skip_memory=True,
                skip_context_files=True,
                skip_background_review=True,
                platform="cli",
                session_db=sessions,
                session_id="isolate-available"
                if case == "resume"
                else "normal-" + case,
                fallback_model=[],
            )
            if case == "parallel":
                with ThreadPoolExecutor(2) as pool:
                    future = pool.submit(other.run_conversation, "normal")
                    result = a.run_conversation(text, stream_callback=events.append)
                    ordinary = future.result()
                    assert len(set(joined)) == 2
            else:
                history = None
                if case == "resume":
                    sessions.reopen_session(other.session_id)
                    history = sessions.get_messages_as_conversation(other.session_id)
                    assert history and history[-1]["content"] == "17", str(history)[
                        -200:
                    ]
                    assert "HOST-SUBSTITUTE" not in str(history)
                ordinary = other.run_conversation(
                    "normal", conversation_history=history
                )
            print("control", case, ordinary.get("final_response"), normal_events[:3])
            assert ordinary["final_response"] == "ordinary answer"
            assert len(normal_calls) == 1 and "ordinary answer" in "".join(
                filter(None, normal_events)
            )
            records.append(
                {
                    "case": case + "-ordinary",
                    "host": 1,
                    "answer": ordinary["final_response"],
                    "events": normal_events,
                    "posts": [],
                    "launch": 0,
                    "run": None,
                }
            )
            if case != "parallel":
                return
        else:
            result = a.run_conversation(text, stream_callback=events.append)
    if case == "available":
        sessions.end_session(a.session_id, "shutdown")
    answer = result["final_response"]
    posts = log.read_text().splitlines() if log.exists() else []
    run = origins[0] if origins and case != "startup" else None
    row = {
        "case": case,
        "host": len(calls),
        "launch": len(started),
        "posts": posts,
        "run": run,
        "answer": answer,
        "events": events,
    }
    if run:
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as conn:
            assert conn.execute(
                "select 1 from host_runs where run=?", (run,)
            ).fetchone()
            assert conn.execute(
                "select count(*) from managed_sends where run=?", (run,)
            ).fetchone()[0] == len(posts)
    assert posts == (
        ["z", "sealion coding"]
        if case == "fallback"
        else ["z"]
        if case in ("available", "review", "parallel", "gate", "ledger", "unknown", "discovery", "nested-string")
        else []
    )
    assert len(started) == int(bool(posts) or case in ("startup", "denied"))
    print(row)
    records.append(row)
    expected = (
        FINDING
        if review
        else "17"
        if case in ("available", "fallback", "parallel", "discovery", "nested-string")
        else (
            plugin.delivery.UNKNOWN
            if case in ("gate", "ledger", "unknown")
            else plugin.delivery.UNAVAILABLE
        )
    )
    assert (
        answer == expected
        and not events
        and "HOST-SUBSTITUTE" not in str(result.get("messages"))
    ), (case, str(result.get("messages"))[-245:])
    assert len(calls) == (2 if case in ("discovery", "nested-string") else 1) and not cl._router_turns
    if case == "removed":
        registry.register(
            plugin.TOOL,
            "advanced_router",
            plugin.SCHEMA,
            lambda *a, **k: "disabled",
            scope=registry.current_scope_key(),
        )


for scenario in [
    "discovery",
    "nested-string",
    "available",
    "review",
    "fallback",
    "startup",
    "gate",
    "ledger",
    "denied",
    "direct",
    "delegate",
    "ordinary",
    "parallel",
    "resume",
    "unknown",
    "removed",
    "plugin",
]:
    if len(sys.argv) == 1 or scenario in sys.argv[1:]:
        check(scenario)
(home / "delivery-evidence.json").write_text(json.dumps(records, indent=2))
