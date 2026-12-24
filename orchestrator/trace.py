"""Minimal Execution Trace & Failure Management.

Passive recording of execution facts. No additional model calls,
no inference, no telemetry infrastructure.
"""

import json
import os
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class UsageProvenance(str, Enum):
    """Provenance of usage accounting."""
    ACTUAL = "ACTUAL"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


@dataclass
class ExecutionTrace:
    """Minimal execution trace record.
    
    Captures facts naturally produced by normal task execution.
    UNKNOWN remains UNKNOWN - never converted to zero or fabricated values.
    """
    run_id: str
    task_id: str
    invocation_id: str | None  # Stable identifier; None when no invocation occurred (e.g., pre-dispatch failure)
    
    # Model identity (only when known)
    model_id: str | None = None
    provider_id: str | None = None
    execution_mode: str | None = None
    
    # Reservation
    reservation_id: str | None = None
    
    # Timing
    started_at: str | None = None
    completed_at: str | None = None
    duration_s: float | None = None
    
    # Outcome
    outcome: str = ""
    failure_category: str | None = None
    failure_category_provenance: str = "UNKNOWN"  # EXPLICIT, INFERRED, or UNKNOWN
    error_message: str | None = None
    error_type: str | None = None
    failure_stage: str | None = None
    
    # Usage accounting with explicit provenance
    usage_provenance: str = UsageProvenance.UNKNOWN.value
    token_usage: dict[str, Any] | None = None
    
    # Events (None = unknown/unavailable, 0 = verified zero)
    retry_events: int | None = None
    fallback_events: int | None = None
    
    # Trace metadata
    recorded_at: str = field(default_factory=_utc_now)
    trace_source: str = "lifecycle"
    
    # Coordinator identity (added in Phase 2.7C.8, positioned at end to preserve positional compatibility)
    coordinator_id: str | None = None
    
    def to_dict(self) -> dict:
        d = asdict(self)
        # Remove None values for compactness
        return {k: v for k, v in d.items() if v is not None}
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class ExecutionTraceStore:
    """Minimal trace storage.
    
    In-memory list with optional file persistence.
    Thread-safe. No external dependencies.
    """
    
    def __init__(self, output_path: str | None = None):
        self._traces: list[ExecutionTrace] = []
        self._lock = threading.Lock()
        self._output_path = output_path
        self._seen_keys: set = set()
    
    def record(self, trace: ExecutionTrace) -> bool:
        """Record a trace. Returns True if recorded, False if duplicate.
        
        Idempotency: same (run_id, task_id, coordinator_id, invocation_id, outcome)
        is only recorded once. This allows multiple trace events per invocation
        (e.g., completion followed by acceptance) and prevents cross-coordinator
        collisions when sharing a single trace store.
        """
        key = (trace.run_id, trace.task_id, trace.coordinator_id, trace.invocation_id, trace.outcome)
        with self._lock:
            if key in self._seen_keys:
                return False
            self._seen_keys.add(key)
            self._traces.append(trace)
        
        # Persist if output path configured
        if self._output_path:
            self._persist(trace)
        
        return True
    
    def _persist(self, trace: ExecutionTrace):
        """Append trace to output file (JSONL)."""
        if not self._output_path:
            return
        output_dir = os.path.dirname(self._output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        with open(self._output_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace.to_dict()) + "\n")
    
    def get_traces(self, run_id: str | None = None, 
                   task_id: str | None = None) -> list[ExecutionTrace]:
        """Retrieve traces, optionally filtered."""
        with self._lock:
            traces = self._traces
            if run_id:
                traces = [t for t in traces if t.run_id == run_id]
            if task_id:
                traces = [t for t in traces if t.task_id == task_id]
            return list(traces)
    
    def count(self) -> int:
        with self._lock:
            return len(self._traces)
