#!/usr/bin/env python3
"""Hook Subprocess Integration Tests.

Tests actual Hook entry point execution via subprocess.
Uses real pre_tool_call_enforce.py with isolated test databases.
"""
import os
import sys
import json
import sqlite3
import subprocess
import tempfile
import pytest
from datetime import datetime, timezone, timedelta

sys.path.insert(0, 'X:/hermes-router-orchestrator')
sys.path.insert(0, 'X:/hermes-router-orchestrator/router')

import grants
import registry
from scheduler import TaskContract as SchedulerTaskContract

HOOK_SCRIPT = 'X:/hermes-router-orchestrator/router/hooks/pre_tool_call_enforce.py'


def setup_isolated_db(tmp_path):
    """Create isolated test database with schema."""
    test_db = tmp_path / "test_router.db"
    conn = sqlite3.connect(str(test_db))
    
    conn.execute("""CREATE TABLE catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER, retired INTEGER, retirement_reason TEXT
    )""")
    conn.execute("""CREATE TABLE access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT
    )""")
    conn.execute("""CREATE TABLE capability_evidence (
        model_id TEXT PRIMARY KEY, capability_group TEXT, task_class TEXT,
        adapter TEXT, evidence_state TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, evidence_source TEXT
    )""")
    conn.execute("""CREATE TABLE quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, reserved_at TEXT,
        expires_at TEXT, actual_usage TEXT, accounting_confidence TEXT,
        status TEXT, idempotency_key TEXT
    )""")
    conn.execute("""CREATE TABLE grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, granted_by TEXT,
        max_calls INTEGER, calls_used INTEGER DEFAULT 0,
        max_output_tokens INTEGER, granted_at TEXT, expires_at TEXT,
        status TEXT DEFAULT 'active', execution_modes TEXT,
        allowed_task_classes TEXT, max_tool_invocations INTEGER,
        tool_invocations_used INTEGER DEFAULT 0
    )""")
    conn.commit()
    conn.close()
    
    return str(test_db)


def invoke_hook(db_path, hook_data):
    """Invoke actual Hook subprocess with controlled stdin.
    
    Returns dict with stdout, stderr, returncode.
    """
    env = os.environ.copy()
    env['HERMES_ROUTER_DB'] = db_path
    
    result = subprocess.run(
        [sys.executable, HOOK_SCRIPT],
        input=json.dumps(hook_data),
        capture_output=True,
        text=True,
        timeout=30,
        env=env
    )
    
    return {
        'stdout': result.stdout,
        'stderr': result.stderr,
        'returncode': result.returncode
    }


def get_grant_usage(db_path, grant_id):
    """Retrieve current Grant usage count."""
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT tool_invocations_used FROM grants WHERE grant_id=?",
        (grant_id,)
    ).fetchone()
    conn.close()
    return row[0] if row else None


class TestHookSubprocessValidInput:
    """Test Hook subprocess with valid inputs."""
    
    def test_valid_hook_input_allowed_task_class(self, tmp_path):
        """HSP-1: Valid Hook input with allowed task class.
        
        Entry point: Hook subprocess stdin
        Components: pre_tool_call_enforce.py → consume_grant()
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create RESERVED model and grant
        conn = sqlite3.connect(db_path)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-reserved', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-reserved', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-reserved", "provider-A", "cred-A", "run-1", "user", 10, 0, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [
                    {"option": "model-reserved", "goal": "test", "task_class": "coding"}
                ]
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should not block (no SystemExit output)
        assert result['returncode'] == 0
        # No block message in stdout
        if result['stdout']:
            output = json.loads(result['stdout']) if result['stdout'].strip() else {}
            assert output.get('action') != 'block'
        
        # Verify Grant was consumed
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 1
    
    def test_valid_hook_input_disallowed_task_class(self, tmp_path):
        """HSP-2: Valid Hook input with disallowed task class.
        
        Entry point: Hook subprocess stdin
        Components: pre_tool_call_enforce.py → consume_grant()
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create RESERVED model and grant (allows only 'coding')
        conn = sqlite3.connect(db_path)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-reserved', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-reserved', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-reserved", "provider-A", "cred-A", "run-1", "user", 10, 0, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [
                    {"option": "model-reserved", "goal": "test", "task_class": "debugging"}
                ]
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should block
        assert result['returncode'] == 0
        output = json.loads(result['stdout']) if result['stdout'] else {}
        assert output.get('action') == 'block'
        
        # Verify Grant usage unchanged
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 0


