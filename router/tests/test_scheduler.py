"""Scheduler tests - Phase 2.2C.1R.3. RECREATED (original lost)."""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scheduler import Scheduler, TaskContract, classify_failure, get_fallback_policy


# Standalone test harness - run with: python test_scheduler.py
# pytest entry point below
def setup_db():
    db=tempfile.mktemp(suffix=".db")
    c=sqlite3.connect(db)
    c.execute("CREATE TABLE catalog (model_id TEXT PRIMARY KEY,provider TEXT,credential_identity TEXT,alias TEXT,upstream_model_id TEXT,availability TEXT,live INTEGER,retired INTEGER,retirement_reason TEXT)")
    c.execute("CREATE TABLE capability_evidence (model_id TEXT,capability_group TEXT,task_class TEXT,adapter TEXT,tool_calling TEXT,coding_score TEXT,debugging_score TEXT,architecture_score TEXT,review_score TEXT,latency_s REAL,token_accounting_confidence TEXT,evidence_source TEXT,sample_count INTEGER,evidence_state TEXT)")
    c.execute("CREATE TABLE access_policy (model_id TEXT PRIMARY KEY,policy TEXT,reserved_quota_identity TEXT)")
    c.execute("CREATE TABLE router_decisions (id INTEGER PRIMARY KEY AUTOINCREMENT,decision_json TEXT,timestamp TEXT)")
    c.execute("CREATE TABLE quota_reservations (id TEXT PRIMARY KEY,quota_identity TEXT,run_id TEXT,model_id TEXT,estimated_requests INTEGER,reserved_at TEXT,expires_at TEXT,actual_usage TEXT,accounting_confidence TEXT,status TEXT)")
    c.execute("CREATE TABLE grants (grant_id TEXT PRIMARY KEY,model_id TEXT,provider TEXT,quota_identity TEXT,run_id TEXT,granted_by TEXT,max_calls INTEGER,calls_used INTEGER DEFAULT 0,max_output_tokens INTEGER,granted_at TEXT,expires_at TEXT,status TEXT DEFAULT 'active')")
    c.execute("INSERT INTO catalog VALUES ('test-verified','p','pool','v','v','AVAILABLE',1,0,NULL)")
    c.execute("INSERT INTO access_policy VALUES ('test-verified','NORMAL','pool')")
    c.execute("INSERT INTO capability_evidence VALUES ('test-verified','ROUTINE_CODING','coding','AGENTIC','VERIFIED','VERIFIED',NULL,NULL,NULL,1.5,'LOW','t',3,'VERIFIED')")
    c.execute("INSERT INTO catalog VALUES ('test-provisional','p','pool','pr','pr','AVAILABLE',1,0,NULL)")
    c.execute("INSERT INTO access_policy VALUES ('test-provisional','NORMAL','pool')")
    c.execute("INSERT INTO capability_evidence VALUES ('test-provisional','ROUTINE_CODING','coding','AGENTIC','VERIFIED','VERIFIED',NULL,NULL,NULL,1.5,'LOW','t',1,'PROVISIONAL')")
    c.execute("INSERT INTO catalog VALUES ('test-reserved','p','pool','r','r','AVAILABLE',1,0,NULL)")
    c.execute("INSERT INTO access_policy VALUES ('test-reserved','RESERVED','pool')")
    c.execute("INSERT INTO capability_evidence VALUES ('test-reserved','ROUTINE_CODING','coding','AGENTIC','VERIFIED','VERIFIED',NULL,NULL,NULL,1.5,'LOW','t',3,'VERIFIED')")
    c.execute("INSERT INTO catalog VALUES ('test-disabled','p','pool','d','d','AVAILABLE',1,0,NULL)")
    c.execute("INSERT INTO access_policy VALUES ('test-disabled','DISABLED','pool')")
    c.commit(); c.close()
    return db


# pytest entry point
def test_scheduler_basic():
    """Basic scheduler test for pytest."""
    db = setup_db()
    try:
        s = Scheduler(db)
        d = s.schedule(TaskContract(capability="ROUTINE_CODING", task_class="coding", allowed_execution_adapters=["AGENTIC"]), "run", "task")
        assert d.selected_model == "test-verified", "Should select verified model"
        assert d.quota_state == "INTERNAL_CAPACITY_OK", "Quota state should be INTERNAL_CAPACITY_OK"
        assert d.usage_state == "UNKNOWN", "Usage state should be UNKNOWN"
    finally:
        os.remove(db)

def test_classify_failure():
    """Test failure classification."""
    assert classify_failure("auth", 401) == "auth_credential_failure"
    assert classify_failure("rl", 429) == "rpm_rate_limit"
    assert classify_failure("se", 500) == "provider_server_error"

def test_fallback_policy():
    """Test fallback policy."""
    assert get_fallback_policy("auth_credential_failure")["fallback"] == False
    assert get_fallback_policy("rpm_rate_limit")["fallback"] == True
    assert get_fallback_policy("contract_incompatibility")["fallback"] == False
