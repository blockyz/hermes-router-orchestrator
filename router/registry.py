"""Canonical Model Registry for Phase 2.2B.

Separates:
- Catalog: provider, credential, alias, upstream ID, availability, live/retired
- Capability/Evidence: capability group, task class, adapter, evidence
- Access Policy: NORMAL, RESERVED, DISABLED, QUARANTINED
- Availability State: AVAILABLE, RATE_LIMITED, COOLDOWN, QUOTA_EXHAUSTED, UNKNOWN

Reads from the existing registry.json and enriches with Phase 1/2/2.1 evidence.
"""
import json
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path

REGISTRY_PATH = "E:/hermes/skills/model-routing-policy/registry.json"
ROUTER_DB = os.environ.get('HERMES_ROUTER_DB', str(Path(__file__).resolve().parent.parent / 'data' / 'runtime' / 'router.db'))

# Access policies
NORMAL = "NORMAL"
RESERVED = "RESERVED"
DISABLED = "DISABLED"
QUARANTINED = "QUARANTINED"

# Availability states
AVAILABLE = "AVAILABLE"
RATE_LIMITED = "RATE_LIMITED"
COOLDOWN = "COOLDOWN"
QUOTA_EXHAUSTED = "QUOTA_EXHAUSTED"
UNKNOWN = "UNKNOWN"

# Evidence states
VERIFIED = "VERIFIED"
PROVISIONAL = "PROVISIONAL"
UNVERIFIED = "UNVERIFIED"
REJECTED = "REJECTED"

# Capability groups (derived from evidence, not provider names)
CAP_ROUTINE_CODING = "ROUTINE_CODING"
CAP_DEEP_DEBUGGING = "DEEP_DEBUGGING"
CAP_ARCHITECTURE = "ARCHITECTURE"
CAP_REVIEW = "REVIEW"
CAP_ONE_SHOT_TEXT = "ONE_SHOT_TEXT"

# Execution adapters
ADAPTER_MAIN = "MAIN"
ADAPTER_AGENTIC = "AGENTIC"
ADAPTER_ONE_SHOT = "ONE_SHOT"


@dataclass
class CatalogEntry:
    model_id: str
    provider: str
    credential_identity: str
    alias: str
    upstream_model_id: str
    availability: str = UNKNOWN
    live: bool = True
    retired: bool = False
    retirement_reason: str | None = None


@dataclass
class CapabilityEvidence:
    model_id: str
    capability_group: str
    task_class: str
    adapter: str
    tool_calling: str = UNVERIFIED
    coding_score: str | None = None
    debugging_score: str | None = None
    architecture_score: str | None = None
    review_score: str | None = None
    latency_s: float | None = None
    token_accounting_confidence: str = "unknown"
    evidence_source: str = ""
    sample_count: int = 0
    evidence_state: str = UNVERIFIED


@dataclass
class AccessPolicy:
    model_id: str
    policy: str = NORMAL
    reserved_quota_identity: str | None = None


def load_registry() -> list[dict]:
    """Load the existing registry.json."""
    if not os.path.exists(REGISTRY_PATH):
        return []
    with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
        reg = json.load(f)
    return reg.get("models", [])


def build_catalog() -> list[CatalogEntry]:
    """Build catalog entries from registry.json."""
    entries = []
    for m in load_registry():
        provider = m.get("provider", "unknown")
        model_id = m.get("model_id", m.get("route_name", "unknown"))
        alias = m.get("route_name", model_id)
        upstream = m.get("upstream_model_id", model_id)
        usage_mode = m.get("usage_mode", "disabled")
        retired = m.get("removed", False)
        retirement_reason = m.get("retirement_reason")

        # Determine availability from usage_mode
        if retired:
            availability = QUOTA_EXHAUSTED
            live = False
        elif usage_mode == "disabled":
            availability = UNKNOWN
            live = True
        elif usage_mode == "active":
            availability = AVAILABLE
            live = True
        else:
            availability = UNKNOWN
            live = True

        entries.append(CatalogEntry(
            model_id=model_id,
            provider=provider,
            credential_identity=m.get("shared_quota_group") or provider,
            alias=alias,
            upstream_model_id=upstream,
            availability=availability,
            live=live,
            retired=retired,
            retirement_reason=retirement_reason,
        ))
    return entries


