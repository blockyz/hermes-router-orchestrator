"""Offline, on-demand diagnostics never grant execution or expose payloads."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

WORKER = Path(__file__).resolve().parents[1] / "skills/model-intelligence/worker.py"


def inspect(tmp_path, report):
    db = tmp_path / "advanced-router-runtime/router.db"
    db.parent.mkdir(exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE host_runs(run TEXT PRIMARY KEY,context TEXT,report TEXT)")
        conn.execute("INSERT INTO host_runs VALUES(?,?,?)", (
            "run-diagnostic", json.dumps({"prompt": "PRIVATE_PROMPT"}),
            json.dumps(report) if report is not None else None,
        ))
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    result = subprocess.run(
        [sys.executable, "-IB", str(WORKER)],
        input=json.dumps({"inspect_run": "run-diagnostic"}),
        text=True, capture_output=True, timeout=20, check=False,
        env={**os.environ, "HERMES_HOME": str(tmp_path)},
    )
    assert result.returncode == 0, result.stderr
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before
    return json.loads(result.stdout)


def test_inspect_adds_bounded_failure_summary_without_changing_evidence(tmp_path):
    report = {
        "status": "FAILED", "model_calls": 1,
        "error_message": "PRIVATE_ERROR", "output": "PRIVATE_OUTPUT",
        "task_outputs": {
            "first": {"status": "failed", "attempts": [{
                "failure_category": "provider_server_error", "settlement": "CONSUMED",
                "invocation_outcome": "FAILED", "error_message": "PRIVATE_SECRET",
            }], "recovery_routing": {
                "capacity": "NO_ELIGIBLE_MODEL", "reason": "PRIVATE_REASON",
                "rejected": [{"model_id": "PRIVATE_MODEL", "reasons": [
                    "internal_capacity_exceeded", "PRIVATE_REJECTION",
                ]}],
            }},
            "dependent": {"status": "blocked", "attempts": []},
        },
    }
    result = inspect(tmp_path, report)
    assert result["report"] == report
    diagnostic = result["diagnostics"]
    assert diagnostic["run_id"] == "run-diagnostic"
    assert diagnostic["status"] == "FAILED"
    assert diagnostic["counts"] == {"tasks": 2, "attempts": 1, "model_calls": 1, "blocked_tasks": 1}
    assert diagnostic["failure_categories"] == ["provider_server_error"]
    assert diagnostic["admission_blockers"] == ["internal_capacity_exceeded"]
    assert diagnostic["replay"] == "NOT_AUTHORIZED"
    assert diagnostic["next_action"] == "REVIEW_RECORDED_ADMISSION_BLOCKERS"
    assert "PRIVATE" not in json.dumps(diagnostic)


def test_actual_operational_unknown_failure_is_visible_without_inventing_timeout(tmp_path):
    diagnostic = inspect(tmp_path, {
        "status": "FAILED", "model_calls": 1,
        "task_outputs": {"verify": {
            "status": "failed", "failure_category": "unknown-outcome",
            "execution_outcome": "unknown", "attempts": [{
                "failure_category": "unknown-outcome",
                "invocation_outcome": "UNKNOWN", "settlement": "UNKNOWN_OUTCOME",
            }],
        }},
    })["diagnostics"]
    assert diagnostic["failure_categories"] == ["unknown-outcome"]
    assert diagnostic["replay"] == "PROHIBITED_UNKNOWN_OUTCOME"
    assert diagnostic["next_action"] == "RECONCILE_WITHOUT_REPLAY"


@pytest.mark.parametrize("report", [
    {"status": "BLOCKED", "parent_accepted": False, "model_calls": 0,
     "outcome": "Preflight rejected; no dispatch"},
    {"status": "PARTIALLY_SUCCEEDED", "model_calls": 1,
     "settlement": [["CONSUMED", "recorded-time"]],
     "task_outputs": {
         "one": {"status": "success", "attempts": [{
             "invocation_outcome": "COMPLETED_SUCCESSFULLY", "settlement": "CONSUMED",
         }]},
         "two": {"status": "blocked", "attempts": []},
     }},
])
def test_known_terminal_status_is_not_dispatch_uncertainty(tmp_path, report):
    diagnostic = inspect(tmp_path, report)["diagnostics"]
    assert diagnostic["status"] == report["status"]
    assert diagnostic["replay"] == "NOT_AUTHORIZED"
    assert diagnostic["next_action"] == "INSPECT_RECORDED_EVIDENCE"


@pytest.mark.parametrize("status", ["BLOCKED", "PARTIALLY_SUCCEEDED"])
def test_terminal_label_never_hides_unknown_settlement(tmp_path, status):
    diagnostic = inspect(tmp_path, {
        "status": status, "model_calls": 1,
        "settlement": [["UNKNOWN_OUTCOME", "recorded-time"]],
    })["diagnostics"]
    assert diagnostic["status"] == status
    assert diagnostic["replay"] == "PROHIBITED_UNKNOWN_OUTCOME"
    assert diagnostic["next_action"] == "RECONCILE_WITHOUT_REPLAY"


def test_successful_admission_does_not_label_rejected_alternatives_as_blockers(tmp_path):
    diagnostic = inspect(tmp_path, {
        "status": "SUCCEEDED", "model_calls": 1,
        "task_outputs": {"one": {"status": "success", "attempts": [{
            "invocation_outcome": "COMPLETED_SUCCESSFULLY", "settlement": "CONSUMED",
            "routing": {"capacity": "INTERNAL_CAPACITY_OK", "rejected": [
                {"reasons": ["disabled", "internal_capacity_exceeded"]},
            ]},
        }]}},
    })["diagnostics"]
    assert diagnostic["admission_blockers"] == []
    assert diagnostic["status"] == "SUCCEEDED"
    assert diagnostic["replay"] == "NOT_AUTHORIZED"
    assert diagnostic["next_action"] == "INSPECT_RECORDED_EVIDENCE"


def test_unknown_dispatch_prohibits_replay_even_with_recorded_blockers(tmp_path):
    result = inspect(tmp_path, {
        "status": "FAILED", "model_calls": 1,
        "settlement": [["UNKNOWN_OUTCOME", "recorded-time"]],
        "task_outputs": {"one": {"status": "failed", "attempts": [{
            "invocation_outcome": "UNKNOWN_OUTCOME", "settlement": "UNKNOWN_OUTCOME",
            "failure_category": "upstream_timeout",
        }], "recovery_routing": {"rejected": [{"reasons": ["internal_capacity_exceeded"]}]} }},
    })
    diagnostic = result["diagnostics"]
    assert diagnostic["replay"] == "PROHIBITED_UNKNOWN_OUTCOME"
    assert diagnostic["next_action"] == "RECONCILE_WITHOUT_REPLAY"
    assert diagnostic["status"] == "FAILED"
    assert diagnostic["failure_categories"] == ["upstream_timeout"]


@pytest.mark.parametrize("report", [None, {
    "status": "PRIVATE_STATUS", "model_calls": True,
    "task_outputs": {"bad": None, "one": {"status": "failed", "attempts": [None, {
        "failure_category": "PRIVATE_CATEGORY", "settlement": None,
    }], "routing": {"rejected": [{"reasons": [None, {}, "PRIVATE_CODE"]}]}}},
}])
def test_missing_or_untrusted_evidence_stays_unknown_and_never_authorizes_replay(tmp_path, report):
    diagnostic = inspect(tmp_path, report)["diagnostics"]
    assert diagnostic["counts"]["model_calls"] == "UNKNOWN"
    assert diagnostic["failure_categories"] == []
    assert diagnostic["admission_blockers"] == []
    assert diagnostic["replay"] == "PROHIBITED_UNKNOWN_OUTCOME"
    assert diagnostic["next_action"] == "RECONCILE_WITHOUT_REPLAY"
    assert "PRIVATE" not in json.dumps(diagnostic)
