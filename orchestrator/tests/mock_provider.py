"""Deterministic local mock CLIProxyAPI server for adapter tests.

Implements the OpenAI-compatible ``/v1/chat/completions`` contract on a random
localhost port. Tests configure a ``scenario`` (a callable returning
``(status_code, headers, body_bytes)``) so behavior is fully deterministic. No
live provider is ever touched.

This is a test helper, not a production component.
"""
import json
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer


def _json_response(obj, status=200, headers=None) -> tuple[int, dict, bytes]:
    body = json.dumps(obj).encode("utf-8")
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    return status, h, body


class MockProviderServer:
    """In-process mock CLIProxyAPI on a random localhost port."""

    def __init__(self):
        self._server = None
        self._thread = None
        self.base_url: str = ""
        self.scenario: Callable[[dict], tuple[int, dict, bytes]] = self.scenario_success
        self.request_log: list = []
        self._lock = threading.Lock()

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> str:
        handler_cls = self._make_handler_cls()
        self._server = HTTPServer(("127.0.0.1", 0), handler_cls)
        self._server.daemon_threads = True
        port = self._server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}/v1"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self.base_url

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def _make_handler_cls(self):
        server = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # silence

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length else b""
                try:
                    body = json.loads(raw.decode("utf-8"))
                except Exception:  # noqa: BLE001 - fail-soft: bad JSON returns empty body
                    body = {}
                with server._lock:
                    server.request_log.append({
                        "path": self.path,
                        "headers": dict(self.headers),
                        "body": body,
                    })
                status, headers, resp_body = server.scenario(body)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(resp_body)))
                self.end_headers()
                self.wfile.write(resp_body)

        return _Handler

    # -- deterministic scenarios -------------------------------------------
    def scenario_success(self, body: dict):
        return _json_response({
            "id": "chatcmpl-mock",
            "object": "chat.completion",
            "model": body.get("model", "mock-model"),
            "choices": [{"index": 0,
                          "message": {"role": "assistant", "content": "mock-ok"},
                          "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5,
                      "total_tokens": 15},
        })

    def scenario_success_stream(self, body: dict):
        lines = [
            "data: " + json.dumps({"choices": [{"delta": {"content": "Hello"}}]}),
            "data: " + json.dumps({"choices": [{"delta": {"content": " world"}}]}),
            "data: " + json.dumps({"choices": [{"delta": {}}],
                                   "usage": {"prompt_tokens": 3, "completion_tokens": 2,
                                             "total_tokens": 5}}),
            "data: [DONE]",
            "",
        ]
        payload = "\n".join(lines).encode("utf-8")
        return 200, {"Content-Type": "text/event-stream"}, payload

    def scenario_rate_limited(self, body: dict):
        return _json_response({"error": {"message": "rate limited",
                                         "type": "rate_limit_error"}},
                              status=429, headers={"Retry-After": "7"})

    def scenario_server_error(self, body: dict):
        return _json_response({"error": {"message": "internal error"}}, status=500)

    def scenario_context_overflow(self, body: dict):
        return _json_response(
            {"error": {"message": "This model's maximum context length is exceeded"}},
            status=400)

    def scenario_malformed(self, body: dict):
        return 200, {"Content-Type": "application/json"}, b"not-json{{{"

    def scenario_auth_error(self, body: dict):
        return _json_response({"error": {"message": "invalid api key"}}, status=401)

    def scenario_quota_exhausted(self, body: dict):
        return _json_response({"error": {"message": "quota exhausted"}}, status=402)

    def scenario_timeout(self, body: dict):
        time.sleep(2.0)  # longer than the test's tiny timeout
        return _json_response({"error": {"message": "slow"}})

    # -- scenario setters (used by tests) ----------------------------------
    def set_success(self):
        self.scenario = self.scenario_success

    def set_success_stream(self):
        self.scenario = self.scenario_success_stream

    def set_rate_limited(self, retry_after: str = "7"):
        self.scenario = lambda body: _json_response(
            {"error": {"message": "rate limited", "type": "rate_limit_error"}},
            status=429, headers={"Retry-After": retry_after})

    def set_server_error(self):
        self.scenario = self.scenario_server_error

    def set_context_overflow(self):
        self.scenario = self.scenario_context_overflow

    def set_malformed(self):
        self.scenario = self.scenario_malformed

    def set_auth_error(self):
        self.scenario = self.scenario_auth_error

    def set_quota_exhausted(self):
        self.scenario = self.scenario_quota_exhausted

    def set_timeout(self):
        self.scenario = self.scenario_timeout