def build_capability_evidence() -> list[CapabilityEvidence]:
    """Build capability evidence from Phase 1/2/2.1 artifacts.

    Tool-calling capability is UNVERIFIED for every model because the
    supported runtime does not implement a complete tool-execution cycle:
    there is no tool registry, no schema source, no dispatch mechanism, and
    no tool-result-to-model continuation path. The adapter preserves
    tool-call data for reporting, but a response containing ``tool_calls``
    alone is not proof of successful tool execution.
    """
    evidence = []

    # Koskon models (Phase 1)
    evidence.append(CapabilityEvidence(
        model_id="coder flash koskon", capability_group=CAP_ROUTINE_CODING,
        task_class="coding", adapter=ADAPTER_AGENTIC, tool_calling=UNVERIFIED,
        coding_score="7/7", debugging_score="2/2", review_score="4/4",
        latency_s=2.7, token_accounting_confidence="partial",
        evidence_source="phase1_benchmark", sample_count=7, evidence_state=VERIFIED))
    evidence.append(CapabilityEvidence(
        model_id="nemo 3 ulrta koskon", capability_group=CAP_DEEP_DEBUGGING,
        task_class="debugging", adapter=ADAPTER_AGENTIC, tool_calling=UNVERIFIED,
        coding_score="7/7", debugging_score="2/2", review_score="4/4",
        latency_s=14.3, token_accounting_confidence="partial",
        evidence_source="phase1_benchmark", sample_count=7, evidence_state=VERIFIED))
    evidence.append(CapabilityEvidence(
        model_id="nemo 3 ulrta koskon", capability_group=CAP_ARCHITECTURE,
        task_class="architecture", adapter=ADAPTER_AGENTIC, tool_calling=UNVERIFIED,
        latency_s=14.3, token_accounting_confidence="partial",
        evidence_source="phase1_benchmark", sample_count=7, evidence_state=VERIFIED))

    # Sealion coding (Main model)
    evidence.append(CapabilityEvidence(
        model_id="sealion coding", capability_group=CAP_ROUTINE_CODING,
        task_class="coding", adapter=ADAPTER_AGENTIC,
        coding_score="7/7", debugging_score="1/2", review_score="1/4",
        latency_s=58.4, token_accounting_confidence="partial",
        evidence_source="phase1_benchmark", sample_count=7, evidence_state=VERIFIED))

    # WowRouter Nemotron (Phase 2.1)
    evidence.append(CapabilityEvidence(
        model_id="nvidia/nemotron-3-ultra-550b-a55b:free", capability_group=CAP_ONE_SHOT_TEXT,
        task_class="consultation", adapter=ADAPTER_ONE_SHOT,
        coding_score="7/7", latency_s=5.65,
        token_accounting_confidence="verified",
        evidence_source="phase21_scenarios", sample_count=3, evidence_state=VERIFIED))

    return evidence


def build_access_policies() -> list[AccessPolicy]:
    """Build access policies from registry.json."""
    policies = []
    reserved_providers = {"codex-oauth", "copilot-oauth", "xai-oauth"}
    disabled_providers = {"aether", "orc", "merkium", "freeai", "pirouter"}

    for m in load_registry():
        provider = m.get("provider", "unknown")
        model_id = m.get("model_id", m.get("route_name", "unknown"))
        usage_mode = m.get("usage_mode", "disabled")
        retired = m.get("removed", False)

        if retired or provider in {"freeai", "pirouter"}:
            policy = DISABLED
        elif provider in reserved_providers:
            policy = RESERVED
        elif provider in disabled_providers or usage_mode == "disabled":
            policy = DISABLED
        else:
            policy = NORMAL

        policies.append(AccessPolicy(
            model_id=model_id,
            policy=policy,
            reserved_quota_identity=provider if policy == RESERVED else None,
        ))
    return policies


