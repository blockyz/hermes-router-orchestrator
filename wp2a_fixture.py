"""Source-controlled schema initialization and deterministic fixtures for WP2-A.

This module makes the isolated WP2-A test database reproducible from a clean
checkout. It is never run against real Provider data or credentials: every
function takes an explicit ``db_path`` for an isolated test database.

The schema mirrors the canonical router schema (see ``router/registry.py``,
``init_router_db``) so the real ``Scheduler`` and ``grants`` functions operate
on it unchanged.

Classification: LOCAL/TEST ONLY.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Optional, List, Dict, Any

# Fixed, deterministic timestamps so fixtures are reproducible.
FIXED_GRANTED_AT = "2026-01-01T00:00:00Z"
FIXED_EXPIRES_AT = "2099-01-01T00:00:00Z"


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------

_SCHEMA_STATEMENTS: List[str] = [
    """CREATE TABLE IF NOT EXISTS catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER DEFAULT 1, retired INTEGER DEFAULT 0, retirement_reason TEXT)""",
    """CREATE TABLE IF NOT EXISTS capability_evidence (
        model_id TEXT, capability_group TEXT, task_class TEXT, adapter TEXT,
        tool_calling TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, latency_s REAL,
        token_accounting_confidence TEXT, evidence_source TEXT,
        sample_count INTEGER, evidence_state TEXT,
        PRIMARY KEY (model_id, capability_group, task_class, adapter))""",
    """CREATE TABLE IF NOT EXISTS access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT)""",
    """CREATE TABLE IF NOT EXISTS router_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, task_contract TEXT,
        capability_group TEXT, candidates TEXT, selected_model TEXT,
        selected_adapter TEXT, selection_reason TEXT, excluded_models TEXT,
        reserved_status TEXT, grant_id TEXT, quota_identity TEXT,
        quota_reservation_id TEXT, final_route TEXT, timestamp TEXT)""",
    """CREATE TABLE IF NOT EXISTS quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
        reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
        accounting_confidence TEXT, status TEXT, idempotency_key TEXT UNIQUE,
        dispatched_at TEXT)""",
    """CREATE TABLE IF NOT EXISTS grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, granted_by TEXT, max_calls INTEGER,
        calls_used INTEGER DEFAULT 0, max_output_tokens INTEGER,
        granted_at TEXT, expires_at TEXT, status TEXT DEFAULT 'active',
        execution_modes TEXT, allowed_task_classes TEXT,
        max_tool_invocations INTEGER, tool_invocations_used INTEGER DEFAULT 0,
        max_llm_turns INTEGER, llm_turns_used INTEGER DEFAULT 0,
        max_upstream_attempts INTEGER, upstream_attempts_used INTEGER DEFAULT 0,
        output_tokens_used INTEGER DEFAULT 0)""",
]


def create_schema(db_path: str) -> None:
    """Create the canonical router schema on an isolated database.

    Idempotent: uses CREATE TABLE IF NOT EXISTS.
    """
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    try:
        for stmt in _SCHEMA_STATEMENTS:
            conn.execute(stmt)
        conn.commit()
    finally:
        conn.close()


def apply_migrations(db_path: str) -> None:
    """Apply idempotent schema migrations to an isolated database.

    Ensures ``quota_reservations`` uses a TEXT primary key and has a UNIQUE
    ``idempotency_key`` column and a ``dispatched_at`` column, mirroring
    ``router/registry.py:migrate_router_db``. Idempotency keys already present
    in legacy rows are preserved. Safe to run repeatedly.
    """
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    try:
        # If the table does not exist yet, create_schema owns it.
        exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='quota_reservations'"
        ).fetchone()
        if not exists:
            return

        info = conn.execute("PRAGMA table_info(quota_reservations)").fetchall()
        columns = [row[1] for row in info]
        id_type = next((row[2] for row in info if row[1] == "id"), "TEXT")
        has_key = "idempotency_key" in columns
        has_dispatched_at = "dispatched_at" in columns

        needs_rebuild = (not has_key) or id_type == "INTEGER"
        needs_add_dispatched_at = not has_dispatched_at

        if needs_rebuild:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""CREATE TABLE quota_reservations_new (
                id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
                model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
                reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
                accounting_confidence TEXT, status TEXT, idempotency_key TEXT UNIQUE,
                dispatched_at TEXT)""")
            if has_key:
                conn.execute("""INSERT INTO quota_reservations_new
                    (id, quota_identity, run_id, model_id, estimated_requests,
                     estimated_tokens, reserved_at, expires_at, actual_usage,
                     accounting_confidence, status, idempotency_key, dispatched_at)
                    SELECT CAST(id AS TEXT), quota_identity, run_id, model_id,
                     estimated_requests, estimated_tokens, reserved_at, expires_at,
                     actual_usage, accounting_confidence, status, idempotency_key, NULL
                    FROM quota_reservations""")
            else:
                conn.execute("""INSERT INTO quota_reservations_new
                    (id, quota_identity, run_id, model_id, estimated_requests,
                     estimated_tokens, reserved_at, expires_at, actual_usage,
                     accounting_confidence, status, idempotency_key, dispatched_at)
                    SELECT CAST(id AS TEXT), quota_identity, run_id, model_id,
                     estimated_requests, estimated_tokens, reserved_at, expires_at,
                     actual_usage, accounting_confidence, status, NULL, NULL
                    FROM quota_reservations""")
            conn.execute("DROP TABLE quota_reservations")
            conn.execute("ALTER TABLE quota_reservations_new RENAME TO quota_reservations")
            conn.execute("COMMIT")
            needs_add_dispatched_at = False

        if needs_add_dispatched_at:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("ALTER TABLE quota_reservations ADD COLUMN dispatched_at TEXT")
            conn.execute("COMMIT")
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Deterministic fixtures
# ---------------------------------------------------------------------------

