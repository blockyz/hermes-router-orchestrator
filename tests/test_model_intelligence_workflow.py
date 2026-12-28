import json
import sqlite3

import pytest

from router.intelligence import query


def make_db(tmp_path):
    path = tmp_path / "router.db"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE catalog(model_id TEXT PRIMARY KEY,provider TEXT,"
            "credential_identity TEXT,alias TEXT,upstream_model_id TEXT,"
            "availability TEXT,live INTEGER,retired INTEGER,retirement_reason TEXT)"
        )
        db.execute(
            "CREATE TABLE access_policy(model_id TEXT PRIMARY KEY,policy TEXT,"
            "reserved_quota_identity TEXT)"
        )
        db.execute(
            "CREATE TABLE capability_evidence(model_id TEXT,capability_group TEXT,"
            "task_class TEXT,adapter TEXT,tool_calling TEXT,coding_score TEXT,"
            "debugging_score TEXT,architecture_score TEXT,review_score TEXT,"
            "latency_s REAL,token_accounting_confidence TEXT,evidence_source TEXT,"
            "sample_count INTEGER,evidence_state TEXT)"
        )
        db.execute(
            "INSERT INTO catalog VALUES(?,?,?,?,?,?,?,?,?)",
            ("known-model", "known-provider", "pool-1", "known", "upstream", "AVAILABLE", 1, 0, None),
        )
        db.execute(
            "INSERT INTO access_policy VALUES(?,?,?)", ("known-model", "NORMAL", "pool-1")
        )
        db.execute(
            "INSERT INTO capability_evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "known-model", "ROUTINE_CODING", "coding", "AGENTIC", "UNVERIFIED",
                None, None, None, None, None, "UNKNOWN", "operator notes", 0, "UNVERIFIED",
            ),
        )
    return str(path)


def test_registration_is_conservative_and_preserves_sourced_unknowns(tmp_path):
    db = make_db(tmp_path)
    registered = query(
        db,
        {
            "register_provider": {
                "provider": "sample-provider",
                "model_id": "sample-model",
                "evidence_source": "provider documentation index",
                "facts": {
                    "rpm": {
                        "value": 30,
                        "provenance": "PROVIDER_DOCUMENTED",
                        "source": "https://provider.example/limits",
                        "observed_at": "2026-12-27",
                    },
                    "shared_pool_identity": {
                        "value": "UNKNOWN",
                        "provenance": "PROVIDER_DOCUMENTED",
                        "source": "https://provider.example/limits",
                    },
                },
            },
        },
    )
    assert registered["registration_status"] == "REGISTERED"
    assert registered["dispatch_status"] == "RESTRICTED"
    assert registered["enabled"] is False
    assert registered["facts"]["rpm"]["records"][0]["provenance"] == "PROVIDER_DOCUMENTED"
    assert registered["facts"]["shared_pool_identity"]["status"] == "UNKNOWN"
    assert registered["facts"]["concurrency_limit"]["status"] == "UNKNOWN"

    inventory = query(db, {"inventory": True})
    pending = inventory["pending"][0]
    assert pending["model_id"] == "sample-model"
    assert pending["dispatch_status"] == "RESTRICTED"
    assert pending["evaluation_status"] == "INSUFFICIENT_EVIDENCE"
    assert pending["ranking"] == "UNRANKED"
    known = next(row for row in inventory["catalog"] if row["model_id"] == "known-model")
    assert known["access_policy"]["policy"] == "NORMAL"
    assert known["capability_evidence"][0]["evidence_state"] == "UNVERIFIED"
    assert inventory["dispatch_authority"] == "Scheduler"


def test_registration_is_idempotent_but_cannot_change_model_provider_identity(tmp_path):
    db = make_db(tmp_path)
    payload = {"register_provider": {"provider": "p", "model_id": "m"}}
    first = query(db, payload)
    second = query(db, payload)
    assert first["model_id"] == second["model_id"] == "m"
    assert len(query(db, {"inventory": True})["pending"]) == 1
    with pytest.raises(ValueError, match="another provider"):
        query(db, {"register_provider": {"provider": "other", "model_id": "m"}})


