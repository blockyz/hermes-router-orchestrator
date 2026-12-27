"""Offline Model Intelligence projections and versioned operator overlays.

This module is advisory only. It records sourced provider facts, projects existing
execution evidence, and manages proposed overlays. It never dispatches Providers,
changes empirical observations, or grants execution authority.
"""

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

PROVENANCE = frozenset(
    {
        "PROVIDER_DOCUMENTED",
        "LOCALLY_CONFIGURED",
        "OBSERVED",
        "INDEPENDENTLY_VERIFIED",
    }
)

# Deliberately allowlisted: credentials, tokens, endpoint secrets, and arbitrary
# configuration are not valid Model Intelligence facts.
PROVIDER_FACT_FIELDS = frozenset(
    {
        "rpm",
        "tpm",
        "daily_token_quota",
        "monthly_request_quota",
        "quota_scope",
        "shared_pool_identity",
        "reset_window",
        "concurrency_limit",
        "context_window",
        "max_output_tokens",
        "capabilities",
        "availability",
        "account_tier",
        "eligibility",
        "published_model_id",
        "route_alias",
    }
)


def initialize(c: sqlite3.Connection) -> None:
    """Create current tables and add non-destructive columns to older installs."""
    c.execute(
        "CREATE TABLE IF NOT EXISTS overlays("
        "version TEXT PRIMARY KEY,base TEXT,body TEXT,approved INTEGER,active INTEGER)"
    )
    c.execute("INSERT OR IGNORE INTO overlays VALUES('initial',NULL,'{}',1,1)")
    c.execute(
        "CREATE TABLE IF NOT EXISTS pending_models("
        "model TEXT PRIMARY KEY,provider TEXT,source TEXT)"
    )
    existing = {row[1] for row in c.execute("PRAGMA table_info(pending_models)")}
    for name, declaration in (
        ("registered_at", "TEXT"),
        ("registration_status", "TEXT NOT NULL DEFAULT 'REGISTERED'"),
        ("dispatch_status", "TEXT NOT NULL DEFAULT 'RESTRICTED'"),
    ):
        if name not in existing:
            c.execute(f"ALTER TABLE pending_models ADD COLUMN {name} {declaration}")
    c.execute(
        "CREATE TABLE IF NOT EXISTS provider_facts("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,model TEXT NOT NULL,field TEXT NOT NULL,"
        "value_json TEXT NOT NULL,provenance TEXT NOT NULL,source TEXT NOT NULL,"
        "observed_at TEXT,recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,"
        "UNIQUE(model,field,value_json,provenance,source))"
    )
    c.execute(
        "CREATE INDEX IF NOT EXISTS provider_facts_model_idx "
        "ON provider_facts(model,field,id)"
    )


def checked(version: str, base: str | None, body: str) -> dict[str, Any]:
    if not (version == "initial" and base is None and body == "{}") and (
        not base or hashlib.sha256((base + body).encode()).hexdigest() != version
    ):
        raise ValueError("Policy version integrity failure")
    return validate(json.loads(body))


def current(c: sqlite3.Connection) -> tuple[str, dict[str, Any]]:
    row = c.execute(
        "SELECT version,base,body FROM overlays WHERE active=1 AND approved=1"
    ).fetchone()
    if row is None:
        raise ValueError("No approved active Model Intelligence policy")
    version, base, body = row
    return version, checked(version, base, body)


def validate(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict) or body.keys() - {
        "priority",
        "tasks",
        "disabled",
        "critical_only",
    }:
        raise ValueError("Invalid overlay")
    result = dict(body)
    tasks = result.get("tasks", {})
    if not isinstance(tasks, dict) or tasks.keys() - {"coding", "consultation"}:
        raise ValueError("Invalid task class")
    for key in ("priority", "disabled", "critical_only"):
        if key in result:
            _validate_selectors(result[key])
    for values in tasks.values():
        _validate_selectors(values)
    return result


def _validate_selectors(items: Any) -> None:
    if (
        not isinstance(items, list)
        or not all(
            isinstance(item, str)
            and item.startswith(("model:", "provider:"))
            and item.partition(":")[2].strip()
            for item in items
        )
        or len(items) != len(set(items))
    ):
        raise ValueError("Invalid selectors")


def _merge_overlay(base: dict[str, Any], patch: Any) -> dict[str, Any]:
    """Apply a partial change while preserving every unrelated preference/policy."""
    patch = validate(patch)
    merged: dict[str, Any] = {
        key: (dict(value) if isinstance(value, dict) else list(value))
        for key, value in base.items()
    }
    for key, value in patch.items():
        if key == "tasks":
            merged.setdefault("tasks", {}).update(value)
        else:
            merged[key] = list(value)
    return validate(merged)


