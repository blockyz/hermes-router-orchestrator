import json
import math

import pytest
from test_scoring_extended import operational_fixture
from test_scoring_pipeline import snapshot

from router import scoring as s
from router import scoring_math as sm


def test_cp_against_independent_binomial_sum():
    for n in (5, 20, 60):
        for x in range(1, n):
            lo, hi = sm.binomial_bounds(x, n, 0.025)
            assert sum(
                math.comb(n, k) * lo**k * (1 - lo) ** (n - k) for k in range(x, n + 1)
            ) == pytest.approx(0.025, abs=1e-10)
            assert sum(
                math.comb(n, k) * hi**k * (1 - hi) ** (n - k) for k in range(x + 1)
            ) == pytest.approx(0.025, abs=1e-10)


def test_missing_grades_and_comparison_assumptions_stay_unresolved():
    rows = snapshot(2)["candidates"][0]["observations"]
    rows[0]["grades"] = None
    assert s.paired(rows, rows, 0.05)["Q"]["n"] == 1
    data = snapshot(1000)
    data["candidates"][0]["observations"][0]["grades"] = None
    a = s.assess(data)["assessments"][0]
    assert a["quality_score"] == "NOT_PRODUCED"
    assert a["gates"]["quality"] == "INDETERMINATE"


def test_operational_unbounded_intervals_are_json_safe_at_query_boundary():
    from router.intelligence import query

    data = snapshot(2)
    evidence = operational_fixture()
    evidence["executions"] = evidence["executions"][:2]
    for i, r in enumerate(evidence["executions"]):
        r["scenario"] = f"scenario-{i}"
    data["candidates"][0]["operational"] = evidence
    report = query("unused.db", {"score_snapshot": data})
    assert json.loads(json.dumps(report, allow_nan=False))["advisory_only"]


def test_rejected_outputs_do_not_enter_grade_or_paired_q():
    rows = snapshot(2)["candidates"][0]["observations"]
    rows[0]["content"] = 0
    assert s.paired(rows, rows, 0.05)["Q"]["n"] == 1
    assert (
        s.paired(rows, rows, 0.05)["marginals"]["left"]["accepted_quality_mean"] == 100
    )
