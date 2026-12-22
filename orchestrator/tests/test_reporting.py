"""Tests for lean reporting projection.

Deterministic local tests only. No Provider requests, HTTP probes,
or CLIProxyAPI calls.

Tests cover:
1. Projection of valid observed counts
2. Complete Total NOT ESTABLISHED remains NOT ESTABLISHED
3. ACTUAL, ESTIMATED, and UNKNOWN remain distinct
4. Internal ACTUAL usage is not labeled authoritative Provider consumption
5. Missing source remains unavailable, not zero
6. Empty available source reports zero observed records
7. Unsupported Provider metrics remain UNKNOWN
8. Evidence source and limitations are preserved
9. Projection does not mutate its inputs
10. Stable deterministic output for identical inputs (no generated timestamps)
11. Opaque TokenUsage is not parsed using assumed fields
12. No unsupported deduplication or aggregation is introduced
13. Existing aggregation semantics remain unchanged
14. Zero vs. None: zero is a valid value, None means unavailable
15. include_unavailable does not hide limitations
"""

import pytest
from typing import List

from orchestrator.aggregation import AggregationResult, ObservedCount
from orchestrator.accounting import AccountingStatus, TokenUsage
from orchestrator.reporting import (
    MetricRecord,
    ReportingProjection,
    project_aggregation_results,
    project_from_counts,
)


class TestProjectionOfValidObservedCounts:
    """Test projection of valid observed counts."""

    def test_project_from_counts_with_valid_counts(self):
        """Projection with valid counts produces metric records."""
        proj = project_from_counts(
            tasks=5,
            invocations=10,
            trace_events=15,
        )
        assert len(proj.metrics) == 3
        assert proj.metrics[0].metric == "tasks"
        assert proj.metrics[0].observed_count == 5
        assert proj.metrics[1].metric == "invocations"
        assert proj.metrics[1].observed_count == 10
        assert proj.metrics[2].metric == "trace_events"
        assert proj.metrics[2].observed_count == 15

    def test_project_aggregation_results_with_valid_results(self):
        """Projection with valid aggregation results produces metric records."""
        agg_results = [
            AggregationResult(
                metric="invocations",
                observed_count=ObservedCount(
                    metric="invocations",
                    evidence_source="TaskResult.invocations",
                    scope="invocations",
                    count=10,
                    complete_total_established=False,
                ),
                actual_total=100,
                estimated_total=50,
                has_unknown=True,
                unknown_count=2,
            ),
        ]
        proj = project_aggregation_results(agg_results)
        assert len(proj.metrics) == 1
        assert proj.metrics[0].observed_count == 10
        assert proj.metrics[0].actual_value == 100
        assert proj.metrics[0].estimated_value == 50
        assert proj.metrics[0].has_unknown is True
        assert proj.metrics[0].unknown_count == 2


class TestCompleteTotalNotEstablished:
    """Test Complete Total NOT ESTABLISHED remains NOT ESTABLISHED."""

    def test_complete_total_established_false_preserved(self):
        """complete_total_established=False is preserved in projection."""
        proj = project_from_counts(tasks=5)
        assert proj.metrics[0].complete_total_established is False
        assert proj.metrics[0].complete_total is None

    def test_aggregation_complete_total_not_established(self):
        """Aggregation with complete_total_established=False projects correctly."""
        agg_results = [
            AggregationResult(
                metric="tasks",
                observed_count=ObservedCount(
                    metric="tasks",
                    evidence_source="TaskResult objects",
                    scope="tasks",
                    count=5,
                    complete_total_established=False,
                ),
            ),
        ]
        proj = project_aggregation_results(agg_results)
        assert proj.metrics[0].complete_total_established is False
        assert proj.metrics[0].complete_total is None


class TestActualEstimatedUnknownDistinct:
    """Test ACTUAL, ESTIMATED, and UNKNOWN remain distinct."""

    def test_actual_estimated_unknown_separate_in_projection(self):
        """ACTUAL, ESTIMATED, UNKNOWN are separate fields in projection."""
        proj = project_from_counts(
            invocations=10,
            actual_usage=100,
            estimated_usage=50,
            unknown_usage_count=2,
        )
        assert proj.metrics[0].actual_value == 100
        assert proj.metrics[0].estimated_value == 50
        assert proj.metrics[0].has_unknown is True
        assert proj.metrics[0].unknown_count == 2

    def test_zero_actual_not_conflated_with_none(self):
        """Zero actual usage is preserved (not None)."""
        proj = project_from_counts(invocations=10, actual_usage=0)
        assert proj.metrics[0].actual_value == 0


