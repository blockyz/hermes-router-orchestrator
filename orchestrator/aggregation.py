"""Minimal accounting aggregation using existing evidence only.

This module aggregates naturally-produced execution records without
adding instrumentation or claiming unavailable metrics.

Rules:
- Observed Count ≠ Complete Total
- ACTUAL / ESTIMATED / UNKNOWN remain distinct
- UNKNOWN never silently becomes zero
- Missing evidence remains unavailable, not zero
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Set, Tuple
from datetime import datetime, timezone

from .accounting import TokenUsage, AccountingStatus, AccountableTotal
from .results import InvocationRecord, TaskResult, ParentResult, FailureCategory
from .contracts import ParentRequest, TaskContract
from .trace import ExecutionTrace, ExecutionTraceStore, UsageProvenance


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class ObservedCount:
    """Observed count with explicit evidence source and limitations.

    An Observed Count is the number of qualifying records actually
    enumerated from an available evidence source within a defined scope.

    It must not be represented as the complete real-world total unless
    coverage is established.
    """
    metric: str
    evidence_source: str
    scope: str
    count: int
    time_window: Optional[str] = None
    inclusion_rules: str = ""
    deduplication_method: str = ""
    known_limitations: str = ""
    complete_total_established: bool = False

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "evidence_source": self.evidence_source,
            "scope": self.scope,
            "count": self.count,
            "time_window": self.time_window,
            "inclusion_rules": self.inclusion_rules,
            "deduplication_method": self.deduplication_method,
            "known_limitations": self.known_limitations,
            "complete_total_established": self.complete_total_established,
        }


@dataclass
class AggregationResult:
    """Aggregation result with honest accounting semantics.

    Preserves:
    - Observed Count vs Complete Total distinction
    - ACTUAL / ESTIMATED / UNKNOWN separation
    - Measurement boundary independence
    - Identity and deduplication limitations
    """
    metric: str
    observed_count: Optional[ObservedCount] = None
    complete_total: Optional[int] = None
    actual_total: int = 0
    estimated_total: int = 0
    has_unknown: bool = False
    unknown_count: int = 0
    aggregation_scope: str = ""
    evidence_sources: List[str] = field(default_factory=list)
    known_limitations: str = ""
    aggregated_at: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "observed_count": self.observed_count.to_dict() if self.observed_count else None,
            "complete_total": self.complete_total,
            "actual_total": self.actual_total,
            "estimated_total": self.estimated_total,
            "has_unknown": self.has_unknown,
            "unknown_count": self.unknown_count,
            "aggregation_scope": self.aggregation_scope,
            "evidence_sources": self.evidence_sources,
            "known_limitations": self.known_limitations,
            "aggregated_at": self.aggregated_at,
        }


def count_invocations(task_results: List[TaskResult],
                      scope: str = "task_results") -> AggregationResult:
    """Count observed invocations from task results.

    Rules:
    - Counts actual InvocationRecord objects in the provided list
    - Does not claim complete capture unless coverage is established
    - Preserves UNKNOWN token usage as unknown
    """
    total_invocations = 0
    accountable = AccountableTotal()

    for tr in task_results:
        for inv in tr.invocations:
            total_invocations += 1
            accountable.add(inv.token_usage)

    return AggregationResult(
        metric="invocations",
        observed_count=ObservedCount(
            metric="invocations",
            evidence_source="TaskResult.invocations",
            scope=scope,
            count=total_invocations,
            inclusion_rules="all InvocationRecord objects in provided task results",
            deduplication_method="none (direct enumeration)",
            known_limitations="does not establish complete invocation capture; observed records only",
            complete_total_established=False,
        ),
        actual_total=accountable.actual_total,
        estimated_total=accountable.estimated_total,
        has_unknown=accountable.has_unknown,
        unknown_count=accountable.unknown_count,
        aggregation_scope=scope,
        evidence_sources=["TaskResult.invocations"],
        known_limitations="observed count only; complete total not established",
    )


def count_trace_events(trace_store: ExecutionTraceStore,
                       run_id: Optional[str] = None,
                       scope: str = "trace_store") -> AggregationResult:
    """Count observed trace events from trace store.

    Rules:
    - Counts actual ExecutionTrace objects in the store
    - Does not claim complete capture
    - Preserves UNKNOWN usage provenance
    """
    traces = trace_store.get_traces(run_id=run_id)
    total_traces = len(traces)

    actual_total = 0
    estimated_total = 0
    has_unknown = False
    unknown_count = 0

    for t in traces:
        if t.usage_provenance == UsageProvenance.ACTUAL.value:
            actual_total += 1
        elif t.usage_provenance == UsageProvenance.ESTIMATED.value:
            estimated_total += 1
        else:
            has_unknown = True
            unknown_count += 1

    return AggregationResult(
        metric="trace_events",
        observed_count=ObservedCount(
            metric="trace_events",
            evidence_source="ExecutionTraceStore",
            scope=scope,
            count=total_traces,
            time_window="store lifetime",
            inclusion_rules="all ExecutionTrace objects in store",
            deduplication_method="ExecutionTraceStore._seen_keys (run_id, task_id, coordinator_id, invocation_id, outcome)",
            known_limitations="does not establish complete event capture; observed records only",
            complete_total_established=False,
        ),
        actual_total=actual_total,
        estimated_total=estimated_total,
        has_unknown=has_unknown,
        unknown_count=unknown_count,
        aggregation_scope=scope,
        evidence_sources=["ExecutionTraceStore"],
        known_limitations="observed count only; complete total not established",
    )


def count_tasks(task_results: List[TaskResult],
                scope: str = "task_results") -> AggregationResult:
    """Count observed tasks from task results.

    Rules:
    - Counts actual TaskResult objects in the provided list
    - Does not claim complete capture
    """
    total_tasks = len(task_results)

    return AggregationResult(
        metric="tasks",
        observed_count=ObservedCount(
            metric="tasks",
            evidence_source="TaskResult objects",
            scope=scope,
            count=total_tasks,
            inclusion_rules="all TaskResult objects in provided list",
            deduplication_method="none (direct enumeration)",
            known_limitations="does not establish complete task capture; observed records only",
            complete_total_established=False,
        ),
        aggregation_scope=scope,
        evidence_sources=["TaskResult objects"],
        known_limitations="observed count only; complete total not established",
    )


def aggregate_token_usage(invocations: List[InvocationRecord],
                          scope: str = "invocations") -> AggregationResult:
    """Aggregate token usage from invocations.

    Rules:
    - Preserves ACTUAL / ESTIMATED / UNKNOWN separation
    - Does not invent estimates
    - Does not convert UNKNOWN to zero
    """
    accountable = AccountableTotal()

    for inv in invocations:
        accountable.add(inv.token_usage)

    return AggregationResult(
        metric="token_usage",
        observed_count=ObservedCount(
            metric="invocations_with_token_usage",
            evidence_source="InvocationRecord.token_usage",
            scope=scope,
            count=len(invocations),
            inclusion_rules="all InvocationRecord objects in provided list",
            deduplication_method="none (direct enumeration)",
            known_limitations="does not establish complete usage capture; observed records only",
            complete_total_established=False,
        ),
        actual_total=accountable.actual_total,
        estimated_total=accountable.estimated_total,
        has_unknown=accountable.has_unknown,
        unknown_count=accountable.unknown_count,
        aggregation_scope=scope,
        evidence_sources=["InvocationRecord.token_usage"],
        known_limitations="observed count only; complete total not established; UNKNOWN usage preserved",
    )
