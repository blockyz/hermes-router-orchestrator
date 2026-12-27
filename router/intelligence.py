"""Offline, restrictive operator overlays. Never issue grants or edit observations."""

import hashlib
import json
import sqlite3
from contextlib import closing


def initialize(c):
    c.execute(
        "CREATE TABLE IF NOT EXISTS overlays(version TEXT PRIMARY KEY,base TEXT,body TEXT,approved INTEGER,active INTEGER)"
    )
    c.execute("INSERT OR IGNORE INTO overlays VALUES('initial',NULL,'{}',1,1)")
    c.execute(
        "CREATE TABLE IF NOT EXISTS pending_models(model TEXT PRIMARY KEY,provider TEXT,source TEXT)"
    )


def current(c):
    v, body = c.execute(
        "SELECT version,body FROM overlays WHERE active=1 AND approved=1"
    ).fetchone()
    return v, validate(json.loads(body))


def validate(body):
    if not isinstance(body, dict) or body.keys() - {
        "priority",
        "tasks",
        "disabled",
        "critical_only",
    }:
        raise ValueError("Invalid overlay")
    tasks = body.get("tasks", {})
    if not isinstance(tasks, dict) or tasks.keys() - {"coding", "consultation"}:
        raise ValueError("Invalid task class")
    for items in [
        body.get(k, []) for k in ("priority", "disabled", "critical_only")
    ] + list(tasks.values()):
        if (
            not isinstance(items, list)
            or not all(
                isinstance(i, str)
                and i.startswith(("model:", "provider:"))
                and i.partition(":")[2].strip()
                for i in items
            )
            or len(items) != len(set(items))
        ):
            raise ValueError("Invalid selectors")
    return body


def denied(policy, model, provider):
    # No trusted criticality attestation yet: never trust planner labels.
    return bool(
        {f"model:{model}", f"provider:{provider}"}.intersection(
            policy.get("disabled", []) + policy.get("critical_only", [])
        )
    )


def query(db, request, *, operator=False):
    ((op, arg),) = request.items()
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        initialize(c)
        version, policy = current(c)
        if op == "preferences":
            return {"version": version, "policy": policy}
        if op == "register_provider":
            if not all(
                isinstance(arg.get(k), str) and arg[k].strip()
                for k in ("model_id", "provider")
            ):
                raise ValueError("Missing identity")
            c.execute(
                "INSERT INTO pending_models VALUES(?,?,?)",
                (arg["model_id"], arg["provider"], arg.get("evidence_source")),
            )
            return {"enabled": False, "capability": "UNKNOWN"}
        if op == "inventory":
            pending = [
                {
                    "model_id": m,
                    "provider": p,
                    "source": s,
                    "enabled": False,
                    "capability": "UNKNOWN",
                    "quota": "UNKNOWN",
                    "ranking": "UNRANKED",
                }
                for m, p, s in c.execute("SELECT * FROM pending_models")
            ]
            rows = []
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='catalog'").fetchone():
                rows = c.execute(
                    "SELECT model_id,provider,availability,live,retired FROM catalog"
                ).fetchall()
            return {"pending": pending, "catalog": rows}
        if op == "inspect_run":
            row = c.execute(
                "SELECT context,report FROM host_runs WHERE run=?", (arg,)
            ).fetchone()
            if not row:
                raise ValueError("Unknown run")
            return {
                "context": json.loads(row[0] or "null"),
                "report": json.loads(row[1] or "null"),
            }
        if op == "evidence_review":
            samples = []
            for run, context, report in c.execute(
                "SELECT run,context,report FROM host_runs WHERE report IS NOT NULL AND context IS NOT NULL"
            ):
                ctx = json.loads(context)
                for name, out in json.loads(report)["task_outputs"].items():
                    for a in out["attempts"]:
                        if a["selected_model"] == arg and a["adapter_invoked"]:
                            samples.append(
                                {
                                    "run": run,
                                    "task": name,
                                    "task_class": ctx["classes"].get(name),
                                    "complexity": "UNKNOWN",
                                    "task_status": out["status"],
                                    "provider": ctx["providers"].get(arg),
                                    "attempt": a,
                                }
                            )
            return {
                "samples": len(samples),
                "observed": samples,
                "confidence": "UNKNOWN",
                "provider_reliability": "UNKNOWN",
                "comparative_change": False,
                "reason": "No approved estimator; route observations are conditional",
            }
        if op == "propose_change":
            body = json.dumps(validate(arg), sort_keys=True)
            v = hashlib.sha256((version + body).encode()).hexdigest()
            c.execute(
                "INSERT OR IGNORE INTO overlays VALUES(?,?,?,0,0)", (v, version, body)
            )
            return {"version": v, "base": version, "before": policy, "after": arg}
        row = c.execute(
            "SELECT base,body,approved FROM overlays WHERE version=?", (arg,)
        ).fetchone()
        if not row:
            raise ValueError("Unknown version")
        base, body, approved = row
        validate(json.loads(body))
        if op == "validate_version":
            return {
                "valid": True,
                "approved": bool(approved),
                "base": base,
                "current": version,
                "before": policy,
                "after": json.loads(body),
            }
        if op == "approve_version" and operator:
            c.execute("UPDATE overlays SET approved=1 WHERE version=?", (arg,))
            return {"approved": arg}
        if (
            operator
            and approved
            and (op == "rollback_to" or (op == "activate_version" and base == version))
        ):
            c.execute("UPDATE overlays SET active=(version=?)", (arg,))
            return {"active": arg}
        raise ValueError("Operator approval or fresh proposal required")
