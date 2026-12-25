"""Hermes tool-registry bridge. Only trusted host code resolves an approved request."""
import json
from threading import Lock


def register(registry, resolve):
    active = {}
    redeemed = set()
    lock = Lock()

    def cancel(key):
        with lock:
            runtime = active.get(key)
        if runtime is not None:
            runtime.cancel()
            return True
        return False

    def handle(args, **kwargs):
        if not isinstance(args, dict) or set(args) != {"request_id"} or not isinstance(args["request_id"], str):
            return json.dumps({"error": "Invalid request"})
        key = args["request_id"]
        try:
            with lock:
                if key in redeemed:
                    return json.dumps({"error": "Approval already redeemed"})
                if key in active:
                    return json.dumps({"error": "Already running"})
            approved = resolve(key)
            if approved is None:
                return json.dumps({"error": "Not authorized"})
            runtime, request = approved
            with lock:
                if key in redeemed:
                    return json.dumps({"error": "Approval already redeemed"})
                if key in active:
                    return json.dumps({"error": "Already running"})
                active[key] = runtime
            try:
                payload = runtime.execute(request)
            finally:
                with lock:
                    active.pop(key, None)
            with lock:
                redeemed.add(key)
            return json.dumps(payload, allow_nan=False)
        except Exception:  # noqa: BLE001 - no exception details across host boundary
            return json.dumps({"error": "Request not completed; check run state before resubmitting"})

    name = "run_approved_request"
    registry.register(name=name, toolset="orchestration", handler=handle, check_fn=lambda: True,
                      schema={"name": name, "description": "Execute a preauthorized request once",
                              "parameters": {"type": "object", "required": ["request_id"],
                                             "additionalProperties": False,
                                             "properties": {"request_id": {"type": "string"}}}})
    return cancel