def test_provider_facts_preserve_conflicts_and_reject_secret_or_unproven_fields(tmp_path):
    db = make_db(tmp_path)
    for rpm, source in ((20, "source-a"), (30, "source-b")):
        query(
            db,
            {
                "register_provider": {
                    "provider": "p",
                    "model_id": "m",
                    "facts": {
                        "rpm": {
                            "value": rpm,
                            "provenance": "PROVIDER_DOCUMENTED",
                            "source": source,
                        }
                    },
                }
            },
        )
    facts = query(db, {"inventory": True})["pending"][0]["facts"]["rpm"]
    assert facts["status"] == "CONFLICTING"
    assert {record["value"] for record in facts["records"]} == {20, 30}
    query(
        db,
        {
            "register_provider": {
                "provider": "p",
                "model_id": "m",
                "facts": {
                    "tpm": {
                        "value": "UNKNOWN",
                        "provenance": "PROVIDER_DOCUMENTED",
                        "source": "source-c",
                    }
                },
            }
        },
    )
    tpm = query(db, {"inventory": True})["pending"][0]["facts"]["tpm"]
    assert tpm["status"] == "UNKNOWN"
    with pytest.raises(ValueError, match="Unsupported provider fact field"):
        query(
            db,
            {
                "register_provider": {
                    "provider": "p",
                    "model_id": "m",
                    "facts": {
                        "api_key": {
                            "value": "never-store",
                            "provenance": "LOCALLY_CONFIGURED",
                            "source": "config",
                        }
                    },
                }
            },
        )
    with pytest.raises(ValueError, match="allowed provenance"):
        query(
            db,
            {
                "register_provider": {
                    "provider": "p",
                    "model_id": "m",
                    "facts": {"rpm": {"value": 20, "source": "unclassified"}},
                }
            },
        )


def test_route_preferences_and_access_policy_are_projected_separately_and_patch_merged(tmp_path):
    db = make_db(tmp_path)
    first = query(
        db,
        {
            "propose_change": {
                "priority": ["provider:p1"],
                "tasks": {"consultation": ["model:consult" ]},
                "disabled": ["model:blocked"],
            }
        },
    )
    query(db, {"approve_version": first["version"]}, operator=True)
    query(db, {"activate_version": first["version"]}, operator=True)

    before = query(db, {"preferences": True})
    assert before["preferences"] == {
        "global_priority": ["provider:p1"],
        "task_priority": {"consultation": ["model:consult"]},
    }
    assert before["access_policy"] == {
        "disabled": ["model:blocked"],
        "critical_only": [],
    }

    second = query(
        db,
        {"propose_change": {"tasks": {"coding": ["model:coder"]}}},
    )
    assert second["after"] == {
        "priority": ["provider:p1"],
        "tasks": {
            "consultation": ["model:consult"],
            "coding": ["model:coder"],
        },
        "disabled": ["model:blocked"],
    }
    assert second["diff"] == {
        "preferences": {
            "task_priority": {
                "before": {"consultation": ["model:consult"]},
                "after": {
                    "consultation": ["model:consult"],
                    "coding": ["model:coder"],
                },
            }
        }
    }
    validated = query(db, {"validate_version": second["version"]})
    assert validated["valid"] is True
    assert validated["fresh"] is True
    assert validated["activatable"] is False
    query(db, {"approve_version": second["version"]}, operator=True)
    query(db, {"activate_version": second["version"]}, operator=True)
    assert query(db, {"preferences": True})["preferences"]["task_priority"]["consultation"] == [
        "model:consult"
    ]


def test_stale_proposal_cannot_be_approved_after_another_activation(tmp_path):
    db = make_db(tmp_path)
    stale = query(db, {"propose_change": {"priority": ["model:a"]}})
    fresh = query(db, {"propose_change": {"disabled": ["model:b"]}})
    query(db, {"approve_version": fresh["version"]}, operator=True)
    query(db, {"activate_version": fresh["version"]}, operator=True)
    with pytest.raises(ValueError, match="Stale proposal"):
        query(db, {"approve_version": stale["version"]}, operator=True)


