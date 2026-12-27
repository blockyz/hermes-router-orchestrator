"""CLIProxyAPI Production Adapter.

Concrete :class:`ExecutionAdapter` for the CLIProxyAPI OpenAI-compatible provider
boundary (default ``http://127.0.0.1:8317/v1``). This adapter executes *exactly*
the selected route (model) -- it does NOT select routes (the Scheduler is the
sole route-selection authority). It implements the adapter contract from
``orchestrator.lifecycle``:

- ``invoke(task, reservation_id)`` returns an :class:`InvocationResult` and does
  not raise for expected failures (it signals them via ``outcome``).
- ``confirm_start(invocation_id)`` returns CONFIRMED / REJECTED / AMBIGUOUS and
  does not raise.

Responsibilities:
- request construction (model, messages, tools, streaming, max tokens)
- authentication injection (Bearer token) without ever exposing it in logs/
  error messages/evidence
- request timeout and cancellation
- streaming (SSE) and non-streaming response handling
- response parsing and usage extraction (ACTUAL / ESTIMATED / UNKNOWN)
- HTTP/provider error classification: 429 + Retry-After, 5xx, context
  overflow, malformed response, auth, quota, network
- start confirmation

The HTTP transport is pluggable (:class:`HttpClient`) so the adapter can be
verified against a deterministic local mock server without touching the live
provider. The default transport uses only the standard library (urllib).
"""
from __future__ import annotations

import http.client
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.request
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from .lifecycle import (
    ConfirmationResult,
    DefinitivePreDispatchError,
    ExecutionAdapter,
    InvocationOutcome,
    InvocationResult,
)
from .results import FailureCategory

# ---------------------------------------------------------------------------
# Time helper
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


# ---------------------------------------------------------------------------
# Error classification
# ---------------------------------------------------------------------------

class ProviderError(Exception):
    """Base provider/transport error with a stable classification."""

    error_class: str = "provider_error"
    retryable: bool = False

    def __init__(self, message: str, retry_after: float | None = None,
                 http_status: int | None = None):
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after
        self.http_status = http_status


class RateLimitError(ProviderError):
    error_class = "rate_limited"
    retryable = True


class QuotaExhaustedError(ProviderError):
    error_class = "quota_exhausted"
    retryable = False


class AuthenticationError(ProviderError):
    error_class = "authentication"
    retryable = False


class ContextOverflowError(ProviderError):
    error_class = "context_overflow"
    retryable = False


class MalformedResponseError(ProviderError):
    error_class = "malformed_response"
    retryable = False


class ProviderServerError(ProviderError):
    error_class = "provider_server"
    retryable = True


class NetworkError(ProviderError):
    """Connection-level failure (before send). The request did not go out."""
    error_class = "network_error"
    retryable = False


class ProviderTimeoutError(ProviderError):
    """Timeout: the request may or may not have been sent (ambiguous)."""
    error_class = "timeout"
    retryable = False


# ---------------------------------------------------------------------------
# Usage evidence
# ---------------------------------------------------------------------------

class UsageAccounting(str, Enum):
    ACTUAL = "ACTUAL"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


@dataclass
class UsageEvidence:
    """Provider usage evidence.

    ACTUAL is only set when the provider explicitly returned usage. A missing
    usage field is UNKNOWN (never zero, never estimated by guessing).
    """
    accounting: str = UsageAccounting.UNKNOWN.value
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    source: str = "none"
    confidence: str = "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "accounting": self.accounting,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "source": self.source,
            "confidence": self.confidence,
        }


# ---------------------------------------------------------------------------
# HTTP transport
# ---------------------------------------------------------------------------

@dataclass
class HttpResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))

    def text(self) -> str:
        return self.body.decode("utf-8")


class HttpClient:
    """Minimal HTTP POST transport. Replace for deterministic testing."""

    def post(self, url: str, headers: dict[str, str], body: bytes,
             timeout_s: float) -> HttpResponse:
        raise NotImplementedError