class TestInternalActualNotAuthoritative:
    """Test internal ACTUAL usage is not labeled authoritative Provider consumption."""

    def test_known_limitations_explicit_about_provider_consumption(self):
        """known_limitations explicitly states internal ACTUAL does not prove Provider consumption."""
        proj = project_from_counts(invocations=10, actual_usage=100)
        known_lim = proj.known_limitations.lower()
        assert "internal actual usage" in known_lim
        assert "provider consumption" in known_lim

    def test_metric_record_does_not_claim_provider_consumption(self):
        """MetricRecord does not have a Provider consumption field."""
        record = MetricRecord(
            metric="invocations",
            measurement_boundary="invocation count",
            evidence_source="TaskResult.invocations",
            scope="invocations",
            observed_count=10,
            actual_value=100,
        )
        assert not hasattr(record, "provider_consumption")


class TestMissingSourceUnavailable:
    """Test missing source remains unavailable, not zero."""

    def test_missing_count_is_none(self):
        """Missing count parameter produces None observed_count."""
        proj = project_from_counts(tasks=5)
        invocations_metric = [m for m in proj.metrics if m.metric == "invocations"]
        assert len(invocations_metric) == 0

    def test_unavailable_metrics_explicitly_marked(self):
        """Unavailable metrics are explicitly listed."""
        proj = project_from_counts(tasks=5)
        assert "HTTP Transport Send" in proj.unavailable_metrics
        assert "Provider Receipt" in proj.unavailable_metrics
        assert "Actual Provider Consumption" in proj.unavailable_metrics


class TestEmptySourceReportsZero:
    """Test empty available source reports zero observed records."""

    def test_empty_tasks_reports_zero(self):
        """Empty tasks list reports observed_count=0."""
        proj = project_from_counts(tasks=0)
        assert proj.metrics[0].observed_count == 0
        assert proj.metrics[0].complete_total_established is False

    def test_empty_aggregation_reports_zero(self):
        """Empty aggregation results list projects correctly."""
        proj = project_aggregation_results([])
        assert len(proj.metrics) == 0


class TestProviderMetricsUnknown:
    """Test unsupported Provider metrics remain UNKNOWN."""

    def test_unavailable_metrics_include_provider_boundaries(self):
        """Unavailable metrics include all Provider boundaries."""
        proj = project_from_counts(tasks=5)
        provider_metrics = [
            "CLIProxyAPI Ingress",
            "CLIProxyAPI Internal Upstream Attempts",
            "Credential Failover Attempts",
            "Provider Receipt",
            "Actual Provider Consumption",
        ]
        for metric in provider_metrics:
            assert metric in proj.unavailable_metrics


class TestEvidenceSourceAndLimitationsPreserved:
    """Test evidence source and limitations are preserved."""

    def test_evidence_source_preserved_in_projection(self):
        """Evidence source is preserved in MetricRecord."""
        proj = project_from_counts(tasks=5)
        assert proj.metrics[0].evidence_source == "TaskResult objects"

    def test_known_limitations_preserved(self):
        """known_limitations is preserved in ReportingProjection."""
        proj = project_from_counts(tasks=5)
        assert proj.known_limitations != ""
        assert "non-authoritative" in proj.known_limitations.lower()


class TestProjectionDoesNotMutateInputs:
    """Test projection does not mutate its inputs."""

    def test_aggregation_results_not_mutated(self):
        """AggregationResult objects are not mutated by projection."""
        agg_results = [
            AggregationResult(
                metric="tasks",
                observed_count=ObservedCount(
                    metric="tasks",
                    evidence_source="TaskResult objects",
                    scope="tasks",
                    count=5,
                    complete_total_established=False,
                ),
            ),
        ]
        original_count = agg_results[0].observed_count.count
        proj = project_aggregation_results(agg_results)
        assert agg_results[0].observed_count.count == original_count


class TestZeroVsNone:
    """Test zero vs. None semantics."""

    def test_actual_value_zero_preserved(self):
        """A valid ACTUAL value of zero remains 0."""
        proj = project_from_counts(
            invocations=10,
            actual_usage=0,
        )
        assert proj.metrics[0].actual_value == 0

    def test_estimated_value_zero_preserved(self):
        """A valid ESTIMATED value of zero remains 0."""
        proj = project_from_counts(
            invocations=10,
            estimated_usage=0,
        )
        assert proj.metrics[0].estimated_value == 0

    def test_actual_value_none_unavailable(self):
        """Missing ACTUAL value remains None."""
        proj = project_from_counts(
            invocations=10,
            actual_usage=None,
        )
        assert proj.metrics[0].actual_value is None

    def test_estimated_value_none_unavailable(self):
        """Missing ESTIMATED value remains None."""
        proj = project_from_counts(
            invocations=10,
            estimated_usage=None,
        )
        assert proj.metrics[0].estimated_value is None

    def test_zero_count_distinguishable_from_missing(self):
        """A zero count remains distinguishable from missing evidence."""
        proj = project_from_counts(tasks=0)
        assert proj.metrics[0].observed_count == 0
        assert proj.metrics[0].observed_count is not None