def insert_model(
    db_path: str,
    model_id: str,
    provider: str,
    quota_identity: Optional[str] = None,
    capability_group: str = "ROUTINE_CODING",
    task_class: str = "coding",
    adapter: str = "AGENTIC",
    evidence_state: str = "VERIFIED",
    policy: str = "NORMAL",
    coding_score: Optional[str] = "7/7",
    availability: str = "AVAILABLE",
    live: int = 1,
    retired: int = 0,
    reserved_quota_identity: Optional[str] = None,
) -> None:
    """Insert a deterministic catalog / capability-evidence / access-policy row.

    Uses INSERT OR REPLACE so the fixture is idempotent.
    """
    if quota_identity is None:
        quota_identity = provider

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?,?,?,?)",
            (model_id, provider, quota_identity, model_id, model_id,
             availability, live, retired, None),
        )
        conn.execute(
            "INSERT OR REPLACE INTO capability_evidence VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (model_id, capability_group, task_class, adapter,
             None, coding_score, None, None, None, None,
             None, "wp2a-fixture", 10, evidence_state),
        )
        conn.execute(
            "INSERT OR REPLACE INTO access_policy VALUES (?,?,?)",
            (model_id, policy, reserved_quota_identity),
        )
        conn.commit()
    finally:
        conn.close()


def insert_grant(
    db_path: str,
    grant_id: str,
    model_id: str,
    provider: str,
    quota_identity: Optional[str] = None,
    run_id: str = "wp2a-test-session",
    granted_by: str = "wp2a-test",
    max_calls: int = 10,
    max_output_tokens: int = 1000,
    status: str = "active",
    execution_modes: str = "ONE_SHOT,AGENTIC",
    allowed_task_classes: str = "coding",
    granted_at: str = FIXED_GRANTED_AT,
    expires_at: str = FIXED_EXPIRES_AT,
    calls_used: int = 0,
    tool_invocations_used: int = 0,
) -> None:
    """Insert a deterministic grant row with fixed timestamps.

    Uses INSERT OR REPLACE so the fixture is idempotent.
    """
    if quota_identity is None:
        quota_identity = provider

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO grants "
            "(grant_id, model_id, provider, quota_identity, run_id, granted_by, "
            " max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, "
            " execution_modes, allowed_task_classes, max_tool_invocations, "
            " tool_invocations_used) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (grant_id, model_id, provider, quota_identity, run_id, granted_by,
             max_calls, calls_used, max_output_tokens, granted_at, expires_at,
             status, execution_modes, allowed_task_classes, max_calls,
             tool_invocations_used),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Convenience: canonical WP2-A fixture
# ---------------------------------------------------------------------------

# Default deterministic fixture identity. The model is a LOCAL/TEST ONLY route;
# it never enters the real production catalog.
WP2A_MODEL_ID = "wp2a-local-deterministic"
WP2A_PROVIDER = "local-deterministic"
WP2A_QUOTA_IDENTITY = "local-test-only"
WP2A_CAPABILITY = "ROUTINE_CODING"
WP2A_TASK_CLASS = "coding"
WP2A_ADAPTER = "AGENTIC"
WP2A_GRANT_ID = "wp2a-test-grant"
WP2A_RUN_ID = "wp2a-test-session"


def create_isolated_test_db(
    db_path: str,
    model_id: str = WP2A_MODEL_ID,
    provider: str = WP2A_PROVIDER,
    quota_identity: str = WP2A_QUOTA_IDENTITY,
    capability_group: str = WP2A_CAPABILITY,
    task_class: str = WP2A_TASK_CLASS,
    adapter: str = WP2A_ADAPTER,
    policy: str = "NORMAL",
    evidence_state: str = "VERIFIED",
    grant_id: str = WP2A_GRANT_ID,
    run_id: str = WP2A_RUN_ID,
    grant_max_calls: int = 10,
    grant_status: str = "active",
    grant_execution_modes: str = "ONE_SHOT,AGENTIC",
    grant_allowed_task_classes: str = "coding",
    overwrite: bool = False,
) -> str:
    """Create a fully reproducible isolated test database.

    Creates the canonical schema, applies migrations, and inserts one
    deterministic model fixture and one deterministic grant fixture.

    Returns the db_path.

    Non-destructive by default: if the target database file already exists, this
    raises FileExistsError unless ``overwrite=True`` is explicitly passed. This
    makes initialization safe and explicit, so a test can never silently destroy
    an existing database.
    """
    if os.path.exists(db_path):
        if not overwrite:
            raise FileExistsError(
                f"refusing to overwrite existing database: {db_path} "
                f"(pass overwrite=True to explicitly replace it)"
            )
        os.remove(db_path)

    create_schema(db_path)
    apply_migrations(db_path)
    insert_model(
        db_path,
        model_id=model_id,
        provider=provider,
        quota_identity=quota_identity,
        capability_group=capability_group,
        task_class=task_class,
        adapter=adapter,
        evidence_state=evidence_state,
        policy=policy,
        reserved_quota_identity=provider if policy == "RESERVED" else None,
    )
    insert_grant(
        db_path,
        grant_id=grant_id,
        model_id=model_id,
        provider=provider,
        quota_identity=quota_identity,
        run_id=run_id,
        max_calls=grant_max_calls,
        status=grant_status,
        execution_modes=grant_execution_modes,
        allowed_task_classes=grant_allowed_task_classes,
    )
    return db_path


def _ensure_parent_dir(db_path: str) -> None:
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
