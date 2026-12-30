"""Synthetic snapshots only; none represent evaluated providers/models."""

from copy import deepcopy

import pytest

from router import scoring as s


def snapshot(n=2):
    profile = {
        "role": "SPECIALIST",
        "category": "IMPLEMENTATION",
        "subtype": "FOCUSED_CHANGE",
        "complexity": "LOW",
        "risk": "LOW",
        "mode": "ONE_SHOT",
        "workflow": "bounded",
        "requirements": {
            "capabilities": ["contract"],
            "e2e_floor": 0.8,
            "reliability_floors": {"workflow": 0.8},
            "critical_max": 0.01,
        },
    }
    candidate = {
        "route": "synthetic-route",
        "model": "synthetic-model",
        "provider": "synthetic-provider",
        "profile": profile,
        "applicability": "DIRECT",
        "source": "synthetic-fixture",
        "provenance": "INDEPENDENTLY_VERIFIED",
        "independent": True,
        "valid": True,
        "representative": True,
        "conflict": False,
        "capabilities": {"contract": "VERIFIED"},
        "role_evidence": True,
        "mode_evidence": True,
        "observations": [
            {
                "scenario": f"scenario-{i}",
                "content": 1,
                "e2e": 1,
                "grades": [1] * 5,
                "critical": 0,
                "reliability": {"workflow": 1},
                "attempts": 1,
                "workflows": 1,
            }
            for i in range(n)
        ],
    }
    return {
        "policy_version": "v1.0-test",
        "inventory_version": "fixture-v1",
        "evidence_snapshot": "fixture-snapshot",
        "assessment_date": "2026-12-30",
        "profile": profile,
        "candidates": [candidate],
    }


def test_rubric_gate_and_missing_evidence_are_not_scores():
    assert s.grade("IMPLEMENTATION", [1, 0, 0, 0, 0]) == 45
    assert s.grade("COORDINATOR", [1] * 7) == 100
    assert s.grade("IMPLEMENTATION", [1] * 4) is None
    with pytest.raises(ValueError):
        s.grade("IMPLEMENTATION", [0.6] * 5)
    assert (
        s.grade("IMPLEMENTATION", [0.6] * 5, method="defined continuous evaluator")
        == 60
    )
    assert s.gate(["INDETERMINATE", "FAIL"]) == "FAIL"
    assert s.minimum((0.7, 0.9), 0.8) == "INDETERMINATE"
    assert s.maximum((0.01, 0.03), 0.01) == "INDETERMINATE"
    report = s.assess(snapshot())
    assert report["advisory_only"] and not report["automatic_activation"]
    assert report["assessments"][0]["qualification"] == "INDETERMINATE"
    empty = snapshot(0)
    result = s.assess(empty)["assessments"][0]
    assert result["quality"]["estimate"] is None
    assert result["quality_score"] == "NOT_PRODUCED"


def test_profile_independence_and_denominators():
    data = snapshot(3)
    obs = data["candidates"][0]["observations"]
    obs[1].update(content=None, e2e=0, grades=None)
    obs[2].update(content=None, e2e=None, grades=None)
    result = s.assess(data)["assessments"][0]
    assert result["content"]["adjudicated"] == 1
    assert result["e2e"]["adjudicated"] == 2
    assert result["e2e"]["possible"] == (1 / 3, 2 / 3)
    obs[1]["scenario"] = obs[0]["scenario"]
    result = s.assess(data)["assessments"][0]
    assert result["qualification"] == "INDETERMINATE"
    assert "DEPENDENT_SCENARIOS" in result["reasons"]
    assert result["content"]["bounds"] is None
    data = snapshot()
    data["candidates"][0]["profile"]["mode"] = "AGENTIC"
    # deepcopy required: no inferred cross-mode qualification.
    data["profile"] = deepcopy(data["profile"])
    data["profile"]["mode"] = "ONE_SHOT"
    assert s.assess(data)["assessments"][0]["qualification"] == "INDETERMINATE"


def test_paired_unknowns_preserved_and_quality_conflicts():
    left = snapshot(3)["candidates"][0]["observations"]
    right = deepcopy(left)
    left[0]["e2e"] = None
    result = s.paired(left, right, 0.05)
    assert result["E"]["n"] == 3
    assert result["E"]["possible"] == (-1 / 3, 0)
    assert result["E"]["unknown_pairs"] == 1
    assert (
        s.quality_relation({"C": (0.04, 0.05), "E": (-0.05, -0.04), "Q": (0, 1)}, "LOW")
        == "INCOMPARABLE"
    )
    assert (
        s.quality_relation({"C": (0, 0.01), "E": (0, 0.01), "Q": (-1, 1)}, "LOW")
        == "EQUIVALENT"
    )
    assert (
        s.quality_relation({"C": (0, 0.01), "E": (0, 0.01), "Q": (4, 5)}, "LOW")
        == "SUPERIOR"
    )


def test_operational_profiles_and_nontransitive_tiers():
    for profile, weights in s.OPERATIONAL_PROFILES.items():
        assert sum(weights) == pytest.approx(1)
        assert s.operational_score((80, 60, 40), profile) == pytest.approx(
            sum(a * b for a, b in zip(weights, (80, 60, 40)))
        )
        assert s.operational_score((80, None, 40), profile) is None
    assert s.tiers(["a"], {}) == {"a": "QUALIFIED_UNRANKED"}
    relations = {
        ("a", "b"): "EQUIVALENT",
        ("b", "a"): "EQUIVALENT",
        ("b", "c"): "EQUIVALENT",
        ("c", "b"): "EQUIVALENT",
    }
    assert set(s.tiers(["a", "b", "c"], relations).values()) == {"QUALIFIED_UNRANKED"}
    relations.update({("a", "b"): "PREFERRED", ("a", "c"): "PREFERRED"})
    assert s.tiers(["a", "b", "c"], relations) == {
        "a": "PRIMARY",
        "b": "SECONDARY",
        "c": "SECONDARY",
    }
