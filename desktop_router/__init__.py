"""Explicit Desktop invocation guard and leased-turn delivery integration."""

import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Lock
from time import monotonic

TOOL = "advanced_router_run"
COMMAND = "/advanced-router-orc"
KEY = "HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY"
BASE = "http://127.0.0.1:8317/v1"
FIELDS = {
    "root": {"type": "string"},
    "allowed": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": 2,
    },
    "prohibited": {"enum": ["all other paths"]},
    "command": {"enum": ["python-cases"]},
    "function": {"type": "string"},
    "cases": {
        "type": "array",
        "items": {"type": "array", "minItems": 2, "maxItems": 2},
        "minItems": 1,
        "maxItems": 32,
    },
    "constraints": {"enum": ["pure integer function"]},
    "evidence": {"enum": ["changes and tests"]},
}
SCHEMA: dict = {
    "name": TOOL,
    "description": "Only for explicit /advanced-router-orc. Managed tasks with dependencies, open text, JSON, exact text or disposable Python workspace.",
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["task", "contract"],
        "properties": {
            "task": {"type": "string"},
            "contract": {
                "oneOf": [
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["expected"],
                        "properties": {"expected": {"type": "string"}},
                    },
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": list(FIELDS),
                        "properties": FIELDS,
                    },
                ]
            },
        },
    },
}


WORKSPACE = SCHEMA["parameters"]["properties"]["contract"]["oneOf"][1]
CHILD = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "objective"],
    "oneOf": [
        {"required": ["expected"]},
        {"required": ["workspace"]},
        {"required": ["csv_row"]},
        {"required": ["deliverable"]},
    ],
    "properties": {
        "id": {"type": "string"},
        "objective": {"type": "string"},
        "category": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,47}$"},
        "dependencies": {"type": "array", "items": {"type": "string"}},
        "expected": {"type": "string"},
        "deliverable": {"enum": ["text", "json-object"],
                        "description": "Terminal text-only child. Never include with workspace, expected or csv_row."},
        "csv_row": {
            "type": "array",
            "minItems": 1,
            "maxItems": 128,
            "items": {"type": "string"},
        },
        "workspace": {"oneOf": [WORKSPACE, {"type": "object", "additionalProperties": False,
                       "required": ["project"], "properties": {"project": {"type": "string"}}}]},
    },
}
SCHEMA["parameters"]["properties"]["contract"]["oneOf"].append(
    {
        "type": "object",
        "additionalProperties": False,
        "required": ["tasks"],
        "properties": {
            "tasks": {"type": "array", "minItems": 1, "items": CHILD},
            "providers": {"type": "array", "minItems": 1, "items": {"type": "string"}},
            "joined": {"type": "string"},
            "parallel": {"type": "boolean"},
            "wait": {"type": "boolean"},
            "recover": {"type": "boolean"},
        },
    }
)


SCHEMA["parameters"]["properties"]["contract"]["oneOf"].append({
    "type": "object", "additionalProperties": False, "required": ["direct"],
    "properties": {"direct": {"type": "string", "minLength": 1}},
})


SCHEMA["parameters"]["properties"]["contract"]["oneOf"].append({
    "type": "object", "additionalProperties": False, "required": ["native"],
    "description": "Public native Hermes AGENTIC lifecycle; use with explicit --native invocation. Semantic acceptance remains UNVERIFIED unless independently checked.",
    "properties": {"native": {"enum": [True]}, "profile": {
        "type": "object", "additionalProperties": False,
        "required": ["capability", "task_class"],
        "description": "Task requirements only; Scheduler still requires matching trusted evidence.",
        "properties": {"capability": {"type": "string", "minLength": 1},
                       "task_class": {"type": "string", "minLength": 1}},
    }},
})