def init_router_db(db_path=None):
    """Initialize an explicit ledger without changing process-global bindings."""
    target = ROUTER_DB if db_path is None else str(db_path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    conn = sqlite3.connect(target)
    conn.execute("""CREATE TABLE IF NOT EXISTS catalog (
        model_id TEXT PRIMARY KEY, provider TEXT, credential_identity TEXT,
        alias TEXT, upstream_model_id TEXT, availability TEXT,
        live INTEGER DEFAULT 1, retired INTEGER DEFAULT 0, retirement_reason TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS capability_evidence (
        model_id TEXT, capability_group TEXT, task_class TEXT, adapter TEXT,
        tool_calling TEXT, coding_score TEXT, debugging_score TEXT,
        architecture_score TEXT, review_score TEXT, latency_s REAL,
        token_accounting_confidence TEXT, evidence_source TEXT,
        sample_count INTEGER, evidence_state TEXT,
        PRIMARY KEY (model_id, capability_group, task_class, adapter))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS access_policy (
        model_id TEXT PRIMARY KEY, policy TEXT, reserved_quota_identity TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS router_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, task_contract TEXT,
        capability_group TEXT, candidates TEXT, selected_model TEXT,
        selected_adapter TEXT, selection_reason TEXT, excluded_models TEXT,
        reserved_status TEXT, grant_id TEXT, quota_identity TEXT,
        quota_reservation_id TEXT, final_route TEXT, timestamp TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS quota_reservations (
        id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
        model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
        reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
        accounting_confidence TEXT, status TEXT, idempotency_key TEXT UNIQUE,
        dispatched_at TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS pool_calls (
        reservation TEXT PRIMARY KEY, pool TEXT NOT NULL, finished REAL, rejected INTEGER DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS grants (
        grant_id TEXT PRIMARY KEY, model_id TEXT, provider TEXT,
        quota_identity TEXT, run_id TEXT, granted_by TEXT, max_calls INTEGER,
        calls_used INTEGER DEFAULT 0, max_output_tokens INTEGER,
        granted_at TEXT, expires_at TEXT, status TEXT DEFAULT 'active',
        execution_modes TEXT, allowed_task_classes TEXT,
        max_tool_invocations INTEGER, tool_invocations_used INTEGER DEFAULT 0,
        max_llm_turns INTEGER, llm_turns_used INTEGER DEFAULT 0,
        max_upstream_attempts INTEGER, upstream_attempts_used INTEGER DEFAULT 0,
        output_tokens_used INTEGER DEFAULT 0)""")
    conn.commit()
    conn.close()


def migrate_router_db(db_path: str | None = None):
    """Migrate the router database schema.
    
    Adds idempotency_key and dispatched_at columns to quota_reservations if missing.
    Preserves existing idempotency keys and all legacy data during migration.

    ``db_path`` defaults to the canonical ROUTER_DB. Pass an explicit path (e.g.
    an isolated test database) to migrate a different database.
    """
    if db_path is None:
        db_path = ROUTER_DB
    conn = sqlite3.connect(db_path)
    
    # Check if quota_reservations table exists
    table_exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='quota_reservations'"
    ).fetchone()
    
    if not table_exists:
        # No table to migrate; init_router_db owns creation.
        conn.close()
        return
    
    # Check existing columns (fetch once; the cursor is consumed after fetchall).
    rows = conn.execute("PRAGMA table_info(quota_reservations)").fetchall()
    columns = [row[1] for row in rows]
    
    # Check if id is TEXT (from the same already-fetched rows).
    id_col = [row for row in rows if row[1] == "id"]
    id_type = id_col[0][2] if id_col else "TEXT"
    
    has_idempotency_key = "idempotency_key" in columns
    has_dispatched_at = "dispatched_at" in columns
    
    needs_table_rebuild = "idempotency_key" not in columns or id_type == "INTEGER"
    needs_add_dispatched_at = not has_dispatched_at
    
    if needs_table_rebuild:
        # Table rebuild required to add UNIQUE constraint or change id type.
        # Preserves all existing data including idempotency keys.
        conn.execute("BEGIN IMMEDIATE")
        
        conn.execute("""CREATE TABLE quota_reservations_new (
            id TEXT PRIMARY KEY, quota_identity TEXT, run_id TEXT,
            model_id TEXT, estimated_requests INTEGER, estimated_tokens INTEGER,
            reserved_at TEXT, expires_at TEXT, actual_usage TEXT,
            accounting_confidence TEXT, status TEXT, idempotency_key TEXT UNIQUE,
            dispatched_at TEXT)""")
        
        # Copy data - convert INTEGER id to TEXT. Preserve existing
        # idempotency_key and dispatched_at when the legacy columns are
        # present; use NULL for columns the legacy table does not have.
        idem_expr = "idempotency_key" if has_idempotency_key else "NULL"
        dispatch_expr = "dispatched_at" if has_dispatched_at else "NULL"
        conn.execute(f"""INSERT INTO quota_reservations_new 
            (id, quota_identity, run_id, model_id, estimated_requests, 
             estimated_tokens, reserved_at, expires_at, actual_usage,
             accounting_confidence, status, idempotency_key, dispatched_at)
            SELECT CAST(id AS TEXT), quota_identity, run_id, model_id, estimated_requests,
             estimated_tokens, reserved_at, expires_at, actual_usage,
             accounting_confidence, status, {idem_expr}, {dispatch_expr}
            FROM quota_reservations""")
        
        conn.execute("DROP TABLE quota_reservations")
        conn.execute("ALTER TABLE quota_reservations_new RENAME TO quota_reservations")
        conn.execute("COMMIT")
        # After table rebuild, dispatched_at column is present.
        needs_add_dispatched_at = False
    
    if needs_add_dispatched_at:
        # Add dispatched_at column without rebuilding the table.
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("ALTER TABLE quota_reservations ADD COLUMN dispatched_at TEXT")
        conn.execute("COMMIT")
    
    conn.close()