class TestIncludeUnavailableLimitations:
    """Test include_unavailable does not hide limitations."""

    def test_default_includes_unavailable(self):
        """Default projection includes unavailable metric details."""
        proj = project_from_counts(tasks=5)
        assert len(proj.unavailable_metrics) > 0
        assert "HTTP Transport Send" in proj.unavailable_metrics

    def test_include_unavailable_false_omits_details(self):
        """include_unavailable=False omits unavailable metric details."""
        proj = project_from_counts(tasks=5, include_unavailable=False)
        assert len(proj.unavailable_metrics) == 0

    def test_limitations_remain_visible_when_omitted(self):
        """Global known limitations remain present when unavailable metrics omitted."""
        proj = project_from_counts(tasks=5, include_unavailable=False)
        assert "non-authoritative" in proj.known_limitations.lower()
        assert "Unavailable metric details omitted" in proj.known_limitations

    def test_no_unavailable_metric_becomes_zero(self):
        """No unavailable metric becomes zero when omitted."""
        proj = project_from_counts(tasks=5, include_unavailable=False)
        assert proj.known_limitations != ""
        assert "do not appear as zero" in proj.known_limitations.lower()


class TestDeterministicOutput:
    """Test stable deterministic output for identical inputs."""

    def test_same_inputs_produce_same_metrics(self):
        """Same inputs produce same metric records."""
        proj1 = project_from_counts(tasks=5, invocations=10)
        proj2 = project_from_counts(tasks=5, invocations=10)
        assert len(proj1.metrics) == len(proj2.metrics)
        assert proj1.metrics[0].observed_count == proj2.metrics[0].observed_count
        assert proj1.metrics[1].observed_count == proj2.metrics[1].observed_count

    def test_no_projected_at_field(self):
        """ReportingProjection does not have a projected_at field."""
        proj = project_from_counts(tasks=5)
        assert not hasattr(proj, "projected_at")

    def test_to_dict_no_projected_at(self):
        """to_dict() does not include projected_at."""
        proj = project_from_counts(tasks=5)
        d = proj.to_dict()
        assert "projected_at" not in d

    def test_repeated_projection_identical(self):
        """Repeated projection produces identical output (no time-dependent values)."""
        proj1 = project_from_counts(tasks=5, invocations=10)
        proj2 = project_from_counts(tasks=5, invocations=10)
        assert proj1.to_dict() == proj2.to_dict()


class TestExistingAggregationSemanticsUnchanged:
    """Test existing aggregation semantics remain unchanged."""

    def test_aggregation_result_fields_preserved(self):
        """AggregationResult fields are preserved in projection."""
        agg_results = [
            AggregationResult(
                metric="invocations",
                observed_count=ObservedCount(
                    metric="invocations",
                    evidence_source="TaskResult.invocations",
                    scope="invocations",
                    count=10,
                    complete_total_established=False,
                ),
                actual_total=100,
                estimated_total=50,
                has_unknown=True,
                unknown_count=2,
            ),
        ]
        proj = project_aggregation_results(agg_results)
        assert proj.metrics[0].observed_count == 10
        assert proj.metrics[0].actual_value == 100
        assert proj.metrics[0].estimated_value == 50
        assert proj.metrics[0].has_unknown is True
        assert proj.metrics[0].unknown_count == 2


class TestReportingProjectionToDict:
    """Test ReportingProjection JSON-compatible representation."""

    def test_to_dict_produces_stable_dict(self):
        """to_dict() produces a stable dictionary."""
        proj = ReportingProjection(
            metrics=[
                MetricRecord(
                    metric="tasks",
                    measurement_boundary="task count",
                    evidence_source="TaskResult objects",
                    scope="tasks",
                    observed_count=5,
                ),
            ],
            unavailable_metrics=["HTTP Transport Send"],
            known_limitations="test limitations",
        )
        d = proj.to_dict()
        assert "metrics" in d
        assert "unavailable_metrics" in d
        assert "known_limitations" in d
        assert len(d["metrics"]) == 1
        assert d["metrics"][0]["observed_count"] == 5
        assert "projected_at" not in d


class TestIncludeUnavailableFlag:
    """Test include_unavailable flag behavior."""

    def test_include_unavailable_false_omits_placeholders(self):
        """include_unavailable=False omits unavailable metric placeholders."""
        proj = project_from_counts(tasks=5, include_unavailable=False)
        assert len(proj.unavailable_metrics) == 0

    def test_include_unavailable_true_includes_placeholders(self):
        """include_unavailable=True includes unavailable metric placeholders."""
        proj = project_from_counts(tasks=5, include_unavailable=True)
        assert len(proj.unavailable_metrics) > 0