def test_history_explanation_and_evidence_review_keep_unknowns_explicit(tmp_path):
    db = make_db(tmp_path)
    context = {"classes": {"task-1": "coding"}, "providers": {"m": "p"}}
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
                        "selected_model": "m",
                        "provider": "p",
                        "execution_mode": "AGENTIC",
                        "adapter_invoked": True,
                        "invocation_outcome": "COMPLETED_SUCCESSFULLY",
                        "execution_outcome": "succeeded",
                        "acceptance_outcome": "passed",
                        "settlement": "CONSUMED",
                        "routing": {
                            "reason": "best eligible evidence",
                            "rejected": [{"model_id": "n", "reasons": ["disabled"]}],
                            "capability": "VERIFIED",
                            "quality_source": "local controlled evidence",
                            "access": "NORMAL",
                            "capacity": "INTERNAL_CAPACITY_OK",
                            "upstream_quota": "UNKNOWN",
                        },
                        "token_usage": {"accounting": "UNKNOWN", "total_tokens": None},
                    }
                ],
            }
        },
    }
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE host_runs(run TEXT PRIMARY KEY,context TEXT,report TEXT)"
        )
        conn.execute(
            "CREATE TABLE host_delivery(run TEXT PRIMARY KEY,output_hash TEXT,validated_at TEXT)"
        )
        conn.execute(
            "INSERT INTO host_runs VALUES(?,?,?)",
            ("run-1", json.dumps(context), json.dumps(report)),
        )
        conn.execute(
            "INSERT INTO host_delivery VALUES(?,?,?)", ("run-1", "hash", "validated")
        )
        conn.execute(
            "INSERT INTO host_runs VALUES(?,?,?)", ("run-incomplete", None, None)
        )

    inspected = query(db, {"inspect_run": "run-1"})
    attempt = inspected["route_explanation"]["tasks"][0]["attempts"][0]
    assert inspected["status"] == "SUCCEEDED"
    assert attempt["route_reason"] == "best eligible evidence"
    assert attempt["rejected_candidates"][0]["model_id"] == "n"
    assert attempt["provider_quota_state"] == "UNKNOWN"
    assert inspected["delivery"]["ui_acknowledged"] == "UNKNOWN"

    evidence = query(db, {"evidence_review": "m"})
    assert evidence["samples"] == 1
    assert evidence["evidence_type"] == "CONDITIONAL_EXECUTION_OBSERVATIONS"
    assert evidence["quality_score"] == "NOT_PRODUCED"
    assert evidence["comparative_change"] is False
    report["task_outputs"]["task-1"]["attempts"].append(
        {"selected_model": "m", "adapter_invoked": "UNKNOWN"}
    )
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE host_runs SET report=? WHERE run='run-1'", (json.dumps(report),))
    assert query(db, {"evidence_review": "m"})["samples"] == 1

    latest = query(db, {"latest_run": True})
    assert latest["run_id"] == "run-incomplete"
    assert latest["status"] == "INCOMPLETE"
    assert latest["route_explanation"]["status"] == "INCOMPLETE"


def test_legacy_pending_models_schema_migrates_without_losing_records(tmp_path):
    db = str(tmp_path / "legacy.db")
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE pending_models(model TEXT PRIMARY KEY,provider TEXT,source TEXT)"
        )
        conn.execute(
            "INSERT INTO pending_models VALUES(?,?,?)", ("legacy-model", "legacy-provider", "old source")
        )
    entry = query(db, {"inventory": True})["pending"][0]
    assert entry["model_id"] == "legacy-model"
    assert entry["provider"] == "legacy-provider"
    assert entry["registration_status"] == "REGISTERED"
    assert entry["dispatch_status"] == "RESTRICTED"
    assert entry["facts"]["rpm"]["status"] == "UNKNOWN"