def _policy_projection(policy: dict[str, Any]) -> dict[str, Any]:
    """Expose route-order preferences separately from hard access constraints."""
    return {
        "preferences": {
            "global_priority": list(policy.get("priority", [])),
            "task_priority": dict(policy.get("tasks", {})),
        },
        "access_policy": {
            "disabled": list(policy.get("disabled", [])),
            "critical_only": list(policy.get("critical_only", [])),
        },
    }


def _policy_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    before_view = _policy_projection(before)
    after_view = _policy_projection(after)
    return {
        section: {
            key: {"before": before_view[section][key], "after": after_view[section][key]}
            for key in before_view[section]
            if before_view[section][key] != after_view[section][key]
        }
        for section in before_view
        if before_view[section] != after_view[section]
    }


def denied(policy: dict[str, Any], model: str, provider: str) -> bool:
    # No trusted criticality attestation yet: never trust planner labels.
    return bool(
        {f"model:{model}", f"provider:{provider}"}.intersection(
            policy.get("disabled", []) + policy.get("critical_only", [])
        )
    )


def _provider_fact_input(facts: Any, fallback_source: str | None) -> list[tuple]:
    if not isinstance(facts, dict):
        raise ValueError("Provider facts must be an object")  # noqa: TRY004 - preserve JSON validation ValueError
    prepared = []
    for field, item in facts.items():
        if field not in PROVIDER_FACT_FIELDS:
            raise ValueError(f"Unsupported provider fact field: {field}")
        if not isinstance(item, dict) or "value" not in item:
            raise ValueError(f"Fact {field} must contain a value")
        provenance = item.get("provenance")
        source = item.get("source", fallback_source)
        if not isinstance(provenance, str) or provenance not in PROVENANCE:
            raise ValueError(f"Fact {field} requires an allowed provenance")
        if not isinstance(source, str) or not source.strip() or len(source) > 2048:
            raise ValueError(f"Fact {field} requires a bounded source reference")
        observed_at = item.get("observed_at")
        if observed_at is not None and (
            not isinstance(observed_at, str) or not observed_at.strip() or len(observed_at) > 64
        ):
            raise ValueError(f"Fact {field} has an invalid observed_at value")
        value = item["value"]
        scalar_types = (str, int, float, bool)
        if value is None or isinstance(value, dict):
            raise ValueError(f"Fact {field} must be a scalar or a list of scalars")
        if isinstance(value, str) and len(value) > 1024:
            raise ValueError(f"Fact {field} exceeds the value length limit")
        if isinstance(value, list) and (
            len(value) > 64
            or not all(
                type(entry) in scalar_types
                and entry is not None
                and (not isinstance(entry, str) or len(entry) <= 256)
                for entry in value
            )
        ):
            raise ValueError(f"Fact {field} must contain a bounded list of scalars")
        if type(value) not in scalar_types and not isinstance(value, list):
            raise ValueError(f"Fact {field} must be a scalar or a list of scalars")
        try:
            value_json = json.dumps(
                value, sort_keys=True, separators=(",", ":"), allow_nan=False
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Fact {field} is not JSON-safe") from exc
        if len(value_json) > 4096:
            raise ValueError(f"Fact {field} exceeds the storage limit")
        prepared.append((field, value_json, provenance, source.strip(), observed_at))
    return prepared


def _fact_projection(c: sqlite3.Connection, model: str) -> dict[str, Any]:
    if not _table_exists(c, "provider_facts"):
        rows = []
    else:
        rows = c.execute(
            "SELECT field,value_json,provenance,source,observed_at,recorded_at "
            "FROM provider_facts WHERE model=? ORDER BY id",
            (model,),
        ).fetchall()
    facts: dict[str, list[dict[str, Any]]] = {field: [] for field in PROVIDER_FACT_FIELDS}
    for field, value_json, provenance, source, observed_at, recorded_at in rows:
        facts[field].append(
            {
                "value": json.loads(value_json),
                "provenance": provenance,
                "source": source,
                "observed_at": observed_at,
                "recorded_at": recorded_at,
            }
        )
    projection: dict[str, Any] = {}
    for field in sorted(facts):
        records = facts[field]
        known_values = {
            json.dumps(record["value"], sort_keys=True)
            for record in records
            if record["value"] != "UNKNOWN"
        }
        if not known_values:
            status = "UNKNOWN"
        elif len(known_values) > 1:
            status = "CONFLICTING"
        else:
            status = "RECORDED"
        projection[field] = {"status": status, "records": records}
    return projection


def _registered_provider(c: sqlite3.Connection, arg: Any) -> dict[str, Any]:
    if not isinstance(arg, dict):
        raise ValueError("Provider registration must be an object")  # noqa: TRY004 - preserve JSON validation ValueError
    model = arg.get("model_id")
    provider = arg.get("provider")
    source = arg.get("evidence_source")
    if (
        not isinstance(model, str)
        or not model.strip()
        or len(model) > 256
        or not isinstance(provider, str)
        or not provider.strip()
        or len(provider) > 256
    ):
        raise ValueError("Missing or invalid provider/model identity")
    if source is not None and (
        not isinstance(source, str) or not source.strip() or len(source) > 2048
    ):
        raise ValueError("Invalid evidence_source")
    prepared_facts = _provider_fact_input(arg.get("facts", {}), source)

    if c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalog'"
    ).fetchone():
        catalog_row = c.execute(
            "SELECT provider FROM catalog WHERE model_id=?", (model,)
        ).fetchone()
        if catalog_row:
            raise ValueError("Model already exists in the canonical catalog")

    existing = c.execute(
        "SELECT provider FROM pending_models WHERE model=?", (model,)
    ).fetchone()
    if existing and existing[0] != provider:
        raise ValueError("Model identity is already registered to another provider")
    c.execute(
        "INSERT OR IGNORE INTO pending_models(model,provider,source,registered_at,"
        "registration_status,dispatch_status) VALUES(?,?,?,CURRENT_TIMESTAMP,'REGISTERED','RESTRICTED')",
        (model, provider, source),
    )
    if source:
        c.execute(
            "UPDATE pending_models SET source=COALESCE(NULLIF(source,''),?) WHERE model=?",
            (source, model),
        )
    for field, value_json, provenance, fact_source, observed_at in prepared_facts:
        c.execute(
            "INSERT OR IGNORE INTO provider_facts(model,field,value_json,provenance,source,observed_at) "
            "VALUES(?,?,?,?,?,?)",
            (model, field, value_json, provenance, fact_source, observed_at),
        )
    return {
        "model_id": model,
        "provider": provider,
        "registration_status": "REGISTERED",
        "dispatch_status": "RESTRICTED",
        "enabled": False,
        "facts": _fact_projection(c, model),
        "provenance_note": (
            "Submitted provenance labels are retained as metadata; registration does not "
            "independently verify cited sources."
        ),
    }


