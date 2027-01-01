"""Hermes 1.1.1 Host bridge. Never import the Worker into the Host."""

import hashlib
import json
import logging
import math
import re
import sqlite3
from contextlib import closing
from contextvars import ContextVar
from functools import wraps
from threading import Lock
from time import monotonic

UNAVAILABLE = "MANAGED_EXECUTION_UNAVAILABLE"
UNKNOWN = "MANAGED_EXECUTION_UNKNOWN"
COMMAND = "/advanced-router-orc"
TOOL = "advanced_router_run"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def validate(path, run, fingerprint, receipt, invocation=None):
    """One read snapshot. No creation, recovery, approval, or retry here."""
    with closing(
        sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)
    ) as db:
        db.execute("BEGIN")
        row = db.execute(
            "SELECT fingerprint,report FROM host_runs WHERE run=?", (run,)
        ).fetchone()
        if not row or row[0] != fingerprint or not row[1]:
            return UNKNOWN
        report = json.loads(row[1])
        if (
            report
            != {
                k: v
                for k, v in receipt.items()
                if k not in ("proxy_http", "proxy_model")
            }
            or report["run_id"] != run
        ):
            return UNKNOWN
        if db.execute(
            "SELECT 1 FROM quota_reservations WHERE run_id=? AND status NOT IN ('RELEASED','CONSUMED')",
            (run,),
        ).fetchone():
            return UNKNOWN
        if report["status"] == "UNKNOWN":
            return UNKNOWN
        if report["status"] != "SUCCEEDED":
            return UNAVAILABLE
        if report.get("parent_request_id") != run:
            return UNKNOWN
        # A managed grant is debited for model calls AND authorized tools.
        remaining = dict(
            db.execute("SELECT grant_id,calls_used FROM grants WHERE run_id=?", (run,))
        )
        sends = db.execute(
            "SELECT s.reservation,s.task,q.model_id,g.provider,q.quota_identity,q.status,p.rejected,q.dispatched_at,s.grant_id FROM managed_sends s\n JOIN quota_reservations q ON s.reservation=q.id AND q.run_id=s.run\n JOIN grants g ON s.grant_id=g.grant_id AND g.run_id=s.run AND g.model_id=q.model_id AND g.quota_identity=q.quota_identity\n JOIN pool_calls p ON p.reservation=q.id AND p.pool=q.quota_identity\n WHERE s.run=? AND g.calls_used BETWEEN 1 AND g.max_calls AND p.finished IS NOT NULL",
            (run,),
        ).fetchall()
        receipts = dict(db.execute(
            "SELECT r.reservation,r.status FROM managed_receipts r "
            "JOIN managed_sends s ON s.reservation=r.reservation WHERE s.run=?", (run,)
        )) if db.execute("SELECT 1 FROM sqlite_master WHERE name='managed_receipts'").fetchone() else {}
        total = db.execute(
            "SELECT count(*) FROM managed_sends WHERE run=?", (run,)
        ).fetchone()[0]
    outputs = report["task_outputs"]
    if invocation is not None:
        if digest(json.dumps(invocation, sort_keys=True)) != fingerprint:
            return UNKNOWN
        contract = invocation.get("contract", {})
        if "joined" in contract:
            required = [[task["id"], outputs[task["id"]]["content"].strip()
                         if isinstance(task.get("expected"), str)
                         else outputs[task["id"]]["content"]]
                        for task in contract["tasks"]]
            if (report.get("joined_parts") != required
                    or report.get("joined_output") != contract["joined"]
                    or "\n".join(part for _, part in required) != contract["joined"]):
                return UNKNOWN
    if (
        not outputs
        or len(outputs) != report["task_count"]
        or len(sends) != total
        or total != report["model_calls"]
    ):
        return UNKNOWN
    evidence = {rid: rest for rid, *rest in sends}
    results = []
    for task, out in outputs.items():
        attempts = out["attempts"]
        for attempt in attempts:
            if not attempt["adapter_invoked"]:
                continue
            if (
                attempt["run_id"] != run
                or attempt["task_id"] != task
                or attempt["grant_consumed"] is not True
            ):
                return UNKNOWN
            data = evidence.pop(attempt["reservation_id"])
            if data[:4] != [
                task,
                attempt["selected_model"],
                attempt["provider"],
                attempt["quota_identity"],
            ]:
                return UNKNOWN
            status, rejected, dispatched, grant = data[4:]
            remaining[grant] -= 1 + len(attempt.get("tools", []))
            if status == "RELEASED":
                if (
                    not rejected
                    or attempt["invocation_outcome"] != "REJECTED_BEFORE_START"
                ):
                    return UNKNOWN
            elif (
                status != "CONSUMED"
                or rejected
                or not dispatched
                or not (
                    attempt["invocation_outcome"] == "COMPLETED_SUCCESSFULLY"
                    or (
                        attempt["invocation_outcome"] == "FAILED"
                        and attempt.get("failure_category") == "provider_server_error"
                        and attempt.get("managed_receipt") is True
                        and attempt.get("http_status") in (500, 503)
                        and receipts.get(attempt["reservation_id"]) == attempt["http_status"]
                    )
                )
            ):
                return UNKNOWN
        last = attempts[-1]
        if (
            not last["adapter_invoked"]
            or last["invocation_outcome"] != "COMPLETED_SUCCESSFULLY"
            or any(
                out[k] != last[k]
                for k in (
                    "reservation_id",
                    "selected_model",
                    "provider",
                    "quota_identity",
                    "execution_mode",
                )
            )
            or last["execution_outcome"] != "succeeded"
        ):
            return UNKNOWN
        content = out["content"]
        if not isinstance(content, str) or not content.strip():
            return UNKNOWN
        results.append(content)
    if evidence or any(remaining.values()):
        return UNKNOWN
    joined = report.get("joined_output")
    if joined is not None:
        parts = report.get("joined_parts")
        if (report.get("parent_accepted") is not True or not isinstance(joined, str)
                or not isinstance(parts, list) or len(parts) != len(outputs)):
            return UNKNOWN
        seen = set()
        for item in parts:
            if not isinstance(item, list) or len(item) != 2:
                return UNKNOWN
            task, part = item
            if not isinstance(task, str) or task in seen or task not in outputs:
                return UNKNOWN
            raw = outputs[task]["content"]
            if not isinstance(part, str) or part not in (raw, raw.strip()):
                return UNKNOWN
            seen.add(task)
        if joined != "\n".join(part for task, part in parts):
            return UNKNOWN
        return joined
    return "\n".join(results)