class ManagedTransport(HttpClient):
    """Worker-only final send gate. Parallel adapter forks share this object."""

    def __init__(self, wire, db, endpoint):
        if not callable(getattr(wire, "post", None)):
            raise TypeError("Managed transport unavailable")
        self._wire = wire
        self._db = db
        self._endpoint = endpoint
        self._local = threading.local()
        self.receipt_failed = threading.Event()

    @contextmanager
    def authorized(self, run, task, reservation, route, grant, budget):
        if (not reservation or not task or budget["grant_id"] != grant
                or budget["selected_model"] != route["selected_model"]
                or budget["execution_mode"] != route["execution_mode"]
                or getattr(self._local, "permit", None) is not None):
            raise DefinitivePreDispatchError(reason="Invalid managed authorization")
        self._local.permit = (run, task, reservation, dict(route), grant, dict(budget))
        try:
            yield
        finally:
            self._local.permit = None

    def post(self, url, headers, body, timeout_s):
        from router.intelligence import current, denied
        from router.liveness import _unique

        permit = getattr(self._local, "permit", None)
        self._local.permit = None
        if not permit or url != self._endpoint:
            raise DefinitivePreDispatchError(reason="No managed send authorization")
        run, task, reservation, route, grant, budget = permit
        model = route["selected_model"]
        provider = route["provider"]
        request = json.loads(body, object_pairs_hook=_unique)
        if (request.get("model") != model or type(request.get("max_tokens")) is not int
                or not 0 < request["max_tokens"] <= budget["max_output_tokens"]):
            raise DefinitivePreDispatchError(reason="Managed payload mismatch")
        with closing(sqlite3.connect(self._db)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT q.idempotency_key FROM quota_reservations q "
                "JOIN pool_calls p ON p.reservation=q.id AND p.pool=q.quota_identity "
                "JOIN grants g ON g.run_id=q.run_id AND g.model_id=q.model_id "
                "AND g.quota_identity=q.quota_identity "
                "WHERE q.id=? AND q.run_id=? AND q.model_id=? AND q.quota_identity=? "
                "AND q.status='RESERVED' AND q.dispatched_at IS NOT NULL AND p.finished IS NULL "
                "AND g.grant_id=? AND g.provider=? AND g.status='active' "
                "AND julianday(g.expires_at)>julianday('now') AND g.calls_used BETWEEN 1 AND g.max_calls "
                "AND g.tool_invocations_used >= ? AND g.max_output_tokens >= ?",
                (reservation, run, model, route["quota_identity"], grant, provider,
                 budget["tool_invocations_used"], request["max_tokens"]),
            ).fetchone()
            if not row or denied(current(conn)[1], model, provider):
                raise DefinitivePreDispatchError(reason="Managed claim or grant unavailable")
            # Persist permission expenditure before I/O. A crash here is uncertain,
            # never evidence that the same reservation can be sent again.
            conn.execute(
                "CREATE TABLE IF NOT EXISTS managed_sends("
                "reservation TEXT PRIMARY KEY, run TEXT, task TEXT, grant_id TEXT)"
            )
            if row[0] != f"{run}:{task}" and not conn.execute(
                "SELECT 1 FROM managed_sends WHERE run=? AND task=? "
                "AND 'recovery/' || reservation=?", (run, task, row[0])
            ).fetchone():
                raise DefinitivePreDispatchError(reason="Managed task mismatch")
            if not conn.execute(
                "INSERT OR IGNORE INTO managed_sends VALUES(?,?,?,?)",
                (reservation, run, task, grant),
            ).rowcount:
                raise RuntimeError("Managed send already fenced; outcome uncertain")
            from router.liveness import live, snapshot
            state = snapshot()
            if (not live(state, provider, model) or state.get("bindings", {}).get(model) != route["quota_identity"]
                    or state.get("overlay") != current(conn)[1]):
                raise DefinitivePreDispatchError(reason="Route changed before send")
            conn.execute("CREATE TABLE IF NOT EXISTS invocation_receipts("
                         "reservation TEXT PRIMARY KEY,run TEXT,task TEXT,model TEXT,provider TEXT,"
                         "fenced_at TEXT,received_at TEXT,http_status INTEGER)")
            conn.execute("INSERT INTO invocation_receipts VALUES(?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'),NULL,NULL)",
                         (reservation, run, task, model, provider))
        response = self._wire.post(url, headers, body, timeout_s)
        try:
            with closing(sqlite3.connect(self._db)) as conn, conn:
                if conn.execute("UPDATE invocation_receipts SET received_at=strftime('%Y-%m-%dT%H:%M:%fZ','now'),"
                                "http_status=? WHERE reservation=? AND received_at IS NULL",
                                (response.status_code, reservation)).rowcount != 1:
                    raise sqlite3.IntegrityError("Receipt missing")
        except sqlite3.Error:
            self.receipt_failed.set()
        return response


