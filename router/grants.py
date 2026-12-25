"""Reserved Grant mechanism for Phase 2.2B.

Grants are atomic, single-purpose, and cannot be reused or exceeded.
No Reserved API call may be sent without a valid Grant.
"""
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

try:
    from router.liveness import live as route_live
    from router.liveness import snapshot
    from router.registry import ROUTER_DB
except ImportError:
    # Router tests import the module top-level with router/ on sys.path,
    # where router/router.py shadows the router package.
    from liveness import live as route_live  # type: ignore[no-redef]
    from liveness import snapshot  # type: ignore[no-redef]
    from registry import ROUTER_DB  # type: ignore[no-redef]  # dual-context import fallback


def issue_grant(model_id: str, provider: str, quota_identity: str, run_id: str,
                granted_by: str, max_calls: int, max_output_tokens: int,
                ttl_minutes: int = 60, execution_modes: str = "ONE_SHOT,AGENTIC",
                allowed_task_classes: str = "coding,consultation",
                db_path: str | None = None) -> dict:
    """Issue a new grant for a reserved model.

    db_path: isolated database to write to. Defaults to ROUTER_DB.
    Tests pass an isolated test DB so real Provider data is never touched.
    """
    if db_path is None:
        db_path = ROUTER_DB
    grant_id = str(uuid.uuid4())[:12]
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=ttl_minutes)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, "
        "max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, "
        "execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (grant_id, model_id, provider, quota_identity, run_id, granted_by,
         max_calls, 0, max_output_tokens,
         now.strftime("%Y-%m-%dT%H:%M:%SZ"),
         expires.strftime("%Y-%m-%dT%H:%M:%SZ"), "active",
         execution_modes, allowed_task_classes, max_calls, 0))
    conn.commit()
    conn.close()

    return {
        "grant_id": grant_id, "model_id": model_id, "provider": provider,
        "quota_identity": quota_identity, "run_id": run_id, "granted_by": granted_by,
        "max_calls": max_calls, "calls_used": 0, "max_output_tokens": max_output_tokens,
        "granted_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"), "status": "active",
        "execution_modes": execution_modes, "allowed_task_classes": allowed_task_classes,
        "max_tool_invocations": max_calls, "tool_invocations_used": 0,
    }


def consume_grant(grant_id: str, run_id: str, model_id: str,
                  execution_mode: str = "ONE_SHOT", task_class: str | None = None,
                  db_path: str | None = None, *, route: tuple[str, str] | None = None,
                  reserved_hook: bool = False, capability: str | None = None,
                  tools_required: bool = False, cancelled=None) -> dict:
    """Consume one tool invocation from a grant.

    Atomic: uses BEGIN IMMEDIATE to lock the database, then checks status,
    expiration, call count, run_id, model_id, execution mode, and task class
    within the same transaction. Returns the updated grant or raises an exception.

    Cleanup lifecycle:
    - Connection created exactly once.
    - Transaction started inside protected handling.
    - Rollback attempted only when transaction is actually active.
    - Connection closed exactly once.
    - Primary exception preserved; cleanup failures attached via exception chaining.
    """
    conn = None
    transaction_active = False
    primary_exception = None
    cleanup_exception = None

    try:
        if db_path is None:
            db_path = ROUTER_DB
        conn = sqlite3.connect(db_path)
        conn.execute("BEGIN IMMEDIATE")
        transaction_active = True

        # Check grant validity (within transaction)
        grant = conn.execute(
            "SELECT * FROM grants WHERE grant_id=? AND run_id=? AND model_id=? AND status='active'",
            (grant_id, run_id, model_id)).fetchone()
        if not grant:
            raise PermissionError("Grant not found, wrong run_id, wrong model_id, or inactive")

        _grant_id_db, model_id_db, _provider, _quota_identity, _run_id_db, _granted_by, \
            max_calls, calls_used, _max_output_tokens, _granted_at, expires_at, _status = grant[0], grant[1], grant[2], grant[3], grant[4], grant[5], grant[6], grant[7], grant[8], grant[9], grant[10], grant[11]
        execution_modes = grant[12] if len(grant) > 12 else None
        allowed_task_classes = grant[13] if len(grant) > 13 else None
        max_tool_invocations = grant[14] if len(grant) > 14 else max_calls
        tool_invocations_used = grant[15] if len(grant) > 15 else calls_used

        # Check expiration
        if route is not None and route != (_provider, _quota_identity):
            raise PermissionError("Grant route changed")
        try:
            expiry = datetime.fromisoformat(expires_at)
            expired = expiry.utcoffset() is None or expiry <= datetime.now(UTC)
        except (ValueError, TypeError, OverflowError):
            expired = True
        if expired:
            conn.execute("UPDATE grants SET status='expired' WHERE grant_id=?", (grant_id,))
            conn.execute("COMMIT")
            transaction_active = False
            raise PermissionError("Grant expired")

        # Check execution mode
        if execution_modes:
            allowed_modes = [m.strip() for m in execution_modes.split(",")]
            if execution_mode not in allowed_modes:
                raise PermissionError(f"Execution mode '{execution_mode}' not allowed by grant (allowed: {execution_modes})")

        # Check task class
        if allowed_task_classes is not None and allowed_task_classes != "":
            parts = allowed_task_classes.split(",")
            normalized = [p.strip() for p in parts]
            if not normalized or any(not p for p in normalized):
                raise PermissionError("Malformed restricted grant allowlist")
            allowed_classes = normalized
            if task_class is None:
                raise PermissionError("Task class required by restricted grant but not provided")
            if task_class not in allowed_classes:
                raise PermissionError(f"Task class '{task_class}' not allowed by grant (allowed: {allowed_task_classes})")

        # Check tool invocation count
        if any(type(n) is not int or n < 0 for n in (
                max_calls, calls_used, max_tool_invocations, tool_invocations_used)):
            raise PermissionError("Unknown grant capacity")
        if calls_used >= max_calls or tool_invocations_used >= max_tool_invocations:
            conn.execute("UPDATE grants SET status='exhausted' WHERE grant_id=?", (grant_id,))
            conn.execute("COMMIT")
            transaction_active = False  # Commit completed the transaction; do not rollback in finally
            raise PermissionError("Grant tool invocation budget exhausted")

        if route is not None:
            if type(_max_output_tokens) is not int or _max_output_tokens <= 0:
                raise PermissionError("Unknown grant output capacity")
            row = conn.execute(
                "SELECT c.provider,c.credential_identity FROM catalog c JOIN access_policy p USING(model_id) "
                "WHERE c.model_id=? AND c.live=1 AND c.retired=0 AND c.availability='AVAILABLE' "
                "AND p.policy=?", (model_id, "RESERVED" if reserved_hook else "NORMAL")).fetchone()
            if not row or (row[0], row[1] or row[0]) != route or not route_live(snapshot(), _provider, model_id):
                raise PermissionError("Route is no longer eligible")
            if capability is not None:
                query = ("SELECT 1 FROM capability_evidence WHERE model_id=? AND capability_group=? "
                         "AND task_class=? AND adapter=? AND evidence_state='VERIFIED'")
                if tools_required:
                    query += " AND tool_calling='VERIFIED'"
                if not conn.execute(query, (model_id, capability, task_class, execution_mode)).fetchone():
                    raise PermissionError("Route evidence changed")
            if cancelled is not None and cancelled():
                raise PermissionError("Request cancelled before admission")
        # Consume one tool invocation (atomic within transaction)
        conn.execute("UPDATE grants SET tool_invocations_used=tool_invocations_used+1, calls_used=calls_used+1 WHERE grant_id=?", (grant_id,))
        conn.execute("COMMIT")
        transaction_active = False  # Commit completed transaction

        return {"grant_id": grant_id, "tool_invocations_used": tool_invocations_used + 1,
                "max_tool_invocations": max_tool_invocations, "execution_mode": execution_mode,
                "selected_model": model_id_db, "max_output_tokens": _max_output_tokens}

    except Exception as e:
        primary_exception = e
        raise

    finally:
        # Centralized cleanup: rollback if transaction active, then close once
        if transaction_active and conn is not None:
            try:
                conn.execute("ROLLBACK")
            except Exception as ce:  # noqa: BLE001 - cleanup must never fail silently
                cleanup_exception = ce
        if conn is not None:
            try:
                conn.close()
            except Exception as ce:  # noqa: BLE001 - cleanup must never fail silently
                cleanup_exception = ce

        # Chain cleanup exception if primary exists
        if primary_exception is not None and cleanup_exception is not None:
            # Attach cleanup failure as context for diagnosis
            primary_exception.__cause__ = cleanup_exception