class Turn:
    def __init__(self, agent, sid, tid, db):
        self.agent = agent
        self.main_model = getattr(agent, "model", None)
        self.key = (sid, tid)
        self.run = digest(json.dumps([sid, tid]))
        self.db = db
        self.fingerprint = None
        self.invocation = None
        self.receipt = None
        self.answer = None
        self.started = monotonic()
        self.deadline = self.started + 480
        self.auto = False
        self.bare = False

    def record_api(self, outcome, event):
        """Observe API-level native Main events, not stream retries or exhaustion.

        Native error hooks precede recovery/backoff; timing describes the API
        attempt only. Missing wait/Retry-After evidence is not inferred from gaps.
        """
        request = event.get('api_request_id')
        if self.bare or not isinstance(request, str) or not request:
            return
        usage = event.get('usage') or {}
        if not isinstance(usage, dict):
            usage = {}
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db)) as db, db:
            # Serialize additive inspection/migration with other observer writers.
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS native_api('
                       'run TEXT,request TEXT,model TEXT,provider TEXT,retry_count INTEGER,'
                       'outcome TEXT,status INTEGER,input_tokens INTEGER,output_tokens INTEGER,'
                       'duration REAL,observed TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(run,request))')
            # Keep the old one-row projection for existing readers, but never
            # overwrite the event stream: native retries can reuse request IDs.
            db.execute('CREATE TABLE IF NOT EXISTS native_api_events('
                       'id INTEGER PRIMARY KEY,run TEXT,request TEXT,model TEXT,provider TEXT,'
                       'retry_count INTEGER,outcome TEXT,status INTEGER,input_tokens INTEGER,'
                       'output_tokens INTEGER,duration REAL,observed TEXT DEFAULT CURRENT_TIMESTAMP)')
            columns = {row[1] for row in db.execute('PRAGMA table_info(native_api_events)')}
            metadata_types = {'error_type': 'TEXT', 'reason': 'TEXT', 'retryable': 'INTEGER',
                              'max_retries': 'INTEGER', 'started_at': 'REAL', 'ended_at': 'REAL'}
            for name, declaration in metadata_types.items():
                if name not in columns:
                    db.execute(f'ALTER TABLE native_api_events ADD COLUMN {name} {declaration}')
            error = event.get('error')
            error_type = error.get('type') if isinstance(error, dict) else None
            # Class identifiers only; never stringify exceptions or retain messages.
            if not isinstance(error_type, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,95}', error_type):
                error_type = None
            reason = event.get('reason')
            # Native classifier codes, not arbitrary provider/plugin error prose.
            reasons = {'auth', 'auth_permanent', 'billing', 'rate_limit', 'upstream_rate_limit',
                       'upstream_blocked', 'region_blocked', 'overloaded', 'server_error', 'timeout',
                       'ssl_cert_verification', 'context_overflow', 'payload_too_large', 'image_too_large',
                       'image_corrupt', 'model_not_found', 'provider_policy_blocked', 'data_policy_denied',
                       'content_policy_blocked', 'guardrail_blocked', 'model_entitlement',
                       'incomplete_response', 'format_error', 'role_alternation', 'invalid_encrypted_content',
                       'multimodal_tool_content_unsupported', 'reasoning_mandatory', 'reasoning_configuration',
                       'thinking_signature', 'long_context_tier', 'oauth_long_context_beta_forbidden',
                       'llama_cpp_grammar_pattern', 'unknown'}
            reason = reason if isinstance(reason, str) and reason in reasons else None
            retryable = event.get('retryable')
            retryable = int(retryable) if type(retryable) is bool else None
            maximum = event.get('max_retries')
            maximum = maximum if type(maximum) is int and 0 <= maximum <= 2**63 - 1 else None
            times = []
            for key in ('started_at', 'ended_at'):
                value = event.get(key)
                times.append(value if type(value) in (int, float) and 0 <= value < 1e308
                             and math.isfinite(value) else None)
            db.execute('INSERT INTO native_api_events(run,request,model,provider,retry_count,outcome,status,'
                       'input_tokens,output_tokens,duration,error_type,reason,retryable,max_retries,started_at,ended_at) '
                       'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (self.run, digest(request), event.get('model'), event.get('provider'),
                        event.get('retry_count'), outcome, event.get('status_code'),
                        usage.get('input_tokens', usage.get('prompt_tokens')),
                        usage.get('output_tokens', usage.get('completion_tokens')), event.get('api_duration'),
                        error_type, reason, retryable, maximum, *times))
            db.execute('INSERT INTO native_api(run,request,model,provider,retry_count,outcome,status,'
                       'input_tokens,output_tokens,duration) VALUES(?,?,?,?,?,?,?,?,?,?) '
                       'ON CONFLICT(run,request) DO UPDATE SET outcome=excluded.outcome,'
                       'status=excluded.status,input_tokens=excluded.input_tokens,'
                       'output_tokens=excluded.output_tokens,duration=excluded.duration '
                       "WHERE native_api.outcome='started' AND excluded.outcome!='started'",
                       (self.run, digest(request), event.get('model'), event.get('provider'),
                        event.get('retry_count'), outcome, event.get('status_code'),
                        usage.get('input_tokens', usage.get('prompt_tokens')),
                        usage.get('output_tokens', usage.get('completion_tokens')), event.get('api_duration')))

    def direct(self, text):
        """One Host response, never a substitute for an attempted Worker run."""
        if (not self.auto or self.answer is not None or self.fingerprint is not None
                or self.receipt is not None or monotonic() >= self.deadline
                or not isinstance(text, str) or not text.strip() or not self.main_model):
            return UNAVAILABLE
        self.answer = UNKNOWN
        duration = monotonic() - self.started
        attempt = {"role": "main_direct", "selected_model": self.main_model,
                   "execution_mode": "MAIN", "duration_s": duration,
                   "token_usage": "UNKNOWN", "execution_outcome": "succeeded",
                   "acceptance_outcome": "UNVERIFIED"}
        report = {"run_id": self.run, "status": "UNVERIFIED", "duration_s": duration,
                  "task_outputs": {"direct": {"attempts": [attempt], "status": "UNVERIFIED"}}}
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS host_runs(run TEXT PRIMARY KEY, fingerprint TEXT, report TEXT, context TEXT)")
            if not db.execute("INSERT OR IGNORE INTO host_runs VALUES(?,?,?,?)",
                              (self.run, digest(text), json.dumps(report),
                               json.dumps({"classes": {"direct": "simple"}, "main_model": self.main_model}))).rowcount:
                return UNKNOWN
            db.execute("CREATE TABLE IF NOT EXISTS host_delivery(run TEXT PRIMARY KEY, output_hash TEXT, validated_at TEXT)")
            db.execute("INSERT INTO host_delivery VALUES(?,?,CURRENT_TIMESTAMP)", (self.run, digest(text)))
        self.answer = text
        return text

    def finish(self, **kw):
        if self.answer is None:
            self.answer = UNKNOWN
            try:
                if self.fingerprint is None or self.receipt == UNAVAILABLE:
                    self.answer = UNAVAILABLE
                elif self.receipt and monotonic() < self.deadline:
                    if self.invocation is None:
                        return self.answer
                    value = validate(self.db, self.run, self.fingerprint, self.receipt,
                                     self.invocation)
                    if isinstance(value, str) and value.strip():
                        if value not in (UNKNOWN, UNAVAILABLE):
                            # Record eligibility, not an unobservable UI acknowledgement.
                            with (
                                closing(
                                    sqlite3.connect(
                                        self.db.as_uri() + "?mode=rw",
                                        uri=True,
                                        timeout=1,
                                    )
                                ) as db,
                                db,
                            ):
                                db.execute(
                                    "CREATE TABLE IF NOT EXISTS host_delivery(run TEXT PRIMARY KEY, output_hash TEXT, validated_at TEXT)"
                                )
                                db.execute(
                                    "INSERT OR IGNORE INTO host_delivery VALUES(?,?,CURRENT_TIMESTAMP)",
                                    (self.run, digest(value)),
                                )
                                if db.execute(
                                    "SELECT output_hash FROM host_delivery WHERE run=?",
                                    (self.run,),
                                ).fetchone() != (digest(value),):
                                    return UNKNOWN
                        self.answer = value
            except Exception:  # noqa: BLE001 -- no exception may restore the Host text
                self.answer = UNKNOWN
        return self.answer


