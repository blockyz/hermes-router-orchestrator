import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

from test_scoring_extended import operational_fixture
from test_scoring_pipeline import snapshot

from router import scoring as s
from router.intelligence import query


def test_explicit_query_no_database_creation(tmp_path):
    db = tmp_path / "must-not-exist.db"
    data = snapshot()
    result = query(str(db), {"score_snapshot": data})
    assert result["contract_version"] == "v1.0"
    assert not db.exists()
    assert result["advisory_only"]


def test_worker_scoring_without_ledger_or_home_mutation(tmp_path):
    worker = Path(__file__).resolve().parents[1] / "skills/model-intelligence/worker.py"
    result = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps({"score_snapshot": snapshot()}),
        capture_output=True,
        text=True,
        env=os.environ | {"HERMES_HOME": str(tmp_path)},
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["dispatch_authorized"] is False
    assert not list(tmp_path.iterdir())


def test_operational_snapshot_integration_and_comparison_key():
    data = snapshot(1000)
    op = operational_fixture()
    for i, row in enumerate(op["executions"]):
        row["scenario"] = f"scenario-{i}"
    data["candidates"][0]["operational"] = op
    other = deepcopy(data["candidates"][0])
    other["route"] = "synthetic-other"
    data["candidates"].append(other)
    report = s.assess(data)
    assert report["assessments"][0]["operational_score"] != "NOT_PRODUCED"
    assert report["comparisons"][0]["quality_relationship"] == "UNRESOLVED"
    assert report["comparisons"][0]["operational_relationship"] == "NOT_APPLICABLE"
    # Deliberately incomparable units must never support an operational winner.
    other["operational"]["unit"] = "tokens"
    report = s.assess(data)
    assert report["comparisons"][0]["operational_relationship"] != "PREFERRED"


def test_invalid_evidence_cannot_establish_failures_outside_profile():
    data = snapshot()
    c = data["candidates"][0]
    c["profile"] = deepcopy(c["profile"])
    c["profile"]["mode"] = "AGENTIC"
    c["capabilities"]["contract"] = "UNSUPPORTED"
    c["observations"][0]["critical"] = 1
    data["profile"]["requirements"]["critical_individually_disqualifying"] = True
    assert s.assess(data)["assessments"][0]["qualification"] == "INDETERMINATE"