def _inventory(c: sqlite3.Connection) -> dict[str, Any]:
    pending = []
    pending_columns = _table_columns(c, "pending_models")
    if {"model", "provider", "source"}.issubset(pending_columns):
        selected = [
            field
            for field in (
                "model", "provider", "source", "registered_at",
                "registration_status", "dispatch_status",
            )
            if field in pending_columns
        ]
        pending_rows = [
            dict(zip(selected, row))
            for row in c.execute(
                f"SELECT {', '.join(selected)} FROM pending_models ORDER BY provider,model"
            ).fetchall()
        ]
    else:
        pending_rows = []
    for row in pending_rows:
        model = row["model"]
        provider = row["provider"]
        source = row.get("source")
        registered_at = row.get("registered_at")
        registration_status = row.get("registration_status", "REGISTERED")
        dispatch_status = row.get("dispatch_status", "RESTRICTED")
        pending.append(
            {
                "model_id": model,
                "provider": provider,
                "source": source,
                "registered_at": registered_at,
                "registration_status": registration_status,
                "dispatch_status": dispatch_status,
                "enabled": False,
                "evaluation_status": "INSUFFICIENT_EVIDENCE",
                "ranking": "UNRANKED",
                "facts": _fact_projection(c, model),
                "provenance_note": (
                    "Submitted provenance labels are retained as metadata; registration "
                    "does not independently verify cited sources."
                ),
            }
        )

    catalog: list[dict[str, Any]] = []
    if c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalog'"
    ).fetchone():
        columns = {row[1] for row in c.execute("PRAGMA table_info(catalog)")}
        required = {"model_id", "provider", "availability", "live", "retired"}
        if required.issubset(columns):
            for model, provider, availability, live, retired in c.execute(
                "SELECT model_id,provider,availability,live,retired FROM catalog ORDER BY provider,model_id"
            ):
                access = None
                if c.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='access_policy'"
                ).fetchone():
                    row = c.execute(
                        "SELECT policy,reserved_quota_identity FROM access_policy WHERE model_id=?",
                        (model,),
                    ).fetchone()
                    if row:
                        access = {"policy": row[0], "reserved_quota_identity": row[1]}
                evidence = []
                if c.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='capability_evidence'"
                ).fetchone():
                    allowed_columns = (
                        "model_id",
                        "capability_group",
                        "task_class",
                        "adapter",
                        "tool_calling",
                        "coding_score",
                        "debugging_score",
                        "architecture_score",
                        "review_score",
                        "latency_s",
                        "token_accounting_confidence",
                        "evidence_source",
                        "sample_count",
                        "evidence_state",
                    )
                    present_columns = {
                        row[1] for row in c.execute("PRAGMA table_info(capability_evidence)")
                    }
                    evidence_columns = [
                        column for column in allowed_columns if column in present_columns
                    ]
                    if "model_id" in evidence_columns:
                        evidence_sql = ",".join(evidence_columns)
                        evidence = [
                            dict(zip(evidence_columns, row))
                            for row in c.execute(
                                f"SELECT {evidence_sql} FROM capability_evidence WHERE model_id=?",
                                (model,),
                            ).fetchall()
                        ]
                catalog.append(
                    {
                        "model_id": model,
                        "provider": provider,
                        "availability": availability,
                        "live": bool(live),
                        "retired": bool(retired),
                        "access_policy": access or {"policy": "UNKNOWN"},
                        "capability_evidence": evidence,
                    }
                )
    return {
        "pending": pending,
        "catalog": catalog,
        "dispatch_authority": "Scheduler",
        "pending_dispatch_policy": "RESTRICTED",
        "capability_evidence_semantics": (
            "Stored registry evidence is shown verbatim; this projection does not "
            "calculate a quality score or global ranking."
        ),
    }