def main_allowed(text):
    return isinstance(text, str) and text.split(maxsplit=2)[:2] == [COMMAND, "--allow-main"]


def invocation_text(value):
    """Normalize only the native Hermes Skill envelope, not arbitrary content."""
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if value.startswith('[IMPORTANT: The user has invoked the "advanced-router-orc" skill,'):
        from session_rules.turns import describe_skill_invocation

        return describe_skill_invocation(value, separator=" ") or ""
    return value


def native_requested(value):
    """Natural-language opt-in uses native delivery; explicit legacy flags do not."""
    parts = invocation_text(value).split(maxsplit=2)
    if len(parts) < 2 or parts[0] != COMMAND:
        return False
    return parts[1] == '--native' or not parts[1].startswith('--')


def explicit(value):
    if not isinstance(value, str):
        return False
    value = value.strip()
    return value.split(maxsplit=1)[:1] == [COMMAND] or value.startswith(
        '[IMPORTANT: The user has invoked the "advanced-router-orc" skill,'
    )


def nested_names(data):
    """Read the Host's JSON-string-compatible deferred calls envelope."""
    if not isinstance(data, dict) or set(data) != {"calls"}:
        return []
    calls = data["calls"]
    if isinstance(calls, str):
        calls = json.loads(calls)
    if not isinstance(calls, list):
        return []
    return [entry["name"] for entry in calls]


