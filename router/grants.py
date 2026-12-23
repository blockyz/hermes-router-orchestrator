"""Reserved Grant mechanism for Phase 2.2B.

Grants are atomic, single-purpose, and cannot be reused or exceeded.
No Reserved API call may be sent without a valid Grant.
"""
import sqlite3, uuid, json
from datetime import datetime, timezone, timedelta
from registry import ROUTER_DB


def issue_grant(model_id: str, provider: str, quota_identity: str, run_id: str,
                granted_by: str, max_calls: int, max_output_tokens: int,
                ttl_minutes: int = 60, execution_modes: str = "ONE_SHOT,AGENTIC",
                allowed_task_classes: str = "coding,consultation") -> dict:
    """Issue a new grant for a reserved model.

    Args:
        model_id: The model ID.
        provider: The provider.
        quota_identity: The quota identity.
        run_id: The run ID this grant is scoped to.
        granted_by: Who granted it (user-controlled).
        max_calls: Maximum number of tool invocations allowed.
        max_output_tokens: Maximum output tokens per call.
        ttl_minutes: Grant validity in minutes.
        execution_modes: Comma-separated list of allowed execution modes.
        allowed_task_classes: Comma-separated list of allowed task classes.

    Returns:
        dict with grant details.
    """
    grant_id = str(uuid.uuid4())[:12]
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=ttl_minutes)

    conn = sqlite3.connect(ROUTER_DB)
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
                  execution_mode: str = "ONE_SHOT", task_class: str = None) -> dict:
    """Consume one tool invocation from a grant.

    Atomic: uses BEGIN IMMEDIATE to lock the database, then checks status,
    expiration, call count, run_id, model_id, execution mode, and task class
    within the same transaction. Returns the updated grant or raises an exception.

    Note: This consumes a TOOL INVOCATION, not an LLM turn or upstream attempt.
    A single delegate_task tool invocation may result in multiple LLM turns and
    multiple upstream attempts. Only tool invocations are counted here.
    """
    conn = None
    transaction_active = False
    primary_exception = None

    try:
        conn = sqlite3.connect(ROUTER_DB)
        conn.execute("BEGIN IMMEDIATE")
        transaction_active = True

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Check grant validity (within transaction)
        grant = conn.execute(
            "SELECT * FROM grants WHERE grant_id=? AND run_id=? AND model_id=? AND status='active'",
            (grant_id, run_id, model_id)).fetchone()
        if not grant:
            conn.execute("ROLLBACK")
            transaction_active = False
            conn.close()
            conn = None
            raise PermissionError("Grant not found, wrong run_id, wrong model_id, or inactive")

        grant_id_db, model_id_db, provider, quota_identity, run_id_db, granted_by, \
            max_calls, calls_used, max_output_tokens, granted_at, expires_at, status = grant[0], grant[1], grant[2], grant[3], grant[4], grant[5], grant[6], grant[7], grant[8], grant[9], grant[10], grant[11]
        execution_modes = grant[12] if len(grant) > 12 else None
        allowed_task_classes = grant[13] if len(grant) > 13 else None
        max_tool_invocations = grant[14] if len(grant) > 14 else max_calls
        tool_invocations_used = grant[15] if len(grant) > 15 else calls_used

        # Check expiration
        if now > expires_at:
            conn.execute("UPDATE grants SET status='expired' WHERE grant_id=?", (grant_id,))
            conn.execute("COMMIT")
            transaction_active = False
            conn.close()
            conn = None
            raise PermissionError("Grant expired")

        # Check execution mode
        if execution_modes:
            allowed_modes = [m.strip() for m in execution_modes.split(",")]
            if execution_mode not in allowed_modes:
                conn.execute("ROLLBACK")
                transaction_active = False
                conn.close()
                conn = None
                raise PermissionError("Execution mode '%s' not allowed by grant (allowed: %s)" % (execution_mode, execution_modes))

        # Check task class
        if allowed_task_classes is not None and allowed_task_classes != "":
            parts = allowed_task_classes.split(",")
            normalized = [p.strip() for p in parts]
            if not normalized or any(not p for p in normalized):
                conn.execute("ROLLBACK")
                transaction_active = False
                conn.close()
                conn = None
                raise PermissionError("Malformed restricted grant allowlist")
            allowed_classes = normalized
            if task_class is None:
                conn.execute("ROLLBACK")
                transaction_active = False
                conn.close()
                conn = None
                raise PermissionError("Task class required by restricted grant but not provided")
            if task_class not in allowed_classes:
                conn.execute("ROLLBACK")
                transaction_active = False
                conn.close()
                conn = None
                raise PermissionError("Task class '%s' not allowed by grant (allowed: %s)" % (task_class, allowed_task_classes))

        # Check tool invocation count
        if tool_invocations_used >= max_tool_invocations:
            conn.execute("UPDATE grants SET status='exhausted' WHERE grant_id=?", (grant_id,))
            conn.execute("COMMIT")
            transaction_active = False
            conn.close()
            raise PermissionError("Grant tool invocation budget exhausted")

        # Consume one tool invocation (atomic within transaction)
        conn.execute("UPDATE grants SET tool_invocations_used=tool_invocations_used+1, calls_used=calls_used+1 WHERE grant_id=?", (grant_id,))
        conn.execute("COMMIT")
        transaction_active = False
        conn.close()
        conn = None

        return {"grant_id": grant_id, "tool_invocations_used": tool_invocations_used + 1,
                "max_tool_invocations": max_tool_invocations, "execution_mode": execution_mode}
    except Exception as e:
        primary_exception = e
        raise
    finally:
        if transaction_active and conn is not None:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            finally:
                transaction_active = False
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def get_valid_grants(run_id: str) -> list:
    """Get all valid grants for a run."""
    conn = sqlite3.connect(ROUTER_DB)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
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


def revoke_grant(grant_id: str) -> bool:
    """Revoke a grant."""
    conn = sqlite3.connect(ROUTER_DB)
    conn.execute("UPDATE grants SET status='revoked' WHERE grant_id=?", (grant_id,))
    conn.commit()
    conn.close()
    return True