def _route_explanation(report: Any) -> dict[str, Any]:
    if not isinstance(report, dict):
        return {"status": "INCOMPLETE", "tasks": []}
    outputs = report.get("task_outputs")
    if not isinstance(outputs, dict):
        return {"status": "NO_TASK_OUTPUTS", "tasks": []}
    tasks = []
    for task_id, output in outputs.items():
        if not isinstance(output, dict):
            continue
        attempts = []
        raw_attempts = output.get("attempts") or []
        if not isinstance(raw_attempts, list):
            raw_attempts = []
        for number, attempt in enumerate(raw_attempts, start=1):
            if not isinstance(attempt, dict):
                continue
            routing = attempt.get("routing") or output.get("routing") or {}
            if not isinstance(routing, dict):
                routing = {}
            attempts.append(
                {
                    "number": attempt.get("number", number),
                    "selected_model": attempt.get("selected_model"),
                    "provider": attempt.get("provider"),
                    "execution_mode": attempt.get("execution_mode"),
                    "adapter_invoked": attempt.get("adapter_invoked", "UNKNOWN"),
                    "invocation_outcome": attempt.get("invocation_outcome", "UNKNOWN"),
                    "execution_outcome": attempt.get("execution_outcome", "UNKNOWN"),
                    "acceptance_outcome": attempt.get("acceptance_outcome", "UNKNOWN"),
                    "settlement": attempt.get("settlement", "UNKNOWN"),
                    "route_reason": routing.get("reason", "NOT_RECORDED"),
                    "rejected_candidates": routing.get("rejected", []),
                    "capability_evidence": routing.get("capability", "UNKNOWN"),
                    "quality_source": routing.get("quality_source", "UNKNOWN"),
                    "access_state": routing.get("access", "UNKNOWN"),
                    "capacity_state": routing.get("capacity", "UNKNOWN"),
                    "provider_quota_state": routing.get("upstream_quota", "UNKNOWN"),
                    "token_usage": attempt.get("token_usage", "UNKNOWN"),
                }
            )
        tasks.append(
            {
                "task_id": task_id,
                "status": output.get("status", "UNKNOWN"),
                "acceptance_outcome": output.get("acceptance_outcome", "UNKNOWN"),
                "attempts": attempts,
            }
        )
    return {
        "status": report.get("status", "UNKNOWN"),
        "task_count": report.get("task_count", len(tasks)),
        "model_calls": report.get("model_calls", "UNKNOWN"),
        "tasks": tasks,
    }