def schema_discovery(message):
    """Permit only metadata lookup for this tool, never arbitrary discovery."""
    try:
        (call,) = message.tool_calls
        args = call.function.arguments
        args = json.loads(args) if isinstance(args, str) else args
        if call.function.name == "tool_describe":
            return args == {"names": [TOOL]}
        if call.function.name == "tool_search":
            return (isinstance(args, dict) and not args.keys() - {"queries", "limit"}
                    and args.get("queries") == [TOOL]
                    and type(args.get("limit", 1)) is int
                    and args.get("limit", 1) == 1)
    except (ValueError, TypeError, AttributeError):
        pass
    return False


def install(loop):
    """Bind once to the leased conversation, not to a disposable ToolRegistry entry."""
    # Re-registering the tool does not replace an in-flight gate.
    if hasattr(loop, "_router_turns"):
        return loop._router_turns
    from agent.message_metadata import append_message
    from hermes_constants import get_hermes_home

    active = ContextVar("advanced_router_turn", default=None)
    turns = {}
    lock = Lock()
    original = loop.run_conversation
    held = loop.held_stream_transforms
    tools = loop.run_tool_round

    def snapshot():
        turn = active.get()
        return (turn.finish, *held()) if turn else held()

    @wraps(tools)
    def tool_round(agent, **kw):
        turn = active.get()
        if not turn or agent is not turn.agent:
            return tools(agent, **kw)
        msg = kw["assistant_message"]
        logging.getLogger("agent.advanced_router").info(
            "Managed round run=%s kinds=%s discovery=%s", turn.run,
            [c.function.name if c.function.name in (TOOL, "tool_call", "tool_search", "tool_describe")
             else "other" for c in msg.tool_calls], schema_discovery(msg))
        msg.content = ""
        if (schema_discovery(msg) and turn.fingerprint is None
                and getattr(turn, "discoveries", 0) < 2):
            turn.discoveries = getattr(turn, "discoveries", 0) + 1
            return tools(agent, **kw)
        # Only one managed call. No implicit delegation or mixed batches.
        names = [call.function.name for call in msg.tool_calls]
        logging.getLogger(__name__).info("Managed tool round: names=%s discoveries=%s", names,
                                         getattr(turn, "discoveries", 0))
        if names == ["tool_call"]:
            try:
                args = msg.tool_calls[0].function.arguments
                data = json.loads(args) if isinstance(args, str) else args
                if nested_names(data) == [TOOL]:
                    names = [TOOL]
            except (ValueError, TypeError, KeyError):
                pass
        if names != [TOOL]:
            from agent.turn_tool_round import ToolRoundVerdict

            verdict = ToolRoundVerdict(
                action="break",
                **{
                    k: kw[k]
                    for k in (
                        "messages",
                        "conversation_history",
                        "active_system_prompt",
                        "compression_attempts",
                        "final_response",
                        "failed",
                        "_turn_exit_reason",
                        "truncated_tool_call_retries",
                        "current_turn_user_idx",
                    )
                },
            )
        else:
            verdict = tools(agent, **kw)
        logging.getLogger(__name__).info("Managed tool verdict: action=%s", getattr(verdict, "action", None))
        verdict.action = "break"
        verdict.final_response = turn.finish()
        append_message(
            verdict.messages, {"role": "assistant", "content": verdict.final_response}
        )
        return verdict

    # A bare activation belongs only to the same cached agent, never a re-opened session.
    @wraps(original)
    def bound(agent, user_message, *args, **kw):
        sid = agent.session_id
        prior = getattr(agent, "_router_waiting", None)
        agent._router_waiting = None
        text = kw.get("persist_user_message") or user_message
        follow = (
            prior
            and prior[0] == sid
            and monotonic() < prior[1]
            and isinstance(text, str)
            and text.strip()
            and not text.strip().startswith("/")
        )
        if native_requested(text):
            # Public lifecycle delivery belongs to the native parent. The legacy
            # fixture output-replacement gate must not intercept this lane.
            clear = active.set(None)
            try:
                return original(agent, user_message, *args, **kw)
            finally:
                active.reset(clear)
        if not (explicit(user_message) or explicit(text) or follow):
            clear = active.set(None)
            try:
                return original(agent, user_message, *args, **kw)
            finally:
                active.reset(clear)
        if isinstance(text, str) and text.strip().startswith(
            '[IMPORTANT: The user has invoked the "advanced-router-orc" skill,'
        ):
            from session_rules.turns import describe_skill_invocation

            text = describe_skill_invocation(text, separator=" ") or ""
        bare = isinstance(text, str) and text.strip() == COMMAND
        if bare:
            agent._router_waiting = (sid, monotonic() + 300)
        tid = getattr(agent, "_relay_pending_turn_id", None)
        if not sid or not tid:
            return {"final_response": UNAVAILABLE, "messages": [], "failed": True}
        turn = Turn(
            agent,
            sid,
            tid,
            get_hermes_home().resolve() / "advanced-router-runtime/router.db",
        )
        turn.bare = bare
        turn.allow_main = main_allowed(text)
        parts = text.split(maxsplit=3) if isinstance(text, str) else []
        turn.auto = (parts[:2] == [COMMAND, "--auto"] and len(parts) >= 3) or (
            parts[:3] == [COMMAND, "--allow-main", "--auto"] and len(parts) == 4
        )
        with lock:
            if turn.key in turns:
                return {"final_response": UNKNOWN, "messages": [], "failed": True}
            turns[turn.key] = turn
        token = active.set(turn)
        # Disable unsolicited commentary and TTS; native held-stream guards durable text.
        muted = {
            name: getattr(agent, name)
            for name in (
                "stream_delta_callback",
                "interim_assistant_callback",
                "reasoning_callback",
                "thinking_callback",
                "step_callback",
            )
            if hasattr(agent, name)
        }
        for name in muted:
            setattr(agent, name, None)
        if len(args) > 3:
            args = (*args[:3], None, *args[4:])
        else:
            kw["stream_callback"] = None
        try:
            result = original(agent, user_message, *args, **kw)
            logging.getLogger("agent.advanced_router").info(
                "Managed end run=%s discoveries=%s invoked=%s receipt=%s failed=%s",
                turn.run, getattr(turn, "discoveries", 0), turn.fingerprint is not None,
                turn.receipt is not None, bool(result.get("failed")))
            answer = turn.finish()
            result.update(
                final_response=answer,
                pre_transform_response=None,
                response_transformed=True,
            )
            if answer in (UNKNOWN, UNAVAILABLE):
                result["failed"] = True
            if result.get("error"):
                result["error"] = answer
            return result
        except Exception:  # noqa: BLE001 -- adapter failure must terminate this turn
            return {"final_response": UNKNOWN, "messages": [], "failed": True}
        finally:
            for name, callback in muted.items():
                setattr(agent, name, callback)
            agent._held_transforms = ()
            agent._hold_stream = False
            active.reset(token)
            with lock:
                turns.pop(turn.key, None)

    loop.held_stream_transforms = snapshot
    loop.run_tool_round = tool_round
    loop.run_conversation = bound
    loop._router_turns = turns
    return turns