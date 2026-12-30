"""SYNTHETIC boundary regression and standalone worker integration."""

import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from test_scoring_evidence import bundle
from test_scoring_evidence_more import reviewed

from router.scoring_evidence import assess_evidence, fingerprint


def test_multiple_sparse_profiles_have_shared_refs_without_inheritance():
    data = bundle()
    second = deepcopy(data["snapshots"][0])
    second["profile"]["category"] = "REVIEW"
    second["profile"]["subtype"] = "CODE_REVIEW"
    second["profile"]["risk"] = "HIGH"
    second["candidates"][0]["profile"] = deepcopy(second["profile"])
    data["snapshots"].append(second)
    report = assess_evidence(data)
    assert len(report["matrices"]["D"]) == 2
    workloads = report["matrices"]["B"][0]["workloads"]
    assert len(workloads["code_review"]) == len(workloads["coding_implementation"]) == 1
    assert workloads["security_review"] == []
    assert len(report["matrices"]["A"][0]["roles"]["SPECIALIST"]["ONE_SHOT"]) == 2
    ids = [d["assessment_id"] for d in report["matrices"]["D"]]
    assert len(set(ids)) == 2
    assert report["matrices"]["C"][0]["assessment_ids"] == ids


def test_repeated_scenarios_do_not_acquire_independence_from_review():
    data = bundle()
    c = data["snapshots"][0]["candidates"][0]
    c["observations"][1]["scenario"] = c["observations"][0]["scenario"]
    result = assess_evidence(data, trusted_review=reviewed(data))
    a = result["reports"][0]["assessments"][0]
    assert a["qualification"] == "INDETERMINATE"
    assert a["counts"]["independent_scenarios"] == 0
    assert a["quality_score"] == "NOT_PRODUCED"


def test_review_references_and_unreviewed_operational_measurements_retained():
    data = bundle()
    c = data["snapshots"][0]["candidates"][0]
    c["operational"] = {
        "measurement_status": "ESTIMATED",
        "unit": "synthetic-credit",
        "executions": [],
    }
    result = assess_evidence(data, trusted_review=reviewed(data))
    v = result["validation"][0]
    assert v["review_evidence_references"] == ["synthetic-fixture"]
    assert v["operational_submission"]["measurement_status"] == "ESTIMATED"
    assert result["reports"][0]["assessments"][0]["operational_score"] == "NOT_PRODUCED"


def test_worker_derived_views_without_ledger_or_home_mutation(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-IB", str(root / "skills/model-intelligence/worker.py")],
        input=json.dumps({"assess_evidence": bundle()}),
        capture_output=True,
        text=True,
        env=os.environ | {"HERMES_HOME": str(tmp_path)},
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert set(report["matrices"]) == {"A", "B", "C", "D"}
    assert report["bundle_sha256"] == fingerprint(bundle())
    assert report["trust"]["status"] == "UNREVIEWED"
    assert not list(tmp_path.iterdir())


def test_matrix_pairwise_relationship_orientation_is_not_hidden():
    from router.scoring_matrices import derive_matrices

    data = bundle()
    result = assess_evidence(data)
    report = result["reports"][0]
    other = deepcopy(report["assessments"][0])
    other["route"] = "synthetic-other"
    report["assessments"].append(other)
    v = deepcopy(result["validation"][0])
    v["route"] = "synthetic-other"
    v["assessment_id"] = "synthetic-other-assessment"
    result["validation"].append(v)
    inv = deepcopy(data["inventory"][0])
    inv["route"] = "synthetic-other"
    data["inventory"].append(inv)
    report["comparisons"] = [
        {
            "left": "synthetic-route",
            "right": "synthetic-other",
            "quality_relationship": "SUPERIOR",
            "operational_relationship": "NOT_APPLICABLE",
        }
    ]
    matrices = derive_matrices(result, data["inventory"])
    assert matrices["D"][0]["quality_relationship"] == "SUPERIOR"
    assert matrices["D"][1]["quality_relationship"] == "INFERIOR"


@pytest.mark.parametrize("mutation", ["duplicate", "missing-route", "nan", "bad-fact"])
def test_invalid_bundle_refuses(mutation):
    data = bundle()
    if mutation == "duplicate":
        data["snapshots"].append(deepcopy(data["snapshots"][0]))
    elif mutation == "missing-route":
        data["inventory"] = []
    elif mutation == "nan":
        data["snapshots"][0]["candidates"][0]["observations"][0]["grades"][0] = float(
            "nan"
        )
    else:
        data["inventory"][0]["facts"]["documented_context"] = [{"value": 100}]
    with pytest.raises(ValueError):
        assess_evidence(data)
