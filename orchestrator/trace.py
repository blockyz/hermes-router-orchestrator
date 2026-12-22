"""Minimal Execution Trace & Failure Management.

Passive recording of execution facts. No additional model calls,
no inference, no telemetry infrastructure.
"""

import json
import os
import threading
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
    invocation_id: str  # Required - must be a stable identifier
    
    # Model identity (only when known)
    model_id: Optional[str] = None
    provider_id: Optional[str] = None
    execution_mode: Optional[str] = None
    
    # Reservation
    reservation_id: Optional[str] = None
    
    # Timing
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_s: Optional[float] = None
    
    # Outcome
    outcome: str = ""
    failure_category: Optional[str] = None
    failure_category_provenance: str = "UNKNOWN"  # EXPLICIT, INFERRED, or UNKNOWN
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    failure_stage: Optional[str] = None
    
    # Usage accounting with explicit provenance
    usage_provenance: str = UsageProvenance.UNKNOWN.value
    token_usage: Optional[Dict[str, Any]] = None
    
    # Events (None = unknown/unavailable, 0 = verified zero)
    retry_events: Optional[int] = None
    fallback_events: Optional[int] = None
    
    # Trace metadata
    recorded_at: str = field(default_factory=_utc_now)
    trace_source: str = "lifecycle"
    
    # Coordinator identity (added in Phase 2.7C.8, positioned at end to preserve positional compatibility)
    coordinator_id: Optional[str] = None
    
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
    
    def __init__(self, output_path: Optional[str] = None):
        self._traces: List[ExecutionTrace] = []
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
        os.makedirs(os.path.dirname(self._output_path), exist_ok=True)
        with open(self._output_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace.to_dict()) + "\n")
    
    def get_traces(self, run_id: Optional[str] = None, 
                   task_id: Optional[str] = None) -> List[ExecutionTrace]:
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
