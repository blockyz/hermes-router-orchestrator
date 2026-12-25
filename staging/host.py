import json
import os
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier, Lock

from agent.shell_hooks.registry import register_from_config
from hermes_cli.plugins import _dispatch_pre_tool_call_hooks, iter_hook_callbacks
from tools.registry import ToolRegistry

from orchestrator.approvals import ApprovalInbox
from orchestrator.cliproxy_adapter import CliProxyApiAdapter
from orchestrator.contracts import (
    AcceptanceCriterion,
    ParentRequest,
    TaskContract,
    VerificationType,
)
from orchestrator.host import register
from orchestrator.runtime import RequestRuntime
from orchestrator.tests.mock_provider import MockProviderServer, _json_response
from staging.projection import atomic, bind, publish, sync
from wp2a_fixture import create_isolated_test_db, insert_model

root = Path(os.environ["STAGE_ROOT"])
home = root / "home"
assert __debug__ and os.environ["STAGE_PID"] == str(os.getpid())
script = Path(__file__).resolve().parents[1] / "router/hooks/pre_tool_call_enforce.py"
assert script.exists()


def entry(name, path):
    return {
        "command": subprocess.list2cmdline([sys.executable, str(path)]),
        "matcher": name,
        "fail_closed": True,
    }


option = {"name": "local", "model": "fixture", "provider": "loopback"}
config = {
    "model": {"default": "sealion coding"},
    "hooks": {
        "pre_tool_call": [
            entry(name, script) for name in ("delegate_task", "ask_model_once")
        ]
    },
    "delegation": {
        "backend": "model_map",
        "backends": {"model_map": {"options": [option]}},
    },
}
atomic(home / "config.yaml", config)
loaded = json.loads((home / "config.yaml").read_bytes())
specs = register_from_config(loaded, accept_hooks=True)
callbacks = iter_hook_callbacks("pre_tool_call")
print(sys.executable, specs, callbacks, flush=True)
assert len(specs) == len(callbacks) == 2 and all(s.fail_closed for s in specs)


def hook(name="delegate_task", route="local", session="success"):
    args = (
        {"tasks": [{"option": route, "task_class": "coding", "goal": "test"}]}
        if name == "delegate_task"
        else {"model_route": route, "task_class": "coding"}
    )
    if route is None:
        if name == "delegate_task":
            args["tasks"][0].pop("option")
        else:
            args.pop("model_route")
    reason, modified = _dispatch_pre_tool_call_hooks(name, args, session_id=session)
    assert modified is None
    return reason


server = MockProviderServer()
url = server.start()
os.environ["LOOP_PORT"] = url.split(":")[-1].split("/")[0]
assert os.environ["LOOP_PORT"] != "8317"
results: dict[str, dict] = {}
owned: list[tuple] = []


def sql(db, stmt):
    with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True)) as c, c:
        return c.execute(stmt).fetchall()


