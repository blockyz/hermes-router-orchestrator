import json
import time
from pathlib import Path

from hermes_cli.plugins import discover_plugins, invoke_hook
from hermes_constants import get_hermes_home
from tools.calls import handle_function_call

assert get_hermes_home().resolve() == Path.cwd().resolve() and Path.cwd().name == "C"
rows = json.loads(Path("skills/model-routing-policy/registry.json").read_bytes())[
    "models"
]
assert (
    len(rows) == 1
    and rows[0]["model_id"] == "sealion coding"
    and not rows[0].get("managed_worker")
)
discover_plugins()
task = "Return only the decimal result of 17 + 25. Exact acceptance: 42. No tools or delegation needed."
ids = {"session_id": "isolated", "turn_id": "single"}
start = time.monotonic()
invoke_hook("pre_llm_call", user_message="/advanced-router-orc " + task, **ids)
tool = "advanced_router_run"
r = json.loads(
    handle_function_call(
        tool,
        {"task": task, "contract": {"expected": "42"}},
        task_id="single",
        tool_call_id="single",
        enabled_tools=[tool],
        enabled_toolsets=["advanced_router"],
        **ids,
    )
)
print(
    json.dumps(
        dict(
            seconds=round(time.monotonic() - start, 3),
            arm="C",
            case="S1-compat",
            **{
                k: r.get(k)
                for k in (
                    "status",
                    "parent_accepted",
                    "model_calls",
                    "usage",
                    "proxy_http",
                    "fallbacks",
                    "duration_s",
                    "error",
                    "outcome",
                )
            },
            fields=list(r),
        )
    )
)