_READ_ONLY_OPERATIONS = frozenset(
    {"preferences", "inventory", "latest_run", "inspect_run", "evidence_review", "validate_version"}
)
_WRITE_OPERATIONS = frozenset(
    {"register_provider", "propose_change", "approve_version", "activate_version", "rollback_to"}
)


def _table_exists(c: sqlite3.Connection, name: str) -> bool:
    return c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def _table_columns(c: sqlite3.Connection, name: str) -> set[str]:
    if not _table_exists(c, name):
        return set()
    return {row[1] for row in c.execute(f'PRAGMA table_info("{name}")')}


def _connect_read_only(db: str | Path) -> sqlite3.Connection:
    """Open an existing SQLite file without permitting writes or schema setup."""
    path = Path(db).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Model Intelligence database does not exist: {path}")
    conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only=ON")
    return conn


def _read_current(c: sqlite3.Connection) -> tuple[str, dict[str, Any]]:
    """Read the active overlay without creating or migrating any tables."""
    if not _table_exists(c, "overlays"):
        return "initial", {}
    row = c.execute(
        "SELECT version,base,body FROM overlays WHERE active=1 AND approved=1"
    ).fetchone()
    if row is None:
        return "initial", {}
    version, base, body = row
    return version, checked(version, base, body)


def _rows_as_dicts(
    c: sqlite3.Connection,
    table: str,
    fields: tuple[str, ...],
    required: set[str],
) -> list[dict[str, Any]]:
    columns = _table_columns(c, table)
    if not required.issubset(columns):
        return []
    selected = [field for field in fields if field in columns]
    if not selected:
        return []
    sql = f'SELECT {", ".join(selected)} FROM "{table}"'
    return [dict(zip(selected, row)) for row in c.execute(sql).fetchall()]


def _legacy_execution_records(c: sqlite3.Connection) -> list[dict[str, Any]]:
    """Read historical reservation/grant records without promoting them to samples."""
    grouped: dict[str, dict[str, Any]] = {}
    reservation_fields = (
        "run_id", "model_id", "quota_identity", "reserved_at", "dispatched_at",
        "expires_at", "status", "actual_usage", "accounting_confidence",
        "upstream_attempts_used", "llm_turns_used", "output_tokens_used",
    )
    grant_fields = (
        "run_id", "model_id", "provider", "quota_identity", "grant_id",
        "max_calls", "calls_used", "granted_at", "expires_at", "status",
        "max_tool_invocations", "tool_invocations_used", "max_llm_turns",
        "llm_turns_used", "max_upstream_attempts", "upstream_attempts_used",
        "output_tokens_used",
    )
    for row in _rows_as_dicts(
        c, "quota_reservations", reservation_fields, {"run_id", "model_id"}
    ):
        run_id = row.get("run_id")
        if isinstance(run_id, str) and run_id:
            grouped.setdefault(run_id, {"run_id": run_id, "reservations": [], "grants": []})[
                "reservations"
            ].append(row)
    for row in _rows_as_dicts(c, "grants", grant_fields, {"run_id", "model_id"}):
        run_id = row.get("run_id")
        if isinstance(run_id, str) and run_id:
            grouped.setdefault(run_id, {"run_id": run_id, "reservations": [], "grants": []})[
                "grants"
            ].append(row)

    current_ids: set[str] = set()
    if _table_exists(c, "host_runs") and "run" in _table_columns(c, "host_runs"):
        current_ids = {
            row[0] for row in c.execute("SELECT run FROM host_runs").fetchall()
            if isinstance(row[0], str)
        }

    catalog_providers: dict[str, str] = {}
    if {"model_id", "provider"}.issubset(_table_columns(c, "catalog")):
        catalog_providers = dict(
            c.execute("SELECT model_id,provider FROM catalog").fetchall()
        )

    result = []
    for run_id, record in grouped.items():
        # Current-format host_runs are authoritative for the current reader. Do not
        # surface matching reservation/grant rows a second time as legacy runs.
        if run_id in current_ids:
            continue
        model_ids = sorted(
            {
                row["model_id"]
                for row in record["reservations"] + record["grants"]
                if isinstance(row.get("model_id"), str) and row["model_id"]
            }
        )
        provider_ids = {
            row["provider"]
            for row in record["grants"]
            if isinstance(row.get("provider"), str) and row["provider"]
        }
        provider_ids.update(
            catalog_providers[model]
            for model in model_ids
            if isinstance(catalog_providers.get(model), str) and catalog_providers[model]
        )
        record.update(
            {
                "model_ids": model_ids,
                "provider_ids": sorted(provider_ids),
                "dispatch_recorded": any(
                    row.get("dispatched_at") for row in record["reservations"]
                ),
                "sources": [
                    source for source, rows in (
                        ("quota_reservations", record["reservations"]),
                        ("grants", record["grants"]),
                    ) if rows
                ],
                "provider_acceptance": "UNKNOWN",
                "task_acceptance": "UNKNOWN",
                "host_delivery": "UNKNOWN",
                "ui_acknowledgement": "UNKNOWN",
                "capability_qualification": "NOT_ESTABLISHED",
            }
        )
        result.append(record)
    return result