class UrllibHttpClient(HttpClient):
    """Standard-library HTTP POST transport."""

    def post(self, url: str, headers: dict[str, str], body: bytes,
             timeout_s: float) -> HttpResponse:
        req = urllib.request.Request(url, data=body, method="POST")
        for key, value in headers.items():
            req.add_header(key, value)
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                return HttpResponse(resp.status, dict(resp.headers), resp.read())
        except urllib.error.HTTPError as e:
            # A non-2xx response is still a complete response.
            try:
                body_bytes = e.read()
            except (OSError, ValueError):
                body_bytes = b""
            return HttpResponse(e.code, dict(e.headers or {}), body_bytes)
        except urllib.error.URLError as e:
            if isinstance(e.reason, ConnectionRefusedError):
                raise NetworkError("Connection refused") from e
            raise ProviderTimeoutError("Uncertain transport outcome") from e
        except TimeoutError:
            raise ProviderTimeoutError("request timed out")


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------

class CliProxyApiAdapter(ExecutionAdapter):
    """Production adapter for the CLIProxyAPI OpenAI-compatible boundary.

    Execute exactly the selected route. Does not select routes, does not
    retry, and never logs credentials.
    """

    def __init__(self,
                 base_url: str,
                 api_key: str | None = None,
                 model_id: str | None = None,
                 timeout_s: float = 120.0,
                 stream: bool = False,
                 http_client: HttpClient | None = None,
                 default_max_tokens: int = 4096,
                 api_key_env: str = "HERMES_PROVIDER_CLI_PROXY_API_KEY", *,
                 require_managed: bool = False):
        if require_managed and not isinstance(http_client, ManagedTransport):
            raise PermissionError("Missing mandatory managed transport")
        self.base_url = (base_url or "http://127.0.0.1:8317/v1").rstrip("/")
        self._api_key = api_key
        self._api_key_env = api_key_env
        self.model_id = model_id
        self.provider: str | None = None
        self.timeout_s = timeout_s
        self.stream = stream
        self.http_client = http_client if http_client is not None else UrllibHttpClient()
        self._managed = http_client if isinstance(http_client, ManagedTransport) else None
        self.default_max_tokens = default_max_tokens
        self._last_results: dict[str, InvocationResult] = {}
        self.conversation: Any = None
        self.output_limit: int | None = None
        self._started: dict[str, bool] = {}
        self._lock = threading.Lock()
        self._owner_run_id: str | None = None
        self._bound = False

    def fork(self, run_id: str):
        """Separate route and conversation state; host transport must support concurrent POSTs."""
        if self._managed is not None and self.http_client is not self._managed:
            raise PermissionError("Managed transport changed")
        child = CliProxyApiAdapter(self.base_url, self._api_key, self.model_id, self.timeout_s,
                                   self.stream, self.http_client, self.default_max_tokens, self._api_key_env,
                                   require_managed=self._managed is not None)
        child.bind_runtime(run_id)
        return child

    def bind_runtime(self, run_id: str) -> None:
        self.claim(run_id)
        with self._lock:
            if self._bound:
                raise PermissionError("Adapter already assigned to a runtime")
            self._bound = True

    def claim(self, run_id: str) -> None:
        """Assert exclusive ownership for a single RequestRuntime.

        A ``CliProxyApiAdapter`` carries mutable request-scoped state
        (``conversation``, ``output_limit``, selected route) that must not leak
        across requests. A fresh adapter must be constructed per approval.
        Re-claiming the same run identity is idempotent; a different run
        identity on a shared adapter is a clear ownership violation.
        """
        with self._lock:
            if self._owner_run_id is None:
                self._owner_run_id = run_id
            elif self._owner_run_id != run_id:
                raise PermissionError(
                    "Adapter ownership violation: adapter already bound to "
                    f"run_id={self._owner_run_id!r}, cannot be reused by "
                    f"run_id={run_id!r}. Construct one CliProxyApiAdapter per approval."
                )

    # -- credential handling (never logged) --------------------------------
    def _resolve_api_key(self) -> str | None:
        if self._api_key:
            return self._api_key
        return os.environ.get(self._api_key_env)

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json" if not self.stream else "text/event-stream",
        }
        api_key = self._resolve_api_key()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _resolve_model(self, task: Any) -> str:
        if (self.conversation is not None or self.provider is not None) and self.model_id:
            return self.model_id
        # Allow a task to override the model (duck typing) for operational use.
        model = getattr(task, "selected_model", None) or getattr(task, "model_id", None)
        if model:
            return model
        if self.model_id:
            return self.model_id
        raise DefinitivePreDispatchError(
            reason="No model selected for invocation (adapter has no default model)",
            evidence={"task_id": getattr(task, "task_id", None)},
        )

    # -- route identity (for the protected dispatch boundary) --------------
    def set_route_identity(self, selected_model: str, provider: str | None = None) -> None:
        """Record the exact selected Route the adapter must execute.

        The protected dispatch boundary calls this before invoke() so the
        adapter executes exactly the Scheduler-selected route. ``selected_model``
        is used as the request model ID; ``provider`` is recorded for trace.
        """
        self.model_id = selected_model
        self.provider = provider

    # -- request construction ---------------------------------------------
    def _build_messages(self, task: Any) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        objective = getattr(task, "objective", "") or ""
        if objective:
            messages.append({"role": "user", "content": objective})
        if not messages:
            # A task with no objective is a pre-dispatch contract defect.
            raise DefinitivePreDispatchError(
                reason="Task has no objective; nothing to send",
                evidence={"task_id": getattr(task, "task_id", None)},
            )
        if self.conversation is not None:
            messages.extend(self.conversation.history)
        return messages

    def _build_tools(self, task: Any) -> list[dict[str, Any]]:
        if self.conversation is not None:
            return self.conversation.schemas
        tools = getattr(task, "tools", None)
        if not tools:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": name,
                    "parameters": {"type": "object", "properties": {}},
                },
            }
            for name in tools
        ]

    def _build_request(self, task: Any, model_id: str) -> dict[str, Any]:
        max_tokens = self.default_max_tokens
        constraints = getattr(task, "constraints", None)
        if isinstance(constraints, dict):
            max_tokens = int(constraints.get("max_output_tokens", self.default_max_tokens))

        if self.conversation is not None and self.conversation.remaining is not None:
            max_tokens = min(max_tokens, self.conversation.remaining)
        request: dict[str, Any] = {
            "model": model_id,
            "messages": self._build_messages(task),
            "stream": self.stream,
            "max_tokens": min(max_tokens, self.output_limit) if self.output_limit else max_tokens,
        }
        tools = self._build_tools(task)
        if tools:
            request["tools"] = tools
        return request

    # -- usage extraction --------------------------------------------------
    @staticmethod
    def _extract_usage(usage: dict[str, Any] | None) -> UsageEvidence:
        if not isinstance(usage, dict) or not usage:
            return UsageEvidence(accounting=UsageAccounting.UNKNOWN.value, source="none")
        prompt = usage.get("prompt_tokens")
        completion = usage.get("completion_tokens")
        total = usage.get("total_tokens")
        if (prompt is None or completion is None or any(type(v) is not int or v < 0 for v in (prompt, completion, total))
                or total != prompt + completion):
            # Incomplete usage block: treat as unknown, do not guess.
            return UsageEvidence(accounting=UsageAccounting.UNKNOWN.value,
                                 source="provider-usage-incomplete")
        return UsageEvidence(
            accounting=UsageAccounting.ACTUAL.value,
            prompt_tokens=int(prompt) if prompt is not None else 0,
            completion_tokens=int(completion) if completion is not None else 0,
            total_tokens=int(total) if total is not None else 0,
            source="provider-usage",
            confidence="verified",
        )

    # -- response parsing --------------------------------------------------
    @staticmethod
    def _parse_sse(body: bytes) -> tuple[str, dict[str, Any] | None, int,
                                         str | None, list[dict[str, Any]] | None]:
        """Parse an SSE body into (content, final_usage, chunk_count, finish_reason, tool_calls)."""
        content_parts: list[str] = []
        usage: dict[str, Any] | None = None
        chunk_count = 0
        finish_reason: str | None = None
        tool_calls: list[dict[str, Any]] | None = None
        done = False
        for raw_line in body.decode("utf-8").split("\n"):
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            payload = line[len("data:"):].strip()
            if done:
                raise MalformedResponseError("Data after stream terminator")
            if payload == "[DONE]":
                done = True
                continue
            chunk_count += 1
            try:
                data = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise MalformedResponseError("Invalid data frame") from exc
            if not isinstance(data, dict) or "error" in data:
                raise MalformedResponseError("Stream error")
            if data.get("usage"):
                usage = data["usage"]
            choices = data.get("choices") or []
            if choices:
                if finish_reason is not None or len(choices) != 1:
                    raise MalformedResponseError("Unexpected choice sequence")
                choice = choices[0]
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content_parts.append(delta["content"])
                # Accumulate tool-call deltas
                tc_delta = delta.get("tool_calls")
                if tc_delta is not None:
                    if not isinstance(tc_delta, list):
                        raise MalformedResponseError("Invalid tool deltas")
                    if tool_calls is None:
                        tool_calls = []
                    for tc in tc_delta:
                        idx = tc["index"]
                        if type(idx) is not int or not 0 <= idx <= len(tool_calls):
                            raise MalformedResponseError("Invalid tool index")
                        if idx == len(tool_calls):
                            tool_calls.append({})
                        call = tool_calls[idx]
                        fn = tc.get("function", {})
                        if not isinstance(fn, dict):
                            raise MalformedResponseError("Invalid function delta")
                        target = call.setdefault("function", {})
                        for obj, fragment, key in ((call, tc, "id"), (call, tc, "type"), (target, fn, "name")):
                            if key in fragment and obj.setdefault(key, fragment[key]) != fragment[key]:
                                raise MalformedResponseError("Conflicting tool metadata")
                        if "arguments" in fn:
                            target["arguments"] = target.get("arguments", "") + fn["arguments"]
        if not done or not (content_parts or tool_calls):
            raise MalformedResponseError("Stream incomplete")
        return "".join(content_parts), usage, chunk_count, finish_reason, tool_calls

    # -- error classification ----------------------------------------------
    @staticmethod
    def _parse_retry_after(headers: dict[str, str]) -> float | None:
        value = headers.get("Retry-After") or headers.get("retry-after")
        if not value:
            return None
        try:
            return float(value)
        except ValueError:
            return None

    def _classify_http_error(self, status_code: int, body_text: str,
                             headers: dict[str, str]) -> ProviderError:
        lower = body_text.lower()
        if status_code == 429:
            return RateLimitError(
                "Rate limited (HTTP 429)",
                retry_after=self._parse_retry_after(headers),
                http_status=429,
            )
        if status_code == 401:
            return AuthenticationError("Authentication failed (HTTP 401)", http_status=401)
        if status_code in (402, 403):
            return QuotaExhaustedError(
                f"Quota/access denied (HTTP {status_code})", http_status=status_code)
        if status_code == 400:
            if "context" in lower and ("length" in lower or "overflow" in lower
                                        or "too long" in lower or "exceed" in lower):
                return ContextOverflowError("Context overflow (HTTP 400)", http_status=400)
            return ProviderError(f"Bad request (HTTP 400): {body_text[:200]}", http_status=400)
        if status_code >= 500:
            return ProviderServerError(f"Provider server error (HTTP {status_code})",
                                       http_status=status_code)
        return ProviderError(f"Provider error (HTTP {status_code}): {body_text[:200]}",
                             http_status=status_code)

    # -- result construction -----------------------------------------------
    def _result(self, task: Any, model_id: str, outcome: InvocationOutcome,
                *,
                failure_category: FailureCategory | None = None,
                error_message: str | None = None,
                usage: UsageEvidence | None = None,
                evidence: dict[str, Any] | None = None,
                content: str | None = None,
                finish_reason: str | None = None,
                tool_calls: list[dict[str, Any]] | None = None,
                started_at: str) -> InvocationResult:
        completed_at = _now_iso()
        task_id = getattr(task, "task_id", "")
        result = InvocationResult(
            outcome=outcome,
            task_id=task_id,
            requested_model=model_id,
            resolved_model=model_id,
            provider=self.provider,
            error_message=error_message,
            failure_category=failure_category,
            token_usage=usage.to_dict() if usage else None,
            started_at=started_at,
            completed_at=completed_at,
            evidence=dict(evidence or {}),
            content=content,
            finish_reason=finish_reason,
            tool_calls=tool_calls,
        )
        with self._lock:
            self._last_results[task_id] = result
            if outcome in (InvocationOutcome.STARTED,
                           InvocationOutcome.COMPLETED_SUCCESSFULLY):
                self._started[task_id] = True
        return result

    # -- ExecutionAdapter interface ----------------------------------------
    def invoke(self, task: Any, reservation_id: str) -> InvocationResult:
        """Execute the selected route. Returns an InvocationResult.

        Does not raise for expected failures (uses ``outcome``). May raise
        :class:`DefinitivePreDispatchError` only for definitive pre-dispatch
        contract defects.
        """
        model_id = self._resolve_model(task)
        started_at = _now_iso()

        # Build request (DefinitivePreDispatchError may be raised here).
        request = self._build_request(task, model_id)
        body = json.dumps(request).encode("utf-8")
        headers = self._build_headers()
        url = f"{self.base_url}/chat/completions"

        try:
            client = self.http_client
            if self._managed is not None and client is not self._managed:
                raise DefinitivePreDispatchError(reason="Managed transport changed")
            response = client.post(url, headers, body, self.timeout_s)
        except (ProviderTimeoutError, OSError, http.client.HTTPException) as e:
            # Ambiguous: the request may or may not have been sent.
            return self._result(task, model_id, InvocationOutcome.UNKNOWN,
                                failure_category=FailureCategory.PROVIDER,
                                evidence={"error_class": "timeout" if isinstance(e, (TimeoutError, ProviderTimeoutError)) else "transport"},
                                error_message=str(e), started_at=started_at)
        except NetworkError as e:
            # Definitive pre-dispatch failure: the request did not go out.
            return self._result(task, model_id, InvocationOutcome.REJECTED_BEFORE_START,
                                failure_category=FailureCategory.PROVIDER,
                                evidence={"error_class": "not_sent"},
                                error_message=str(e), started_at=started_at)

        # Classify non-2xx responses.
        if response.status_code != 200:
            try:
                body_text = response.text()
            except (ValueError, UnicodeDecodeError):
                body_text = ""
            error = self._classify_http_error(response.status_code, body_text,
                                              response.headers)
            if isinstance(error, AuthenticationError):
                outcome = InvocationOutcome.REJECTED_BEFORE_START
                category = FailureCategory.PROVIDER
            elif isinstance(error, QuotaExhaustedError) or (
                    isinstance(error, RateLimitError) and not self.stream
                    and getattr(task, "fallback_policy", None) == "exhaust"
                    and not getattr(self.conversation, "seen", None)):
                outcome = InvocationOutcome.REJECTED_BEFORE_START
                category = FailureCategory.QUOTA
            elif isinstance(error, ContextOverflowError):
                outcome = InvocationOutcome.FAILED
                category = FailureCategory.MODEL
            else:
                outcome = InvocationOutcome.FAILED
                category = FailureCategory.QUOTA if isinstance(error, RateLimitError) \
                    else FailureCategory.PROVIDER
            evidence = {
                "error_class": error.error_class,
                "http_status": response.status_code,
                "retryable": error.retryable,
            }
            if error.retry_after is not None:
                evidence["retry_after"] = error.retry_after
            return self._result(task, model_id, outcome, failure_category=category,
                                error_message=error.message, evidence=evidence,
                                started_at=started_at)

        # 200: parse the response.
        try:
            if self.stream:
                content, usage_block, _, finish_reason, tool_calls = self._parse_sse(response.body)
                usage = self._extract_usage(usage_block)
                if usage_block is None and content:
                    # No usage in stream but content arrived; usage stays UNKNOWN.
                    usage = self._extract_usage(None)
            else:
                data = response.json()
                choices = data.get("choices") or []
                if not isinstance(choices, list) or len(choices) != 1:
                    raise MalformedResponseError("Expected one choice")
                choice = choices[0]
                message = choice.get("message", {})
                content = message.get("content", "")
                finish_reason = choice.get("finish_reason")
                tool_calls = message.get("tool_calls")
                usage = self._extract_usage(data.get("usage"))
        except (ValueError, KeyError, TypeError, IndexError, AttributeError,
                MalformedResponseError) as e:
            return self._result(task, model_id, InvocationOutcome.UNKNOWN if self.stream and not any(
                                    line.strip() in (b"data: [DONE]", b"data:[DONE]")
                                    for line in response.body.splitlines()) else InvocationOutcome.FAILED,
                                failure_category=FailureCategory.PROVIDER,
                                error_message=f"Malformed provider response: {e}",
                                evidence={"error_class": "malformed_response"},
                                started_at=started_at)

        return self._result(task, model_id, InvocationOutcome.COMPLETED_SUCCESSFULLY,
                            evidence={"http_status": 200, "reported_model": None if self.stream else data.get("model"),
                                      "output_overrun": usage.completion_tokens is not None
                                      and usage.completion_tokens > request["max_tokens"]},
                            usage=usage, content=content,
                            finish_reason=finish_reason,
                            tool_calls=tool_calls,
                            started_at=started_at)

    def confirm_start(self, invocation_id: str) -> ConfirmationResult:
        """Confirm the invocation started.

        ``invocation_id`` is the task_id (the lifecycle passes task.task_id).
        Returns CONFIRMED when the invocation demonstrably started, REJECTED when
        it definitely did not, AMBIGUOUS otherwise. Never raises.
        """
        with self._lock:
            if invocation_id in self._started:
                return ConfirmationResult.CONFIRMED
            last = self._last_results.get(invocation_id)
        if last is None:
            # No record of any invocation: ambiguous (cannot prove start).
            return ConfirmationResult.AMBIGUOUS
        if last.outcome in (InvocationOutcome.REJECTED_BEFORE_START,):
            return ConfirmationResult.REJECTED
        if last.outcome in (InvocationOutcome.STARTED,
                            InvocationOutcome.COMPLETED_SUCCESSFULLY):
            return ConfirmationResult.CONFIRMED
        # FAILED/UNKNOWN: the request was sent but failed; treat as started for
        # lifecycle purposes (the failure is handled in complete_execution).
        return ConfirmationResult.CONFIRMED

    # -- convenience for the operational path ------------------------------
    def get_last_result(self, task_id: str) -> InvocationResult | None:
        with self._lock:
            return self._last_results.get(task_id)