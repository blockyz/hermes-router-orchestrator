"""Host API: construct one RequestRuntime per request with a trusted adapter,
provisioned router database and run-scoped grants. The external Hermes host
must register a handler that calls execute and returns its result; the pre-tool
policy hook alone does not dispatch. Set TaskContract.fallback_policy to
"on_rejection" to allow one Router-approved alternative after definitive
rejection. Supply route_grants keyed by selected model, never from task input. Cancellation is cooperative between calls.
"""
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import uuid4

from .acceptance import _request_scope
from .agentic import Tool
from .contracts import ParentRequest
from .lifecycle import ExecutionAdapter
from .operational_slice import OperationalMultiProviderSlice


class RequestRuntime:
    def __init__(self, *, db_path: str, run_id: str, grant_id: str,
                 adapter: ExecutionAdapter, route_grants: dict[str, str] | None = None,
                 tools: dict[str, Tool] | None = None, artifact_root: Path | None = None,
                 workspace_verifier=None, main_model=None, inventory_order=(), task_observer=None,
                 durable_recovery=False, retry_schedule=None):
        if not db_path or not run_id or not grant_id or adapter is None:
            raise ValueError("Database, run, grant and adapter are required")
        # Enforce exclusive adapter ownership: one RequestRuntime per adapter.
        if hasattr(adapter, "bind_runtime"):
            adapter.bind_runtime(run_id)
        elif hasattr(adapter, "claim"):
            adapter.claim(run_id)
        self._engine = OperationalMultiProviderSlice(db_path, run_id, grant_id,
                                                     execution_adapter=adapter, route_grants=route_grants)
        self._engine.retry_schedule = deepcopy(retry_schedule or {})
        self._engine.scheduler.main_model = main_model
        self._engine.scheduler.inventory_order = tuple(inventory_order)
        self._engine.tools = deepcopy(tools or {})
        self._engine.artifact_root = artifact_root
        self._engine.workspace_verifier = workspace_verifier
        self._engine.task_observer = task_observer
        self._engine.checkpoints = None
        if durable_recovery:
            from .checkpoints import RuntimeCheckpoints
            self._engine.checkpoints = RuntimeCheckpoints(db_path, run_id)
        self._started = Lock()

    def cancel(self, reason: str = "user-cancelled") -> None:
        self._engine.cancel(reason)

    def execute(self, request: ParentRequest) -> dict[str, Any]:
        """Submit once. A run/task identity must not be reused for new work."""
        if not self._started.acquire(blocking=False):
            raise RuntimeError("Request already submitted")
        snapshot = deepcopy(request)
        if any(t.parent_request_id != snapshot.parent_request_id for t in snapshot.tasks):
            raise ValueError("Task belongs to a different parent")
        token = _request_scope.set(uuid4().hex)
        try:
            result = self._engine.execute_parent_request(snapshot)
        finally:
            _request_scope.reset(token)
        return {"run_id": self._engine.run_id, **result}