def test_provider_fact_values_are_bounded_and_non_structured(tmp_path):
    db = make_db(tmp_path)
    for value in (None, {"api_key": "not-allowed"}, ["ok", {"nested": "object"}]):
        with pytest.raises(ValueError):
            query(
                db,
                {
                    "register_provider": {
                        "provider": "p",
                        "model_id": "m",
                        "facts": {
                            "quota_scope": {
                                "value": value,
                                "provenance": "LOCALLY_CONFIGURED",
                                "source": "local inventory",
                            }
                        },
                    }
                },
            )


def test_query_rejects_multiple_or_non_object_operations(tmp_path):
    db = make_db(tmp_path)
    with pytest.raises(ValueError, match="Exactly one"):
        query(db, {"inventory": True, "preferences": True})
    with pytest.raises(ValueError, match="Exactly one"):
        query(db, ["inventory"])


def test_skill_bridge_reads_current_registry_without_exposing_credentials(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    home = tmp_path / "hermes-home"
    registry = home / "skills/model-routing-policy/registry.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "model_id": "current-model",
                        "provider": "current-provider",
                        "route_name": "current-alias",
                        "usage_mode": "disabled",
                        "enabled": False,
                        "shared_quota_group": "pool-1",
                        "api_key": "must-not-leak",
                        "credential_identity": "must-not-leak-either",
                        "capacity": {
                            "rpm": 12,
                            "remaining": 4,
                            "source": "local operator note",
                            "quota_scope": {"api_key": "hidden-in-malformed-value"},
                            "api_key": "nested-secret",
                        },
                        "evaluation": {
                            "score": 72,
                            "method": "controlled sample",
                            "prompt": "must-not-leak",
                        },
                    }
                ]
            }
        )
    )
    worker = Path(__file__).parents[1] / "skills/model-intelligence/worker.py"
    env = dict(os.environ, HERMES_HOME=str(home))
    result = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps({"inventory": True}),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    output = json.loads(result.stdout)
    configured = output["configured_registry"]
    assert configured["status"] == "AVAILABLE"
    assert configured["model_count"] == 1
    entry = configured["models"][0]
    assert entry["model_id"] == "current-model"
    assert entry["capacity"] == {
        "rpm": 12,
        "remaining": 4,
        "source": "local operator note",
        "invalid_fields": ["quota_scope"],
    }
    assert "approved comparative score or ranking" in configured["evaluation_interpretation"]
    assert entry["evaluation"] == {
        "score": 72,
        "method": "controlled sample",
    }
    assert "api_key" not in result.stdout
    assert "credential_identity" not in result.stdout
    assert "must-not-leak" not in result.stdout
    assert "nested-secret" not in result.stdout
    assert "hidden-in-malformed-value" not in result.stdout


def test_skill_bridge_rejects_non_finite_registry_values(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    home = tmp_path / "hermes-home"
    registry = home / "skills/model-routing-policy/registry.json"
    registry.parent.mkdir(parents=True)
    registry.write_text('{"models":[{"model_id":"bad","provider":"p","capacity":{"rpm":NaN}}]}')
    worker = Path(__file__).parents[1] / "skills/model-intelligence/worker.py"
    env = dict(os.environ, HERMES_HOME=str(home))
    result = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps({"inventory": True}),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    output = json.loads(result.stdout)
    assert output["configured_registry"]["status"] == "INVALID"
    assert "NaN" not in result.stdout


def test_skill_bridge_reports_missing_registry_and_rejects_operator_actions(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    home = tmp_path / "hermes-home"
    home.mkdir()
    worker = Path(__file__).parents[1] / "skills/model-intelligence/worker.py"
    env = dict(os.environ, HERMES_HOME=str(home))
    inventory = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps({"inventory": True}),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    assert json.loads(inventory.stdout)["configured_registry"]["status"] == "NOT_FOUND"
    approval = subprocess.run(
        [sys.executable, "-IB", str(worker)],
        input=json.dumps({"approve_version": "candidate"}),
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )
    assert approval.returncode != 0
    assert "trusted operator console" in approval.stderr