def _history_snapshot(c: sqlite3.Connection) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    host_runs_exists = _table_exists(c, "host_runs")
    current_count = 0
    if host_runs_exists and "run" in _table_columns(c, "host_runs"):
        current_count = int(c.execute("SELECT COUNT(*) FROM host_runs").fetchone()[0])
    legacy = _legacy_execution_records(c)
    legacy_count = len(legacy)
    if current_count and legacy_count:
        state = "MIXED"
    elif current_count:
        state = "CURRENT"
    elif legacy_count:
        state = "PARTIAL"
    else:
        state = "EMPTY"
    summary = {
        "host_runs_table": "AVAILABLE" if host_runs_exists else "ABSENT",
        "current_format_runs": current_count,
        "legacy_runs": legacy_count,
    }
    return state, summary, legacy


def _legacy_latest_key(record: dict[str, Any]) -> str:
    values = [
        row.get("dispatched_at") or row.get("reserved_at")
        for row in record.get("reservations", [])
    ] + [row.get("granted_at") for row in record.get("grants", [])]
    return max((value for value in values if isinstance(value, str)), default="")


def _inspect_legacy_run(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": record["run_id"],
        "history_source": "legacy_router_ledger",
        "history": "PARTIAL",
        "model_ids": record["model_ids"],
        "provider_ids": record["provider_ids"],
        "reservations": record["reservations"],
        "grants": record["grants"],
        "sources": record["sources"],
        "dispatch_recorded": record["dispatch_recorded"],
        "provider_acceptance": "UNKNOWN",
        "task_acceptance": "UNKNOWN",
        "host_delivery": "UNKNOWN",
        "ui_acknowledgement": "UNKNOWN",
        "capability_qualification": "NOT_ESTABLISHED",
    }


def _empty_evidence_review(model: str) -> dict[str, Any]:
    return {
        "model_id": model,
        "samples": 0,
        "observed": [],
        "evidence_type": "CONDITIONAL_EXECUTION_OBSERVATIONS",
        "confidence": "UNKNOWN",
        "provider_reliability": "UNKNOWN",
        "quality_score": "NOT_PRODUCED",
        "comparative_change": False,
        "reason": (
            "These observations are conditional on prior route selection; "
            "there is no approved comparative estimator."
        ),
    }


def _inspect_run(c: sqlite3.Connection, run_id: str) -> dict[str, Any]:
    row = c.execute(
        "SELECT context,report FROM host_runs WHERE run=?", (run_id,)
    ).fetchone()
    if not row:
        raise ValueError("Unknown run")
    context, report = row
    parsed_report = json.loads(report) if report else None
    parsed_context = json.loads(context) if context else None
    if not isinstance(parsed_report, dict):
        parsed_report = None
    if not isinstance(parsed_context, dict):
        parsed_context = None
    delivery = None
    if c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='host_delivery'"
    ).fetchone():
        delivery = c.execute(
            "SELECT output_hash,validated_at FROM host_delivery WHERE run=?", (run_id,)
        ).fetchone()
    return {
        "run_id": run_id,
        "status": "INCOMPLETE" if parsed_report is None else parsed_report.get("status", "UNKNOWN"),
        "context": parsed_context,
        "report": parsed_report,
        "route_explanation": _route_explanation(parsed_report),
        "invocations": [dict(zip(("reservation", "task", "model", "provider", "fenced_at",
                                   "received_at", "http_status", "settlement", "grant_id"), row))
                        for row in c.execute(
                            "SELECT i.reservation,i.task,i.model,i.provider,i.fenced_at,i.received_at,"
                            "i.http_status,q.status,s.grant_id FROM invocation_receipts i "
                            "LEFT JOIN quota_reservations q ON i.reservation=q.id "
                            "LEFT JOIN managed_sends s ON i.reservation=s.reservation "
                            "WHERE i.run=? ORDER BY i.rowid", (run_id,))]
                        if _table_exists(c, "invocation_receipts") else None,
        "delivery": {
            "output_hash": delivery[0] if delivery else None,
            "validated_at": delivery[1] if delivery else None,
            "ui_acknowledged": "UNKNOWN",
        },
    }


