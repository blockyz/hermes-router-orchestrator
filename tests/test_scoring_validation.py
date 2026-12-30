"""Validation/uncertainty boundary tests for submitted assessment snapshots."""

import math
from copy import deepcopy

import pytest
from test_scoring_extended import operational_fixture
from test_scoring_pipeline import snapshot

from router import scoring as s


@pytest.mark.parametrize(
    "path,value",
    [
        ("e2e_floor", -1),
        ("content_floor", 2),
        ("quality_floor", math.nan),
        ("quality_floor", None),
        ("content_floor", None),
        ("critical_max", -1),
    ],
)
def test_invalid_thresholds_rejected(path, value):
    data = snapshot()
    data["profile"]["requirements"][path] = value
    with pytest.raises(ValueError):
        s.assess(data)


@pytest.mark.parametrize("field", ["model", "provider"])
@pytest.mark.parametrize(
    "value", ["MISSING", None, "UNKNOWN", " unknown ", "", " ", 42]
)
def test_unresolved_identity_cannot_qualify(field, value):
    data = snapshot(2000)
    assert s.assess(data)["assessments"][0]["qualification"] == "QUALIFIED"
    candidate = data["candidates"][0]
    if value == "MISSING":
        del candidate[field]
    else:
        candidate[field] = value
    report = s.assess(data)
    result = report["assessments"][0]
    assert result["qualification"] == "INDETERMINATE"
    assert result["gates"]["evidence"] == "INDETERMINATE"
    assert field.upper() + "_IDENTITY_UNRESOLVED" in result["reasons"]
    assert result["preference_tier"] is None
    assert report["qualified_cohort"] == []


def test_conflicting_evidence_cannot_supply_disqualifying_event():
    data = snapshot()
    data["candidates"][0]["conflict"] = True
    data["candidates"][0]["observations"][0]["critical"] = 1
    data["profile"]["requirements"]["critical_individually_disqualifying"] = True
    assert s.assess(data)["assessments"][0]["qualification"] == "INDETERMINATE"


def test_agentic_and_coordinator_require_direct_specific_capabilities():
    data = snapshot(2000)
    data["profile"]["mode"] = "AGENTIC"
    assert s.assess(data)["assessments"][0]["gates"]["mode"] == "INDETERMINATE"
    data = snapshot(2000)
    data["profile"]["role"] = "COORDINATOR"
    for row in data["candidates"][0]["observations"]:
        row["grades"] = [1] * 7
    assert s.assess(data)["assessments"][0]["gates"]["role"] == "INDETERMINATE"


def test_full_equivalence_operational_and_coprimary_path():
    # Large SYNTHETIC independent cohort required by conservative Hoeffding,
    # not evidence for any real model and not counts borrowed from attempts.
    data = snapshot(50000)
    data["comparison_comparable"] = True
    op = operational_fixture()
    op["resource_bound"] = 5
    op["executions"] = [
        {
            "scenario": r["scenario"],
            "accepted": 1,
            "technical": 1,
            "latency": 10,
            "resource": 5,
            "deadline": 1,
        }
        for r in data["candidates"][0]["observations"]
    ]
    data["candidates"][0]["operational"] = op
    other = deepcopy(data["candidates"][0])
    other["route"] = "synthetic-second"
    data["candidates"].append(other)
    report = s.assess(data)
    assert report["comparisons"][0]["quality_relationship"] == "EQUIVALENT"
    assert report["comparisons"][0]["operational_relationship"] == "EQUIVALENT"
    assert [a["preference_tier"] for a in report["assessments"]] == ["CO-PRIMARY"] * 2
    other["operational"]["unit"] = "incomparable-tokens"
    report = s.assess(data)
    assert report["comparisons"][0]["quality_relationship"] == "EQUIVALENT"
    assert (
        report["comparisons"][0]["operational_relationship"] == "INSUFFICIENT_EVIDENCE"
    )
    assert all(
        a["preference_tier"] == "QUALIFIED_UNRANKED" for a in report["assessments"]
    )