def managed_evidence(row, *, mode=None):
    """Operator-reviewed local proxy bindings, never supplied by the planner."""
    if mode is not None and mode != row.get("verified_method"):
        proof = row.get("method_evidence", {}).get(mode, {})
        if (mode not in (ADAPTER_AGENTIC, ADAPTER_ONE_SHOT)
                or not isinstance(proof, dict) or not proof.get("source")):
            return None
        row = {**row, "verified_method": mode,
               "verified_capability": proof.get("capability"),
               "evidence_source": proof["source"],
               # Tool qualification belongs to this mode, not the primary one.
               "tool_calling": proof.get("tool_calling")}
    mode = row.get("verified_method")
    source = row.get("evidence_source")
    if not (row.get("managed_worker") is True and row.get("enabled") is True
            and ((row.get("provider") in ("koskon", "sealion", "wowrouter") and row.get("usage_mode") == "active")
                 or (row.get("provider") == "uno" and row.get("usage_mode") == "oneshot"
                     and mode == ADAPTER_ONE_SHOT and row.get("shared_quota_group") == "uno-free"))
            and row.get("verification_status") == "verified"
            and isinstance(source, str) and source.strip() and not row.get("removed")
            and not row.get("reserved") and isinstance(row.get("shared_quota_group"), str)
            and row["shared_quota_group"].strip() == row["shared_quota_group"] != ""
            and isinstance(row.get("model_id"), str) and row["model_id"].strip()
            and mode in (ADAPTER_AGENTIC, ADAPTER_ONE_SHOT)
            and row.get("verified_capability") == (CAP_ROUTINE_CODING if mode == ADAPTER_AGENTIC else CAP_ONE_SHOT_TEXT)):
        return None
    agent = mode == ADAPTER_AGENTIC
    return CapabilityEvidence(row["model_id"], CAP_ROUTINE_CODING if agent else CAP_ONE_SHOT_TEXT,
                              "coding" if agent else "consultation", mode,
                              tool_calling=VERIFIED if agent and row.get("tool_calling") is True else UNVERIFIED,
                              evidence_source=source, evidence_state=VERIFIED)


def populate_router_db(managed=()):
    """Populate the router DB from the registry and evidence."""
    init_router_db()
    from contextlib import closing

    with closing(sqlite3.connect(ROUTER_DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        # Preserve history, not stale eligibility. Never reset grants or holds.
        conn.execute("UPDATE catalog SET live=0, availability='UNKNOWN'")
        conn.execute("UPDATE capability_evidence SET evidence_state='UNVERIFIED'")
        conn.execute("UPDATE access_policy SET policy='DISABLED'")
        # Catalog
        for c in build_catalog():
            conn.execute(
                "INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?,?,?,?)",
                (c.model_id, c.provider, c.credential_identity, c.alias,
                 c.upstream_model_id, c.availability, c.live, c.retired,
                 c.retirement_reason))

        # Capability evidence
        for e in [*build_capability_evidence(), *managed]:
            if e not in managed and any(item.model_id == e.model_id for item in managed):
                continue
            conn.execute(
                "INSERT OR REPLACE INTO capability_evidence VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (e.model_id, e.capability_group, e.task_class, e.adapter,
                 e.tool_calling, e.coding_score, e.debugging_score,
                 e.architecture_score, e.review_score, e.latency_s,
                 e.token_accounting_confidence, e.evidence_source,
                 e.sample_count, e.evidence_state))

        # Access policy
        for p in build_access_policies():
            conn.execute(
                "INSERT OR REPLACE INTO access_policy VALUES (?,?,?)",
                (p.model_id, p.policy, p.reserved_quota_identity))