def _evidence_review(c: sqlite3.Connection, model: str) -> dict[str, Any]:
    samples = []
    for run, context, report in c.execute(
        "SELECT run,context,report FROM host_runs "
        "WHERE report IS NOT NULL AND context IS NOT NULL ORDER BY rowid"
    ):
        ctx = json.loads(context or "{}")
        if not isinstance(ctx, dict):
            ctx = {}
        parsed_report = json.loads(report or "{}")
        if not isinstance(parsed_report, dict):
            continue
        outputs = parsed_report.get("task_outputs")
        if not isinstance(outputs, dict):
            continue
        for task_id, output in outputs.items():
            if not isinstance(output, dict):
                continue
            raw_attempts = output.get("attempts") or []
            if not isinstance(raw_attempts, list):
                continue
            for index, attempt in enumerate(raw_attempts, start=1):
                if not isinstance(attempt, dict):
                    continue
                if attempt.get("selected_model") != model or attempt.get("adapter_invoked") is not True:
                    continue
                routing = attempt.get("routing")
                if not isinstance(routing, dict):
                    routing = {}
                samples.append(
                    {
                        "run_id": run,
                        "task_id": task_id,
                        "attempt_number": attempt.get("number", index),
                        "task_class": (
                            ctx.get("classes", {}).get(task_id, "UNKNOWN")
                            if isinstance(ctx.get("classes"), dict)
                            else "UNKNOWN"
                        ),
                        "provider": attempt.get("provider")
                        or (
                            ctx.get("providers", {}).get(model, "UNKNOWN")
                            if isinstance(ctx.get("providers"), dict)
                            else "UNKNOWN"
                        ),
                        "execution_mode": attempt.get("execution_mode", "UNKNOWN"),
                        "execution_outcome": attempt.get("execution_outcome", "UNKNOWN"),
                        "acceptance_outcome": attempt.get("acceptance_outcome", "UNKNOWN"),
                        "invocation_outcome": attempt.get("invocation_outcome", "UNKNOWN"),
                        "settlement": attempt.get("settlement", "UNKNOWN"),
                        "token_usage": attempt.get("token_usage", "UNKNOWN"),
                        "route_reason": routing.get("reason", "NOT_RECORDED"),
                    }
                )
    return {
        "model_id": model,
        "samples": len(samples),
        "observed": samples,
        "evidence_type": "CONDITIONAL_EXECUTION_OBSERVATIONS",
        "confidence": "UNKNOWN",
        "provider_reliability": "UNKNOWN",
        "quality_score": "NOT_PRODUCED",
        "comparative_change": False,
        "reason": (
            "These observations are conditional on prior route selection; "
            "there is no approved comparative estimator."
        ),
    }