def register(ctx):
    from .delivery import main_allowed
    from .delivery import native_requested as delivery_native_requested
    from .native_entry import native_contract

    turns = {}
    host = False
    try:
        from agent import conversation_loop
    except ModuleNotFoundError as exc:
        if exc.name != "agent" or "run_agent" in sys.modules:
            raise
    else:
        from . import delivery

        turns = delivery.install(conversation_loop)
        host = True
    pending = {}
    native_turns = set()
    checked = {}
    lock = Lock()

    def observe(user_message, session_id, turn_id, parent_session_id="", **kw):
        if (
            not session_id
            or not turn_id
            or parent_session_id
            or not isinstance(user_message, str)
        ):
            return
        text = user_message.strip()
        if text.startswith(
            '[IMPORTANT: The user has invoked the "advanced-router-orc" skill,'
        ):
            from session_rules.turns import describe_skill_invocation

            text = describe_skill_invocation(text, separator=" ") or ""
        with lock:
            checked.pop(session_id, None)
            native_turns.difference_update({key for key in native_turns if key[0] == session_id})
            previous, expiry, _ = pending.pop(session_id, (None, 0, False))
            if delivery_native_requested(text):
                native_turns.add((session_id, turn_id))
                pending[session_id] = (turn_id, float("inf"), False)
                return
            if host:
                active_turn = turns.get((session_id, turn_id))
                if active_turn and not active_turn.bare:
                    pending[session_id] = (
                        turn_id,
                        active_turn.deadline,
                        active_turn.allow_main,
                    )
                return
            if text == COMMAND:
                pending[session_id] = ("waiting", monotonic() + 300, False)
            elif text.startswith(COMMAND + " ") or (
                previous == "waiting"
                and expiry > monotonic()
                and text
                and not text.startswith("/")
            ):
                pending[session_id] = (turn_id, monotonic() + 300, main_allowed(text))

    def check(tool_name, args, session_id="", turn_id="", tool_call_id="", **kw):
        if tool_name != TOOL:
            return
        logging.getLogger(__name__).info("Managed pre-tool: session=%s turn=%s call_present=%s",
                                         session_id, turn_id, bool(tool_call_id))
        with lock:
            active, expiry, allow_main = pending.pop(session_id, (None, 0, False))
            # Native CLI pre_llm hooks may omit user_message. The leased Host
            # bridge already authenticated this exact session/turn from input.
            bound = turns.get((session_id, turn_id)) if host else None
            if active is None and bound is not None and not bound.bare:
                active, expiry, allow_main = turn_id, bound.deadline, bound.allow_main
            if (
                not tool_call_id
                or not turn_id
                or active != turn_id
                or expiry <= monotonic()
            ):
                return {
                    "action": "block",
                    "message": "Explicit /advanced-router-orc required",
                }
            native_lane = (session_id, turn_id) in native_turns
            if (native_contract(args.get("contract"))) != native_lane:
                return {"action": "block", "message": "Native execution requires explicit --native invocation and native contract"}
            checked[session_id] = (
                tool_call_id,
                json.dumps(args, sort_keys=True),
                expiry,
                turn_id,
                allow_main,
            )

    def handle(args, session_id="", **kw):
        from approval.context import current_tool_call_id

        with lock:
            claim = checked.pop(session_id, None)
        if (
            not claim
            or claim[0] != current_tool_call_id()
            or claim[1] != json.dumps(args, sort_keys=True)
            or claim[2] <= monotonic()
            or kw.get("turn_origin")
        ):
            return json.dumps({"error": "No checked invocation"})
        try:
            if native_contract(args.get("contract")):
                from hermes_constants import get_hermes_home

                home = get_hermes_home().resolve()
                state = home / "advanced-router-runtime"
                state.mkdir(exist_ok=True)
                # Installed runtime modules are packaged beside this plugin.
                runtime = str(Path(__file__).resolve().parent / "runtime")
                if runtime not in sys.path:
                    sys.path.insert(0, runtime)
                from .native_entry import invoke
                from .native_inventory import prepare

                scheduler, bindings = prepare(home / "skills/model-routing-policy/registry.json",
                                              state / "router.db")
                if not bindings:
                    return json.dumps({"status": "BLOCKED", "acceptance": "NOT_EVALUATED",
                                       "reason": "No qualified native route binding with enforced rate evidence"})
                result = invoke(ctx.subagent_lifecycle, scheduler, bindings, args,
                                db_path=state / "router.db", session_id=session_id,
                                invocation_id=json.dumps([session_id, claim[3]]))
                return json.dumps(result)
            turn = turns.get((session_id, claim[3]))
            if turn is None:
                if host:
                    return json.dumps({"error": "No active Host turn"})
                return launch(
                    args, json.dumps([session_id, claim[3]]), allow_main=claim[4]
                )
            if turn.auto and set(args.get("contract", {})) == {"direct"}:
                turn.direct(args["contract"]["direct"])
                return json.dumps({"status": "main direct"})
            if "tasks" not in args.get("contract", {}):
                return json.dumps({"error": "Managed Host requires tasks schema"})
            turn.fingerprint = delivery.digest(claim[1])
            turn.invocation = json.loads(claim[1])
            try:
                result = launch(
                    args, json.dumps([session_id, claim[3]]), allow_main=turn.allow_main,
                    main_model=turn.main_model,
                )
            except OSError:
                turn.receipt = delivery.UNAVAILABLE
                raise
            turn.receipt = json.loads(result)
            return json.dumps({"status": "pending validation"})
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            subprocess.SubprocessError,
        ) as exc:
            return json.dumps(
                {"error": type(exc).__name__, "outcome": "UNKNOWN; do not replay"}
            )

    if host:
        def api_observer(outcome):
            def observe_request(**event):
                turn = turns.get((event.get("session_id"), event.get("turn_id")))
                if turn is not None:
                    turn.record_api(outcome, event)
            return observe_request

        ctx.register_hook("pre_api_request", api_observer("started"))
        ctx.register_hook("api_request_error", api_observer("error"))
        ctx.register_hook("post_api_request", api_observer("completed"))
    ctx.register_hook("pre_llm_call", observe)
    ctx.register_hook("pre_tool_call", check)
    ctx.register_tool(
        name=TOOL,
        toolset="advanced_router",
        schema=SCHEMA,
        handler=handle,
        strict_args=True,
        default_platforms=["desktop", "cli", "gui"],
    )


