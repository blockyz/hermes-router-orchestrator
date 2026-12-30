import math
from copy import deepcopy

import pytest
from test_scoring_pipeline import snapshot

from router import scoring as s
from router import scoring_math as sm


def test_all_rubric_and_risk_vectors():
    expected = [
        (45, 20, 15, 10, 10),
        (35, 30, 20, 10, 5),
        (50, 25, 15, 5, 5),
        (40, 25, 20, 10, 5),
        (30, 25, 20, 15, 10),
        (35, 25, 15, 15, 10),
        (35, 25, 15, 15, 10),
        (35, 25, 20, 15, 5),
        (35, 20, 20, 15, 10),
        (20, 20, 15, 15, 15, 10, 5),
    ]
    assert list(s.RUBRICS.values()) == expected
    for name, weights in s.RUBRICS.items():
        assert sum(weights) == 100
        assert s.grade(name, [1] * len(weights)) == 100
        for i, weight in enumerate(weights):
            assert s.grade(name, [int(i == j) for j in range(len(weights))]) == weight
    assert list(s.RISK.values()) == [
        (75, 0.8, 0.1, 0.03, 3),
        (82, 0.9, 0.05, 0.02, 2),
        (88, 0.95, 0.05, 0.01, 1),
        (92, 0.99, 0.01, 0.005, 0.5),
    ]


def test_qualified_snapshot_and_fail_closed_scope():
    data = snapshot(2000)
    report = s.assess(data)
    assert report["assessments"][0]["qualification"] == "QUALIFIED"
    assert report["status"] == "QUALIFIED_UNRANKED"
    assert report == s.assess(deepcopy(data))
    data["candidates"][0]["role_evidence"] = False
    assert s.assess(data)["assessments"][0]["qualification"] == "INDETERMINATE"
    data["candidates"][0]["capabilities"]["contract"] = "UNSUPPORTED"
    assert s.assess(data)["assessments"][0]["qualification"] == "NOT_QUALIFIED"


def test_unknowns_critical_and_mandatory_floors():
    data = snapshot(1000)
    candidate = data["candidates"][0]
    candidate["observations"][0]["critical"] = 1
    data["profile"]["requirements"]["critical_individually_disqualifying"] = True
    assert s.assess(data)["assessments"][0]["gates"]["critical"] == "FAIL"
    data = snapshot(2000)
    data["profile"]["requirements"].pop("critical_max")
    assert s.assess(data)["assessments"][0]["gates"]["critical"] == "INDETERMINATE"
    summary = s.binary_summary([1] * 1000 + [None] * 1000, 0.05)
    assert summary["estimate"] == 1
    assert s.minimum(summary["completion_bounds"], 0.8) == "INDETERMINATE"
    data = snapshot(1)
    data["candidates"][0]["observations"][0].update(
        content=None, content_evaluable=False, e2e=0
    )
    result = s.assess(data)["assessments"][0]
    assert result["content"]["unknown"] == 0
    assert result["content"]["adjudicated"] == 0
    assert result["e2e"]["failures"] == 1


def operational_fixture():
    return {
        "measurement_status": "ACTUAL",
        "comparable": True,
        "unit": "credits",
        "accounting": "fixture-accounting-v1",
        "scope": "TASK_EXECUTION",
        "anchor_version": "fixture-anchors-v1",
        "workload": "bounded",
        "profile": "BALANCED",
        "anchors": {
            "failure": [0.001, 0.05],
            "p50": [1, 100],
            "p95": [2, 200],
            "resource": [1, 100],
        },
        "resource_bound": 100,
        "executions": [
            {
                "scenario": f"s{i}",
                "accepted": 1,
                "technical": 1,
                "latency": 10,
                "resource": 5,
                "deadline": 1,
            }
            for i in range(1000)
        ],
    }


def test_operational_pipeline_actual_units_uncertainty_and_unknown():
    evidence = operational_fixture()
    result = s.operational_metrics(evidence, 0.05)
    assert result["resources"]["per_accepted"] == 5
    assert result["latency"]["p50"] == result["latency"]["p95"] == 10
    assert result["latency"]["score"] == pytest.approx(
        0.4 * sm.normalize(10, 1, 100) + 0.6 * sm.normalize(10, 2, 200)
    )
    assert result["score"] is not None
    assert result["bounds"] is not None
    assert result["deadline"]["estimate"] == 1
    assert result["component_family"]["bounds"] == 6
    evidence["executions"][0]["resource"] = None
    assert s.operational_metrics(evidence, 0.05)["score"] is None
    evidence = operational_fixture()
    evidence["measurement_status"] = "ESTIMATED"
    result = s.operational_metrics(evidence, 0.05)
    assert result["score"] is None
    assert "MEASUREMENT_NOT_ACTUAL_OR_VALIDATED" in result["reasons"]
    evidence = operational_fixture()
    evidence["resource_bound"] = None
    result = s.operational_metrics(evidence, 0.05)
    assert result["score"] is not None
    assert result["bounds"] is None
    assert s.operational_relation(result["bounds"], (80, 90)) == "INSUFFICIENT_EVIDENCE"


def test_operational_and_tier_interval_decisions():
    assert s.operational_relation((90, 95), (70, 80)) == "PREFERRED"
    assert s.operational_relation((70, 80), (90, 95)) == "LESS_PREFERRED"
    assert s.operational_relation((80, 81), (80, 81)) == "EQUIVALENT"
    assert s.operational_relation((70, 95), (70, 95)) == "UNRESOLVED"
    rel = {
        ("a", "b"): "EQUIVALENT",
        ("b", "a"): "EQUIVALENT",
        ("a", "c"): "PREFERRED",
        ("b", "c"): "PREFERRED",
    }
    assert s.tiers(["a", "b", "c"], rel) == {
        "a": "CO-PRIMARY",
        "b": "CO-PRIMARY",
        "c": "SECONDARY",
    }
    assert sm.normalized_interval((1, math.inf), 1, 100) == (0, 100)


def test_quantile_tail_coverage_and_context():
    # Independent direct finite binomial sum checks (not beta-CDF inversion).
    for n in (1, 3, 10, 30):
        for p in (0.5, 0.95):
            lo, hi = sm.quantile_interval(list(range(1, n + 1)), p, 0.05)
            l, u = int(lo), int(hi) if math.isfinite(hi) else n + 1
            pmf = [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]
            assert sum(pmf[:l]) <= 0.025 + 1e-12
            assert sum(pmf[u:]) <= 0.025 + 1e-12
    assert s.context_capacity(
        [1000, 800], verified=700, overhead=50, reserved=100, shared=True
    ) == {"upper": 800, "usable": 550}
    assert (
        s.context_capacity(
            [1000], verified=700, overhead=50, reserved=100, shared=False
        )["usable"]
        is None
    )