def _read_query(
    c: sqlite3.Connection,
    op: str,
    arg: Any,
    version: str,
    policy: dict[str, Any],
) -> dict[str, Any]:
    if op == "preferences":
        return {"version": version, **_policy_projection(policy), "policy": policy}
    if op == "inventory":
        return _inventory(c)
    if op == "validate_version":
        if not isinstance(arg, str) or not arg.strip():
            raise ValueError("Version ID is required")
        row = c.execute(
            "SELECT base,body,approved FROM overlays WHERE version=?", (arg,)
        ).fetchone() if _table_exists(c, "overlays") else None
        if not row:
            raise ValueError("Unknown version")
        base, body, approved = row
        candidate = checked(arg, base, body)
        fresh = base == version
        return {
            "valid": True,
            "approved": bool(approved),
            "base": base,
            "current": version,
            "fresh": fresh,
            "activatable": bool(approved) and fresh,
            "before": policy,
            "after": candidate,
            "diff": _policy_diff(policy, candidate),
            **_policy_projection(candidate),
        }

    state, summary, legacy = _history_snapshot(c)
    if op == "latest_run":
        current_run = None
        if summary["current_format_runs"]:
            latest = c.execute(
                "SELECT run FROM host_runs ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            if latest:
                current_run = _inspect_run(c, latest[0])
        latest_legacy = max(legacy, key=_legacy_latest_key, default=None)
        if current_run and latest_legacy:
            return {
                "history": "MIXED",
                "history_summary": summary,
                "latest_current_run": current_run,
                "latest_legacy_run": _inspect_legacy_run(latest_legacy),
                "latest_run_order": "UNKNOWN_INCOMPARABLE_SOURCES",
            }
        if current_run:
            return {**current_run, "history": state, "history_summary": summary}
        if latest_legacy:
            return {
                **_inspect_legacy_run(latest_legacy),
                "history": state,
                "history_summary": summary,
            }
        return {
            "history": "EMPTY",
            "history_summary": summary,
            "host_runs_table": summary["host_runs_table"],
            "legacy_runs": summary["legacy_runs"],
            "samples": 0,
            "comparative_change": False,
        }

    if op == "inspect_run":
        if not isinstance(arg, str) or not arg.strip():
            raise ValueError("Run ID is required")
        if summary["current_format_runs"] and c.execute(
            "SELECT 1 FROM host_runs WHERE run=?", (arg,)
        ).fetchone():
            return {**_inspect_run(c, arg), "history": state, "history_summary": summary}
        record = next((item for item in legacy if item["run_id"] == arg), None)
        if record is None:
            raise ValueError("Unknown run")
        return {**_inspect_legacy_run(record), "history": state, "history_summary": summary}

    if op == "evidence_review":
        if not isinstance(arg, str) or not arg.strip():
            raise ValueError("Model ID is required")
        if summary["current_format_runs"]:
            result = _evidence_review(c, arg)
        else:
            result = _empty_evidence_review(arg)
        legacy_for_model = [item for item in legacy if arg in item["model_ids"]]
        return {
            **result,
            "history": state,
            "history_summary": summary,
            "legacy_execution_count": len(legacy_for_model),
            "legacy_executions": [_inspect_legacy_run(item) for item in legacy_for_model],
        }
    raise ValueError("Unsupported read-only Model Intelligence operation")


def _write_query(
    c: sqlite3.Connection,
    op: str,
    arg: Any,
    version: str,
    policy: dict[str, Any],
    *,
    operator: bool,
) -> dict[str, Any]:
    if op == "register_provider":
        return _registered_provider(c, arg)
    if op == "propose_change":
        after = _merge_overlay(policy, arg)
        if after == policy:
            raise ValueError("No policy change requested")
        body = json.dumps(after, sort_keys=True, separators=(",", ":"))
        proposal = hashlib.sha256((version + body).encode()).hexdigest()
        c.execute(
            "INSERT OR IGNORE INTO overlays VALUES(?,?,?,0,0)",
            (proposal, version, body),
        )
        return {
            "version": proposal,
            "base": version,
            "before": policy,
            "after": after,
            "diff": _policy_diff(policy, after),
            **_policy_projection(after),
            "approval_required": True,
            "activated": False,
        }
    if op not in ("approve_version", "activate_version", "rollback_to"):
        raise ValueError("Unsupported Model Intelligence operation")
    if not isinstance(arg, str) or not arg.strip():
        raise ValueError("Version ID is required")
    row = c.execute(
        "SELECT base,body,approved FROM overlays WHERE version=?", (arg,)
    ).fetchone()
    if not row:
        raise ValueError("Unknown version")
    base, body, approved = row
    checked(arg, base, body)
    if op == "approve_version" and operator:
        if base != version:
            raise ValueError("Stale proposal cannot be approved; create a fresh proposal")
        c.execute("UPDATE overlays SET approved=1 WHERE version=?", (arg,))
        return {"approved": arg, "active": False}
    if operator and approved and op == "activate_version" and base == version:
        c.execute("UPDATE overlays SET active=(version=?)", (arg,))
        return {"active": arg}
    if operator and approved and op == "rollback_to":
        c.execute("UPDATE overlays SET active=(version=?)", (arg,))
        return {"active": arg, "rollback": True}
    raise ValueError("Operator approval or fresh proposal required")


def query(db: str, request: Any, *, operator: bool = False) -> dict[str, Any]:
    if not isinstance(request, dict) or len(request) != 1:
        raise ValueError("Exactly one Model Intelligence operation is required")
    (op, arg), = request.items()
    if op in _READ_ONLY_OPERATIONS:
        with closing(_connect_read_only(db)) as c:
            version, policy = _read_current(c)
            return _read_query(c, op, arg, version, policy)
    if op not in _WRITE_OPERATIONS:
        raise ValueError("Unsupported Model Intelligence operation")
    with closing(sqlite3.connect(db)) as c, c:
        initialize(c)
        version, policy = current(c)
        return _write_query(c, op, arg, version, policy, operator=operator)