def get_grant(grant_id: str, db_path: str | None = None) -> dict | None:
    """Read a grant's identity fields WITHOUT consuming it.

    Used for independent, pre-dispatch verification of the complete selected
    Route identity (model, provider, quota_identity, run_id, execution mode,
    task class) before the Grant is consumed at the dispatch boundary.

    Returns the grant identity dict, or None if the grant does not exist.
    """
    if db_path is None:
        db_path = ROUTER_DB

    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT grant_id, model_id, provider, quota_identity, run_id, status, "
            "execution_modes, allowed_task_classes, expires_at, max_calls, calls_used, "
            "max_tool_invocations, tool_invocations_used, max_output_tokens "
            "FROM grants WHERE grant_id=?",
            (grant_id,)).fetchone()
    finally:
        conn.close()

    if not row:
        return None

    return {
        "grant_id": row[0],
        "model_id": row[1],
        "provider": row[2],
        "quota_identity": row[3],
        "run_id": row[4],
        "status": row[5],
        "execution_modes": row[6],
        "allowed_task_classes": row[7],
        "expires_at": row[8],
        "max_calls": row[9],
        "calls_used": row[10],
        "max_tool_invocations": row[11],
        "tool_invocations_used": row[12],
        "max_output_tokens": row[13],
    }


def get_valid_grants(run_id: str, db_path: str | None = None) -> list:
    """Get all valid grants for a run."""
    if db_path is None:
        db_path = ROUTER_DB
    conn = sqlite3.connect(db_path)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = conn.execute(
        "SELECT * FROM grants WHERE run_id=? AND status='active' AND expires_at>=?",
        (run_id, now)).fetchall()
    conn.close()
    grants = []
    for r in rows:
        grants.append({
            "grant_id": r[0], "model_id": r[1], "provider": r[2],
            "quota_identity": r[3], "run_id": r[4], "granted_by": r[5],
            "max_calls": r[6], "calls_used": r[7], "max_output_tokens": r[8],
            "granted_at": r[9], "expires_at": r[10], "status": r[11],
        })
    return grants


def revoke_grant(grant_id: str, db_path: str | None = None) -> bool:
    """Revoke a grant."""
    if db_path is None:
        db_path = ROUTER_DB
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE grants SET status='revoked' WHERE grant_id=?", (grant_id,))
    conn.commit()
    conn.close()
    return True
