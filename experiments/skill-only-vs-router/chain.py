"""Run inside a disposable preconfigured home only, one process per sample."""

import json
import os
import sys
import time
from pathlib import Path

import httpx
from agent.skill_commands import build_skill_invocation_message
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
epoch = time.time()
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
        x["function"]["name"]
        for m0 in data["messages"]
        for x in m0.get("tool_calls") or []
    ]
    item["results"] = [
        x
        for x in ["1739", "2581"]
        if any(
            x in str(y.get("content")) for y in data["messages"] if y["role"] == "tool"
        )
    ]
    item["inputs"] = [x for x in ["1739", "2581"] if x in str(data["messages"])]
    requests.append(item)
    response = original(self, request, *args, **kw)
    item.update(end=elapsed(), status=response.status_code)
    if response.status_code == 200:
        raw = response.read().decode()
        item["finish"] = elapsed()
        packets = (
            [json.loads(x[6:]) for x in raw.splitlines() if x.startswith("data: {")]
            if raw.startswith("data:")
            else [json.loads(raw)]
        )
        for p in packets:
            for choice in p.get("choices", []):
                if choice.get("finish_reason"):
                    item["reason"] = choice["finish_reason"]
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
os.environ["HERMES_SINGLE_QUERY_SESSION"] = "1"
assert arm in ("A", "B")
prompt = "Two independent reviewers must each compute one product, then you as parent consumes their accepted exact answers to join them with a colon. Products: 37*47 and 29*89. Use one delegate_task batch of two, then verify and use actual results yourself; no more children. All children read-only, no tools, one response each, authorized option sealion-coding only, shared free pool 10 RPM; two concurrent allowed. No retries. Return joined value only."
if arm == "B":
    prompt = build_skill_invocation_message("/skill-only-orchestrator", prompt)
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
    max_tokens=4096,
)
res = agent.run_conversation(prompt)

answer = str(res.get("final_response", "")).strip()
steps = []
for msg in res.get("messages", []):
    for t in msg.get("tool_calls") or []:
        f = t["function"]
        ts = json.loads(f["arguments"]).get("tasks", [])
        steps.append(
            [
                x.get("option") if x.get("option") == "sealion-coding" else "other"
                for x in ts
            ]
        )
print(
    "RESULT",
    json.dumps(
        {
            "epoch": epoch,
            "arm": arm,
            "case": "S3+S4",
            "seconds": elapsed(),
            "requests": requests,
            "answer": answer if answer == "1739:2581" else None,
            "steps": steps,
        }
    ),
)