def native_retry_schedule(config):
    """Host policy only. Never run an SDK retry behind a managed send."""
    try:
        from agent.auxiliary_error_policy import same_provider_retry
        from agent.error_classifier import classify_api_error
        from agent.retry_utils import jittered_backoff
    except ImportError:
        return {}
    count = config.get("agent", {}).get("api_max_retries", 3)
    if type(count) is not int or count <= 1:
        return {}
    schedule = {}
    for status in (500, 503):
        error = RuntimeError(f"HTTP {status}")
        error.status_code = status  # type: ignore[attr-defined]
        verdict = classify_api_error(error, provider="custom", base_url=BASE)
        if same_provider_retry(verdict):
            schedule[str(status)] = [jittered_backoff(i) for i in range(1, count)]
    return schedule


def launch(args, origin, *, allow_main=False, main_model=None):
    from hermes_cli.config import get_env_value, load_config
    from hermes_constants import get_hermes_home

    home = get_hermes_home().resolve()
    config = load_config()
    model = config["model"]
    selected = model.get("default") if main_model is None else main_model
    # This explicitly named credential binds the Worker to BASE, independently
    # of the session Main provider. Never borrow an unrelated Main credential.
    key = os.environ.get(KEY) or get_env_value(KEY)
    if not key and model.get("base_url") == BASE:
        if model.get("provider") == "cli-proxy" and model.get("key_env") == KEY:
            key = get_env_value(KEY)
        elif model.get("provider") == "custom":
            from hermes_cli.runtime_provider import resolve_runtime_provider

            runtime = resolve_runtime_provider(
                requested="custom", explicit_base_url=BASE, target_model=selected
            )
            if runtime.get("base_url") == BASE:
                key = runtime.get("api_key")
    if not isinstance(key, str) or not key.strip():
        return json.dumps({"error": "Configured local proxy unavailable"})
    state = home / "advanced-router-runtime"
    state.mkdir(exist_ok=True)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    selected = model.get("default") if main_model is None else main_model
    if isinstance(selected, str) and selected.strip():
        env["ROUTER_MAIN_MODEL"] = selected
    env["ROUTER_ALLOW_MAIN"] = "1" if allow_main else "0"
    env["ROUTER_ORIGIN"] = origin
    if args.get("contract", {}).get("recover") is True:
        env["ROUTER_NATIVE_RETRY"] = json.dumps(native_retry_schedule(config))
    env[KEY] = key
    env["HERMES_HOME"] = str(home)
    env["HERMES_ROUTER_DB"] = str(state / "router.db")
    worker = Path(__file__).with_name("worker.py")
    with tempfile.TemporaryDirectory(dir=state) as work:
        proc = subprocess.run(
            [sys.executable, "-IB", str(worker)],
            cwd=work,
            env=env,
            input=json.dumps(args),
            text=True,
            capture_output=True,
            check=False,
            timeout=395,
        )
        if proc.returncode:
            return json.dumps(
                {"error": "Worker failed; dispatch UNKNOWN; do not replay"}
            )
        return json.dumps(json.loads(proc.stdout), allow_nan=False)
