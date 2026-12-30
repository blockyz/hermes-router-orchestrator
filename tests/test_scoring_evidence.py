"""Deterministic SYNTHETIC evidence; not real route qualification."""

from copy import deepcopy

from test_scoring_pipeline import snapshot

from router.intelligence import query


def bundle(n=2):
    data = snapshot(n)
    c = data["candidates"][0]
    c["fingerprint"] = {
        "model_revision": "synthetic-v1",
        "serving_configuration": "synthetic-serving",
        "acceptance_method": "synthetic-deterministic",
        "scenario_set": "synthetic-set",
        "prompt_context_reference": "synthetic-reference",
        "tool_adapter_environment": "none",
        "generation_settings": "fixed",
        "budgets": "synthetic-bound",
        "retry_fallback_policy": "none",
        "observed_at": "2026-12-30",
    }
    return {
        "purpose": "SYNTHETIC",
        "snapshots": [data],
        "inventory": [
            {
                "route": c["route"],
                "model": c["model"],
                "provider": c["provider"],
                "model_revision": "synthetic-v1",
                "serving_configuration": "synthetic-serving",
                "main_assignment": "UNKNOWN",
                "operational_designation": "RESERVE",
                "facts": {},
            }
        ],
    }


def test_untrusted_assertions_never_qualify_or_create_ledger(tmp_path):
    data = bundle(1000)
    before = deepcopy(data)
    result = query(str(tmp_path / "absent.db"), {"assess_evidence": data})
    assert result["trust"]["status"] == "UNREVIEWED"
    a = result["reports"][0]["assessments"][0]
    assert a["qualification"] == "INDETERMINATE"
    assert a["quality_score"] == "NOT_PRODUCED"
    assert a["counts"]["independent_scenarios"] == 0
    assert data == before
    assert not list(tmp_path.iterdir())


def test_four_views_share_assessment_ids_and_do_not_inherit_scope():
    result = query("unused.db", {"assess_evidence": bundle()})
    views = result["matrices"]
    assert set(views) == {"A", "B", "C", "D"}
    d = views["D"][0]
    aid = d["assessment_id"]
    assert views["A"][0]["roles"]["SPECIALIST"]["ONE_SHOT"][0]["assessment_id"] == aid
    assert views["A"][0]["roles"]["COORDINATOR"]["ONE_SHOT"] == []
    assert views["A"][0]["roles"]["SPECIALIST"]["AGENTIC"] == []
    assert (
        views["B"][0]["workloads"]["coding_implementation"][0]["assessment_id"] == aid
    )
    assert views["B"][0]["workloads"]["security_review"] == []
    assert views["C"][0]["facts"]["documented_context"]["status"] == "UNKNOWN"
    assert d["qualified_risk"] == []
    assert d["assessed_risk"] == ["LOW"]
    assert d["snapshot"]["inventory_version"] == "fixture-v1"
    assert views["A"][0]["main_assignment"] == "UNKNOWN"