class TestHookSubprocessMissingFields:
    """Test Hook subprocess with missing required fields."""
    
    def test_missing_tool_name(self, tmp_path):
        """HSP-3: Missing tool_name field.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_input": {},
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should handle gracefully (no crash)
        assert result['returncode'] == 0


class TestHookSubprocessMalformedInput:
    """Test Hook subprocess with malformed inputs."""
    
    def test_malformed_json(self, tmp_path):
        """HSP-4: Malformed JSON stdin.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        env = os.environ.copy()
        env['HERMES_ROUTER_DB'] = db_path
        
        result = subprocess.run(
            [sys.executable, HOOK_SCRIPT],
            input='{invalid json',
            capture_output=True,
            text=True,
            timeout=30,
            env=env
        )
        
        # Hook should handle gracefully (no crash)
        # Hook should handle malformed JSON gracefully
        # Hook should catch malformed JSON and return block response
        assert result.returncode == 0
        if result.stdout.strip():
            import json
            output = json.loads(result.stdout)
            assert output.get('action') == 'block'
            # Message should identify a Hook input/parsing error
            msg = output.get('message', '').lower()
            assert 'hook' in msg or 'error' in msg or 'expecting' in msg or 'invalid' in msg


class TestHookSubprocessExpiredExhaustedGrant:
    """Test Hook subprocess with expired/exhausted grants."""
    
    def test_expired_grant(self, tmp_path):
        """HSP-5: Expired Grant.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create expired grant
        conn = sqlite3.connect(db_path)
        past = (datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-A', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-A", "provider-A", "cred-A", "run-1", "user", 10, 0, 1000, now, past, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [
                    {"option": "model-A", "goal": "test", "task_class": "coding"}
                ]
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should block
        assert result['returncode'] == 0
        output = json.loads(result['stdout']) if result['stdout'] else {}
        assert output.get('action') == 'block'
        
        # Verify Grant usage unchanged
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 0
    
    def test_exhausted_grant(self, tmp_path):
        """HSP-6: Exhausted Grant.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create exhausted grant (max_calls=1, calls_used=1)
        conn = sqlite3.connect(db_path)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-A', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-A", "provider-A", "cred-A", "run-1", "user", 1, 1, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 1, 1))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "delegate_task",
            "tool_input": {
                "tasks": [
                    {"option": "model-A", "goal": "test", "task_class": "coding"}
                ]
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should block
        assert result['returncode'] == 0
        output = json.loads(result['stdout']) if result['stdout'] else {}
        assert output.get('action') == 'block'
        
        # Verify Grant usage unchanged
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 1


class TestAskModelOnceHookSubprocess:
    """Test ask_model_once Hook subprocess."""
    
    def test_ask_model_once_valid_task_class(self, tmp_path):
        """HSP-7: ask_model_once with valid task class.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create model and grant
        conn = sqlite3.connect(db_path)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-A', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-A", "provider-A", "cred-A", "run-1", "user", 10, 0, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "ask_model_once",
            "tool_input": {
                "model_route": "model-A",
                "task": "test",
                "task_class": "coding"
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should not block
        assert result['returncode'] == 0
        if result['stdout']:
            output = json.loads(result['stdout']) if result['stdout'].strip() else {}
            assert output.get('action') != 'block'
        
        # Verify Grant was consumed
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 1
    
    def test_ask_model_once_disallowed_task_class(self, tmp_path):
        """HSP-8: ask_model_once with disallowed task class.
        
        Entry point: Hook subprocess stdin
        """
        db_path = setup_isolated_db(tmp_path)
        
        # Create model and grant (allows only 'coding')
        conn = sqlite3.connect(db_path)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        conn.execute("INSERT INTO catalog VALUES ('model-A', 'provider-A', 'cred-A', 'alias-A', 'upstream-A', 'AVAILABLE', 1, 0, NULL)")
        conn.execute("INSERT INTO access_policy VALUES ('model-A', 'RESERVED', 'cred-A')")
        conn.execute("""INSERT INTO grants (grant_id, model_id, provider, quota_identity, run_id, granted_by, max_calls, calls_used, max_output_tokens, granted_at, expires_at, status, execution_modes, allowed_task_classes, max_tool_invocations, tool_invocations_used) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("grant-1", "model-A", "provider-A", "cred-A", "run-1", "user", 10, 0, 1000, now, future, "active", "ONE_SHOT,AGENTIC", "coding", 10, 0))
        conn.commit()
        conn.close()
        
        hook_data = {
            "hook_event_name": "pre_tool_call",
            "tool_name": "ask_model_once",
            "tool_input": {
                "model_route": "model-A",
                "task": "test",
                "task_class": "debugging"
            },
            "session_id": "session-1",
            "cwd": os.getcwd()
        }
        
        result = invoke_hook(db_path, hook_data)
        
        # Hook should block
        assert result['returncode'] == 0
        output = json.loads(result['stdout']) if result['stdout'] else {}
        assert output.get('action') == 'block'
        
        # Verify Grant usage unchanged
        usage = get_grant_usage(db_path, "grant-1")
        assert usage == 0
