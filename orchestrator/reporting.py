"""Lean reporting projection over aggregation outputs.

This module converts Phase 2.8D aggregation results into a stable,
structured reporting representation without adding instrumentation
or claiming unavailable metrics.

Rules:
- Observed Count ≠ Complete Total
- ACTUAL / ESTIMATED / UNKNOWN remain distinct
- UNKNOWN never silently becomes zero
- Missing evidence remains unavailable, not zero
- Internal ACTUAL usage ≠ authoritative Provider consumption
- Projection is non-authoritative and test-only
- Deterministic: identical inputs → identical output (no generated timestamps)
- Zero is a valid value; None means unavailable
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

from .aggregation import (
    AggregationResult,
    ObservedCount,
)
from .accounting import AccountingStatus


@dataclass
class MetricRecord:
    """Single metric record in the reporting projection.

    Preserves:
    - Metric name and measurement boundary
    - Evidence source and scope
    - Observed Count (if available)
    - Complete Total (only if established)
    - ACTUAL / ESTIMATED / UNKNOWN status
    - Known limitations
    """
    metric: str
    measurement_boundary: str
    evidence_source: str
    scope: str
    observed_count: Optional[int] = None
    complete_total: Optional[int] = None
    complete_total_established: bool = False
    actual_value: Optional[int] = None
    estimated_value: Optional[int] = None
    has_unknown: bool = False
    unknown_count: Optional[int] = None
    known_limitations: str = ""
    unavailable: bool = False

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "measurement_boundary": self.measurement_boundary,
            "evidence_source": self.evidence_source,
            "scope": self.scope,
            "observed_count": self.observed_count,
            "complete_total": self.complete_total,
            "complete_total_established": self.complete_total_established,
            "actual_value": self.actual_value,
            "estimated_value": self.estimated_value,
            "has_unknown": self.has_unknown,
            "unknown_count": self.unknown_count,
            "known_limitations": self.known_limitations,
            "unavailable": self.unavailable,
        }


@dataclass
class ReportingProjection:
    """Lean reporting projection over aggregation outputs.

    Provides:
    - Execution Overview (tasks, invocations, trace events)
    - Resource and Usage Overview (ACTUAL, ESTIMATED, UNKNOWN)
    - Evidence and Coverage (source, scope, limitations)
    - Unavailable Metrics (explicitly marked)

    Does NOT provide:
    - Authoritative Provider consumption claims
    - Complete Totals without verified coverage
    - Invented estimates for missing metrics
    - Production request-path integration
    - Generated timestamps (deterministic output)
    """
    metrics: List[MetricRecord] = field(default_factory=list)
    unavailable_metrics: List[str] = field(default_factory=list)
    known_limitations: str = ""

    def to_dict(self) -> dict:
        return {
            "metrics": [m.to_dict() for m in self.metrics],
            "unavailable_metrics": self.unavailable_metrics,
            "known_limitations": self.known_limitations,
        }


def project_aggregation_results(
    aggregation_results: List[AggregationResult],
    include_unavailable: bool = True,
) -> ReportingProjection:
    """Project aggregation results into a reporting representation.

    Args:
        aggregation_results: List of AggregationResult from Phase 2.8D
        include_unavailable: Whether to include unavailable metric placeholders

    Returns:
        ReportingProjection with stable metric records

    Rules:
        - Does not mutate input aggregation results
        - Preserves Observed Count vs Complete Total distinction
        - Preserves ACTUAL / ESTIMATED / UNKNOWN separation
        - Does not claim authoritative Provider consumption
        - Does not invent estimates for missing metrics
    """
    metrics: List[MetricRecord] = []

    for agg in aggregation_results:
        record = MetricRecord(
            metric=agg.metric,
            measurement_boundary=f"{agg.metric} count",
            evidence_source=", ".join(agg.evidence_sources) if agg.evidence_sources else "unavailable",
            scope=agg.aggregation_scope,
            observed_count=agg.observed_count.count if agg.observed_count else None,
            complete_total=agg.complete_total,
            complete_total_established=agg.observed_count.complete_total_established if agg.observed_count else False,
            actual_value=agg.actual_total if agg.actual_total is not None else None,
            estimated_value=agg.estimated_total if agg.estimated_total is not None else None,
            has_unknown=agg.has_unknown,
            unknown_count=agg.unknown_count if agg.has_unknown else None,
            known_limitations=agg.known_limitations,
            unavailable=False,
        )
        metrics.append(record)

    unavailable_metrics: List[str] = []
    if include_unavailable:
        unavailable_metrics = [
            "HTTP Transport Send",
            "CLIProxyAPI Ingress",
            "CLIProxyAPI Internal Upstream Attempts",
            "Credential Failover Attempts",
            "Provider Receipt",
            "Actual Provider Consumption",
        ]

    return ReportingProjection(
        metrics=metrics,
        unavailable_metrics=unavailable_metrics,
        known_limitations=(
            "Reporting projection is non-authoritative; "
            "internal ACTUAL usage records do not prove authoritative Provider consumption; "
            "Complete Totals remain NOT ESTABLISHED unless complete coverage is proven; "
            "unavailable metrics are explicitly marked and do not appear as zero."
            + ("" if include_unavailable else " Unavailable metric details omitted; see include_unavailable parameter.")
        ),
    )


def project_from_counts(
    tasks: Optional[int] = None,
    invocations: Optional[int] = None,
    trace_events: Optional[int] = None,
    actual_usage: Optional[int] = None,
    estimated_usage: Optional[int] = None,
    unknown_usage_count: Optional[int] = None,
    include_unavailable: bool = True,
) -> ReportingProjection:
    """Project raw counts into a reporting representation.

    Args:
        tasks: Observed task count
        invocations: Observed invocation count
        trace_events: Observed trace event count
        actual_usage: Internal ACTUAL usage total
        estimated_usage: Internal ESTIMATED usage total
        unknown_usage_count: UNKNOWN usage count
        include_unavailable: Whether to include unavailable metric placeholders

    Returns:
        ReportingProjection with metric records for each supplied count

    Rules:
        - Missing counts remain None (not zero)
        - Does not claim authoritative Provider consumption
        - Does not invent estimates for missing metrics
    """
    metrics: List[MetricRecord] = []

    if tasks is not None:
        metrics.append(MetricRecord(
            metric="tasks",
            measurement_boundary="task count",
            evidence_source="TaskResult objects",
            scope="tasks",
            observed_count=tasks,
            complete_total=None,
            complete_total_established=False,
            known_limitations="observed count only; complete total not established",
        ))

    if invocations is not None:
        metrics.append(MetricRecord(
            metric="invocations",
            measurement_boundary="invocation count",
            evidence_source="TaskResult.invocations",
            scope="invocations",
            observed_count=invocations,
            complete_total=None,
            complete_total_established=False,
            actual_value=actual_usage if actual_usage is not None else None,
            estimated_value=estimated_usage if estimated_usage is not None else None,
            has_unknown=unknown_usage_count is not None and unknown_usage_count > 0,
            unknown_count=unknown_usage_count,
            known_limitations="observed count only; complete total not established; internal ACTUAL usage does not prove Provider consumption",
        ))

    if trace_events is not None:
        metrics.append(MetricRecord(
            metric="trace_events",
            measurement_boundary="trace event count",
            evidence_source="ExecutionTraceStore",
            scope="trace_events",
            observed_count=trace_events,
            complete_total=None,
            complete_total_established=False,
            known_limitations="observed count only; complete total not established",
        ))

    unavailable_metrics: List[str] = []
    if include_unavailable:
        unavailable_metrics = [
            "HTTP Transport Send",
            "CLIProxyAPI Ingress",
            "CLIProxyAPI Internal Upstream Attempts",
            "Credential Failover Attempts",
            "Provider Receipt",
            "Actual Provider Consumption",
        ]

    return ReportingProjection(
        metrics=metrics,
        unavailable_metrics=unavailable_metrics,
        known_limitations=(
            "Reporting projection is non-authoritative; "
            "internal ACTUAL usage records do not prove authoritative Provider consumption; "
            "Complete Totals remain NOT ESTABLISHED unless complete coverage is proven; "
            "unavailable metrics are explicitly marked and do not appear as zero."
            + ("" if include_unavailable else " Unavailable metric details omitted; see include_unavailable parameter.")
        ),
    )
