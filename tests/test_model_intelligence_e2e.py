"""Product-flow regression for the on-demand Model Intelligence workflow."""

import json
import os
import runpy
import sqlite3
import subprocess
import sys
from pathlib import Path


def _worker_call(worker: Path, home: Path, request: dict) -> tuple[dict, str]:
    env = dict(os.environ, HERMES_HOME=str(home))
    result = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    return json.loads(result.stdout), result.stdout


def _operator_call(
    operator: Path,
    home: Path,
    monkeypatch,
    operation: str,
    version: str,
) -> None:
    class InteractiveInput:
        @staticmethod
        def isatty() -> bool:
            return True

    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr(sys, "argv", [str(operator), operation, version])
    monkeypatch.setattr(sys, "stdin", InteractiveInput())
    monkeypatch.setattr("builtins.input", lambda _prompt: f"{operation} {version}")
    runpy.run_path(str(operator), run_name="__main__")


def test_model_intelligence_user_workflow_end_to_end(tmp_path, monkeypatch, capsys):
    repo = Path(__file__).parents[1]
    worker = repo / "skills/model-intelligence/worker.py"
    operator = repo / "scripts/router_operator.py"
    home = tmp_path / "hermes-home"
    registry = home / "skills/model-routing-policy/registry.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "model_id": "active-model",
                        "provider": "provider-a",
                        "enabled": True,
                        "usage_mode": "active",
                        "api_key": "must-not-leak",
                    }
                ]
            }
        )
    )

    initial, raw_inventory = _worker_call(worker, home, {"inventory": True})
    assert initial["configured_registry"]["model_count"] == 1
    assert "must-not-leak" not in raw_inventory

    registered, _ = _worker_call(
        worker,
        home,
        {
            "register_provider": {
                "provider": "provider-b",
                "model_id": "new-model",
                "evidence_source": "local provider documentation",
                "facts": {
                    "rpm": {
                        "value": 30,
                        "provenance": "PROVIDER_DOCUMENTED",
                        "source": "provider limits page",
                    },
                    "quota_scope": {
                        "value": "UNKNOWN",
                        "provenance": "PROVIDER_DOCUMENTED",
                        "source": "provider limits page",
                    },
                },
            }
        },
    )
    assert registered["dispatch_status"] == "RESTRICTED"
    assert registered["enabled"] is False

    inventory, _ = _worker_call(worker, home, {"inventory": True})
    pending = next(item for item in inventory["pending"] if item["model_id"] == "new-model")
    assert pending["dispatch_status"] == "RESTRICTED"
    assert pending["facts"]["quota_scope"]["status"] == "UNKNOWN"
    assert inventory["configured_registry"]["models"][0]["model_id"] == "active-model"

    report = {
        "status": "SUCCEEDED",
        "task_count": 1,
        "model_calls": 1,
        "task_outputs": {
            "task-1": {
                "status": "success",
                "acceptance_outcome": "passed",
                "attempts": [
                    {
                        "number": 1,
                        "selected_model": "active-model",
                        "provider": "provider-a",
                        "execution_mode": "AGENTIC",
                        "adapter_invoked": True,
                        "invocation_outcome": "COMPLETED_SUCCESSFULLY",
                        "execution_outcome": "succeeded",
                        "acceptance_outcome": "passed",
                        "settlement": "CONSUMED",
                        "routing": {
                            "reason": "eligible and preferred",
                            "rejected": [],
                            "capability": "VERIFIED",
                            "quality_source": "registry evidence",
                            "access": "NORMAL",
                            "capacity": "AVAILABLE",
                            "upstream_quota": "UNKNOWN",
                        },
                        "token_usage": "UNKNOWN",
                    }
                ],
            }
        },
    }
    context = {
        "classes": {"task-1": "coding"},
        "providers": {"active-model": "provider-a"},
        "policy_version": "initial",
        "registry_version": "registry-hash",
        "ranking_version": "ranking-hash",
    }
    db = home / "advanced-router-runtime/router.db"
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE host_runs(run TEXT PRIMARY KEY,context TEXT,report TEXT)"
        )
        conn.execute(
            "INSERT INTO host_runs VALUES(?,?,?)",
            ("run-e2e", json.dumps(context), json.dumps(report)),
        )

    latest, _ = _worker_call(worker, home, {"latest_run": True})
    assert latest["run_id"] == "run-e2e"
    assert (
        latest["route_explanation"]["tasks"][0]["attempts"][0]["route_reason"]
        == "eligible and preferred"
    )
    evidence, _ = _worker_call(worker, home, {"evidence_review": "active-model"})
    assert evidence["samples"] == 1
    assert evidence["quality_score"] == "NOT_PRODUCED"

    preferences, _ = _worker_call(worker, home, {"preferences": True})
    assert preferences["preferences"]["global_priority"] == []
    proposal, _ = _worker_call(
        worker,
        home,
        {"propose_change": {"tasks": {"coding": ["model:active-model"]}}},
    )
    version = proposal["version"]
    validation, _ = _worker_call(worker, home, {"validate_version": version})
    assert validation["valid"] is True
    assert validation["fresh"] is True
    assert validation["activatable"] is False

    _operator_call(operator, home, monkeypatch, "approve_version", version)
    approved, _ = _worker_call(worker, home, {"validate_version": version})
    assert approved["approved"] is True
    assert approved["activatable"] is True
    _operator_call(operator, home, monkeypatch, "activate_version", version)

    active_preferences, _ = _worker_call(worker, home, {"preferences": True})
    assert active_preferences["preferences"]["task_priority"]["coding"] == [
        "model:active-model"
    ]
    _operator_call(operator, home, monkeypatch, "rollback_to", "initial")
    rolled_back, _ = _worker_call(worker, home, {"preferences": True})
    assert rolled_back["version"] == "initial"
    assert rolled_back["preferences"]["task_priority"] == {}

    with sqlite3.connect(db) as conn:
        catalog_exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalog'"
        ).fetchone()
    assert catalog_exists is None
    assert "must-not-leak" not in capsys.readouterr().out