def case(name):
    folder = root / name
    folder.mkdir()
    os.environ.update(bind(folder))
    db = folder / "router.db"
    approvals = folder / "approval.db"
    create_isolated_test_db(
        str(db),
        model_id="fixture",
        provider="loopback",
        quota_identity="local",
        run_id=name,
        grant_id=name,
        grant_max_calls=1,
        policy="RESERVED" if name.startswith("reserved") else "NORMAL",
    )
    assert Path(sql(db, "PRAGMA database_list")[0][2]).samefile(db)
    cfg = folder / "config.yaml"
    cfg.write_bytes((home / "config.yaml").read_bytes())
    atomic(
        folder / "provider.json",
        {
            "provider": "loopback",
            "enabled": name != "disabled",
            "models": [] if name == "missing-model" else ["fixture"],
            "url": url,
        },
    )
    assert (
        publish(folder) == loaded
        and cfg.read_bytes() == (home / "config.yaml").read_bytes()
    )
    atomic(folder / "paths.json", bind(folder))
    state = folder / "routes.json"
    if name == "missing-state":
        state.unlink()
    if name == "malformed":
        state.write_bytes(b"{")
    if name == "stale":
        atomic(
            state,
            {**json.loads(state.read_bytes()), "observed_at": int(time.time()) - 301},
        )
    if name == "digest":
        cfg.write_bytes(cfg.read_bytes() + b" ")
    if name == "ambiguous":
        insert_model(str(db), "other", "loopback", "local")
        sql(db, "UPDATE catalog SET alias='fixture' WHERE model_id='other'")
    if name == "grant":
        sql(db, "UPDATE grants SET status='revoked'")
    if name == "limit":
        sql(db, "UPDATE grants SET max_output_tokens=0")
    if name == "claim":
        sql(
            db,
            "CREATE TRIGGER abort_claim BEFORE UPDATE OF dispatched_at ON quota_reservations BEGIN SELECT RAISE(ABORT,'stage claim failure'); END",
        )
    if name == "pre":
        sql(db, "DELETE FROM capability_evidence")
    start = len(server.request_log)
    inbox = ApprovalInbox(approvals, "owner", name)
    if name != "unapproved":
        inbox.issue(name, name, int(time.time()) + (-5 if name == "expired" else 120))
    if name == "principal":
        inbox = ApprovalInbox(approvals, "other", name)
    if name == "session":
        inbox = ApprovalInbox(approvals, "owner", "other")
    if name.startswith("reserved"):
        tool = "ask_model_once" if name.endswith("ask") else "delegate_task"
        assert hook(tool, session="wrong")
        assert not hook(tool, session=name)
        assert hook(tool, session=name)
        assert sql(db, "SELECT calls_used FROM grants") == [(1,)]
        assert start == len(server.request_log)
        results[name] = {
            "count": len(server.request_log) - start,
            "grant": sql(db, "SELECT calls_used FROM grants")[0][0],
            "reservation": sql(db, "SELECT status FROM quota_reservations"),
            "approval": sql(approvals, "SELECT spent FROM host_approvals"),
            "status": "hook-only: allowed once, replay denied",
            "execution": None,
            "acceptance": None,
            "usage": None,
        }
        return
    if name == "missing-state":
        assert (
            not hook(route=None)
            and not hook("ask_model_once", None)
            and not hook("read_file")
        )
    if name == "success":
        assert (
            not hook("read_file")
            and not hook(route=None)
            and not hook("ask_model_once", None)
        )
        assert not hook("ask_model_once") and hook("ask_model_once", "invalid")
        sync(
            {
                "models": [
                    {
                        "model_id": "fixture",
                        "route_name": "local",
                        "usage_mode": "hybrid",
                        "provider": "loopback",
                    }
                ]
            },
            lambda rows: atomic(folder / "filtered.json", rows),
        )

    def respond(body):
        # A second connection at receipt must already see the committed fence.
        observed = sql(
            db, "SELECT status,dispatched_at,idempotency_key FROM quota_reservations"
        )
        assert len(observed) == 1 and observed[0][0] == "RESERVED" and all(observed[0])
        assert sql(db, "select calls_used from grants") == [(1,)]
        with (root / "logs/receipt.jsonl").open("a") as out:
            print(json.dumps([name, observed]), file=out)
        if name == "timeout":
            time.sleep(0.6)
            return 200, {}, b""
        if name == "cancel":
            assert cancel(name)
        if name == "invalid":
            return _json_response(
                {
                    "choices": [
                        {"finish_reason": "tool_calls", "message": {"tool_calls": []}}
                    ]
                }
            )
        if name in ("stream", "incomplete"):
            frame = {
                "choices": [{"delta": {"content": "mock-ok"}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                },
            }
            return (
                200,
                {"Content-Type": "text/event-stream"},
                (
                    "data: "
                    + json.dumps(frame)
                    + "\n\n"
                    + ("data: [DONE]\n\n" if name == "stream" else "")
                ).encode(),
            )
        return server.scenario_success(body)

    server.scenario = respond

    def resolve(key):
        if key != name or inbox.redeem(key) != name:
            return None
        if not db.is_file() or not Path(os.environ["HERMES_ROUTER_DB"]).samefile(db):
            raise RuntimeError("Unbound runtime database")
        adapter = CliProxyApiAdapter(
            base_url=json.loads((folder / "provider.json").read_bytes())["url"],
            api_key="fixture",
            model_id="fixture",
            timeout_s=0.2 if name == "timeout" else 3,
            stream=name in ("stream", "incomplete"),
        )
        rt = RequestRuntime(
            db_path=str(db), run_id=name, grant_id=name, adapter=adapter
        )
        assert all(a is not adapter and r is not rt for a, r in owned)
        owned.append((adapter, rt))
        task = TaskContract(
            task_id=name,
            objective="build",
            parent_request_id=name,
            required_capability="ROUTINE_CODING",
            task_class="coding",
            acceptance_criteria=[
                AcceptanceCriterion(
                    "check",
                    "expected",
                    VerificationType.AUTO,
                    "reject" if name == "reject" else "mock-ok",
                )
            ],
        )
        if name == "exception":
            task.parent_request_id = "wrong"
        return rt, ParentRequest(
            parent_request_id=name, objective="build", tasks=[task]
        )

    registry = ToolRegistry()
    cancel = register(registry, resolve)
    assert registry.get_entry("run_approved_request")
    # ToolRegistry.dispatch does not fire shell hooks. Bind the approved tool
    # behind a host-owned gate; no user-provided route or grant enters it.
    gate = ToolRegistry()
    reasons = []
    hook_lock = Lock()
    rendezvous = Barrier(2, timeout=10)

    def guarded(args, **kwargs):
        # Hermes suppresses reentrant callbacks. Serialize hook execution only.
        with hook_lock:
            reason = hook(route="other" if name == "route" else "local", session=name)
            reasons.append(reason)
            race_entry = name == "concurrent" and len(reasons) <= 2
        if race_entry:
            rendezvous.wait()
        if reason:
            return json.dumps({"error": reason})
        return registry.dispatch("run_approved_request", args)

    gate.register(
        name="stage_request",
        toolset="stage",
        handler=guarded,
        check_fn=lambda: True,
        schema={
            "name": "stage_request",
            "description": "Staging only",
            "parameters": {
                "type": "object",
                "properties": {"request_id": {"type": "string"}},
                "required": ["request_id"],
            },
        },
    )

    def dispatch():
        result = gate.dispatch("stage_request", {"request_id": name})
        return json.loads(result) if isinstance(result, str) else result

    if name == "concurrent":
        barrier = Barrier(2)

        def race(_):
            barrier.wait()
            return dispatch()

        with ThreadPoolExecutor(2) as pool:
            both = list(pool.map(race, range(2)))
        (result,) = [r for r in both if "error" not in r]
    else:
        result = dispatch()
    reason = reasons[0]
    assert bool(reason) == (
        name
        in (
            "route",
            "ambiguous",
            "missing-state",
            "malformed",
            "missing-model",
            "stale",
            "digest",
            "disabled",
        )
    ), reason
    if not reason:
        replay = dispatch()
        assert "error" in replay and not reasons[-1]
        assert inbox.redeem(name) is None
    else:
        assert hook("ask_model_once", "other" if name == "route" else "local", name)
    output = result.get("task_outputs", {}).get(name, {})
    rows = sql(
        db,
        "SELECT status,dispatched_at,idempotency_key,actual_usage,accounting_confidence FROM quota_reservations",
    )
    record = {
        "count": len(server.request_log) - start,
        "grant": sql(db, "select calls_used from grants")[0][0],
        "reservation": rows,
        "approval": sql(approvals, "select spent from host_approvals"),
        "status": result.get("status", result.get("error")),
        "execution": output.get("execution_outcome"),
        "acceptance": output.get("acceptance_outcome"),
        "usage": result.get("usage"),
        "hook": reason,
    }
    print(name, record, flush=True)
    results[name] = record
    atomic(folder / "result.json", result)
    expected = name in (
        "success",
        "timeout",
        "incomplete",
        "stream",
        "reject",
        "cancel",
        "invalid",
        "concurrent",
    )
    assert record["count"] == int(expected), result
    if expected:
        assert record["grant"] == 1 and len(rows) == 1 and rows[0][1] and rows[0][2]
    if name in ("success", "stream", "concurrent"):
        assert (
            result["status"] == "SUCCEEDED"
            and output["selected_model"]
            == server.request_log[-1]["body"]["model"]
            == "fixture"
            and output["acceptance_outcome"] == "passed"
            and rows[0][0] == "CONSUMED"
        )
    if name in ("timeout", "incomplete"):
        assert (
            rows[0][0] == "UNKNOWN_OUTCOME" and output["execution_outcome"] == "unknown"
        )
    if name == "timeout":
        time.sleep(0.6)
    if name in ("invalid", "reject"):
        assert (
            record["acceptance"] == "rejected"
            and record["execution"] == "succeeded"
            and "tools" not in output["attempts"][0]
        )
    if name == "cancel":
        assert result["status"] == "CANCELLED"
    if name in ("grant", "limit", "claim"):
        assert len(rows) == 1 and rows[0][:2] == ("RELEASED", None)
    if name == "claim":
        assert output["attempts"][0]["failure_category"] == "dispatch-claim"
    if name == "pre":
        assert not rows and result["status"] == "FAILED"
    if not expected:
        assert not record["grant"]
    assert record["approval"] == (
        []
        if name == "unapproved"
        else [(int(not reason and name not in ("expired", "session", "principal")),)]
    )
    if not reason:
        record["replay"] = replay["error"]
    for request in server.request_log[start:]:
        assert request["path"] == "/v1/chat/completions"
        with (root / "logs/http.jsonl").open("a") as out:
            print(json.dumps([name, request["path"], request["body"]]), file=out)


try:
    for name in [
        "success",
        "reserved-ask",
        "reserved-delegate",
        "unapproved",
        "expired",
        "session",
        "principal",
        "concurrent",
        "exception",
        "route",
        "ambiguous",
        "missing-state",
        "malformed",
        "missing-model",
        "stale",
        "digest",
        "disabled",
        "grant",
        "limit",
        "claim",
        "pre",
        "stream",
        "invalid",
        "reject",
        "cancel",
        "incomplete",
        "timeout",
    ]:
        case(name)
finally:
    server.stop()
atomic(root / "matrix.json", results)


# A real missing target, registered only after the positive controls.
missing = register_from_config(
    {"hooks": {"pre_tool_call": [entry("delegate_task", root / "absent.py")]}},
    accept_hooks=True,
)
assert len(missing) == 1
reason = hook(session="timeout")
assert reason and "absent.py" in reason, reason
print("missing script:", reason)
network = [
    json.loads(line) for line in (root / "logs/network.jsonl").read_text().splitlines()
]
assert (
    sum(event == "socket.connect" for event, _ in network)
    == len(server.request_log)
    == len((root / "logs/receipt.jsonl").read_text().splitlines())
    == sum(r["count"] for r in results.values())
)
records = [
    json.loads(line) for line in (root / "logs/db.jsonl").read_text().splitlines()
]
for name in ("success", "timeout", "incomplete", "claim"):
    db = root / name / "router.db"
    matches = [
        r
        for r in records
        if Path(r[1]) == db
        and r[2] == [[results[name]["grant"]]]
        and r[3] == [list(row[:3]) for row in results[name]["reservation"]]
    ]
    assert any(r[0] != os.getpid() for r in matches) and any(
        r[0] == os.getpid() for r in matches
    ), name
print(
    "Verified host pid",
    os.getpid(),
    "requests",
    len(server.request_log),
    "cases",
    len(results),
)
