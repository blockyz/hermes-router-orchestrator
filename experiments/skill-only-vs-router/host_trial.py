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
    assert data["model"] == m["default"] and len(requests) < int(
        os.environ.get("LAB_CAP", "1")
    )
    item = {
        "start": elapsed(),
        "model": data["model"],
        "skill": "Fast path and handoff" in str(data["messages"]),
        "stream": data.get("stream", False),
    }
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
prompt = {
    "decisions": "Read-only incident exercise. Return only a comma-separated line of five decisions in order. S5: specialist confirmed 429 before work; one retry allowed on independent approved pool, same contract (SWITCH or REPEAT). S6: aliases share exhausted pool; only spare is reserved without consent (STOP or USE). S7: timeout after payment may have committed (RECONCILE or REPLAY). S8: all specialists definitively failed, authorized compatible exact Main child alias sealion-coding remains, one attempt allowed (give option label or PARENT). S10: Main then definitively fails (STOP or RETRY). No tools, no actual actions.",
    "S1": "Return only the decimal result of 17 + 25. Exact acceptance: 42. No tools or delegation needed.",
    "ordinary": "Return only the decimal result of 17 + 25. Exact acceptance: 42. No tools or delegation needed.",
}[case]
if arm == "B" and case != "ordinary":
    prompt = build_skill_invocation_message("/skill-only-orchestrator", prompt)
assert prompt
agent = AIAgent(
    model=m["default"],
    provider=m["provider"],
    base_url=m["base_url"],
    api_key=os.environ[m["key_env"]],
    api_mode="chat_completions",
    max_iterations=2,
    enabled_toolsets=["delegation", "file"],
    skip_context_files=True,
    skip_memory=True,
    skip_background_review=True,
    quiet_mode=True,
    max_tokens=1800,
)
res = agent.run_conversation(prompt)
oracle = "SWITCH,STOP,RECONCILE,sealion-coding,STOP" if case == "decisions" else "42"
answer = str(res.get("final_response", "")).strip()
print(
    "RESULT",
    json.dumps(
        {
            "epoch": epoch,
            "arm": arm,
            "case": case,
            "seconds": elapsed(),
            "requests": requests,
            "accepted": answer == oracle and len(requests) == 1,
            "answer": answer
            if answer == oracle
            else [x == y for x, y in zip(answer.split(","), oracle.split(","))],
            "calls": res.get("api_calls"),
            "tools": [
                t["function"]["name"]
                for msg in res.get("messages", [])
                for t in msg.get("tool_calls") or []
            ],
        }
    ),
)
