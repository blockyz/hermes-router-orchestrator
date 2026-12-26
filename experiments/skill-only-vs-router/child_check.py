"""Run inside a disposable preconfigured home only, one process per sample."""

import json
import os
import sys
import time
from pathlib import Path

import httpx
from hermes_cli.config import load_config
from hermes_cli.plugins import discover_plugins
from hermes_constants import get_hermes_home
from run_agent import AIAgent

arm, case = sys.argv[1:]
assert get_hermes_home().resolve() == Path.cwd().resolve() and Path.cwd().name == arm
cfg = load_config()
m = cfg["model"]
discover_plugins()
assert (
    m["default"] == "sealion coding"
    and m["provider"] == "cli-proxy"
    and m["base_url"] == "http://127.0.0.1:8317/v1"
)
start = time.monotonic()


def elapsed():
    return round(time.monotonic() - start, 3)


requests = []
original = httpx.Client.send


def send(self, request, *args, **kw):
    assert str(request.url) == m["base_url"] + "/chat/completions"
    data = json.loads(request.content)
    assert data["model"] == m["default"] and len(requests) < 4
    item = {
        "start": elapsed(),
        "model": data["model"],
        "skill": "Fast path and handoff" in str(data["messages"]),
        "stream": data.get("stream", False),
    }
    item["history"] = [
        x.get("function", {}).get("name")
        for msg in data["messages"]
        for x in msg.get("tool_calls") or []
    ]
    requests.append(item)
    response = original(self, request, *args, **kw)
    item.update(end=elapsed(), status=response.status_code)
    if response.status_code == 200:
        raw = response.read().decode()
        packets = (
            [json.loads(x[6:]) for x in raw.splitlines() if x.startswith("data: {")]
            if raw.startswith("data:")
            else [json.loads(raw)]
        )
        for p in packets:
            if p.get("usage"):
                item.update(
                    input=p["usage"].get("prompt_tokens"),
                    output=p["usage"].get("completion_tokens"),
                )
            if p.get("model"):
                item["reported"] = (
                    p["model"]
                    if p["model"]
                    in (
                        "sealion coding",
                        "aisingapore/Qwen-SEA-LION-v5-397B-A17B-Plus-NVFP4",
                    )
                    else "other"
                )
    return response


httpx.Client.send = send
from tempfile import TemporaryDirectory

from agent.subagents.spawn import delegate_task

with TemporaryDirectory(dir=Path.cwd()) as tmp:
    path = Path(tmp) / "source.py"
    path.write_text("def inc(n): return n - 1\n")
    expected = "def inc(n): return n + 1"
    goal = f"Read {path} using read_file, inspect bug, then patch ONLY that file so inc(n) increments instead of decrementing. Required exact source: {expected}. No other changes. Return fixed source only."
    agent = AIAgent(
        model=m["default"],
        provider=m["provider"],
        base_url=m["base_url"],
        api_key=os.environ[m["key_env"]],
        api_mode="chat_completions",
        max_iterations=6,
        enabled_toolsets=["delegation", "file"],
        skip_context_files=True,
        skip_memory=True,
        skip_background_review=True,
        quiet_mode=True,
    )
    r = json.loads(
        delegate_task(
            tasks=[{"goal": goal, "option": "sealion-coding"}],
            parent_agent=agent,
            background=False,
            max_iterations=4,
        )
    )
    actual = path.read_text().strip()
    ok = actual == expected
    if ok:
        ns = {}
        exec(expected, ns)  # noqa: S102 - fixed test literal only, never model output
        ok = all(ns["inc"](n) == n + 1 for n in (-2, 0, 7))
    print(
        "RESULT",
        json.dumps(
            {
                "arm": arm,
                "case": case,
                "seconds": elapsed(),
                "requests": requests,
                "artifact": actual if ok else None,
                "tests": ok,
                "fields": list(r),
                "child_fields": list(r.get("results", [{}])[0]),
            }
        ),
    )
