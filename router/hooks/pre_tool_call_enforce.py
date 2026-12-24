"""pre_tool_call enforcement hook for Phase 2.2B.

Reads JSON from stdin: {hook_event_name, tool_name, tool_input, session_id, cwd, extra}
Returns JSON to stdout: {"action":"block","message":"..."} or {"action":"modify","args":{...}}
Exit code 2 blocks (Claude-Code/Cursor compat).

fail_closed: if this script fails, the tool call is blocked.

Route Enforcement Policy
========================
Orchestrator-managed paths (enforced):
- delegate_task with explicit `option` (model selection): policy check, grant
  consumption for RESERVED models, retirement/availability checks.
- ask_model_once with explicit `model_route`: same enforcement.

Explicitly exempt paths (not enforced):
- delegate_task WITHOUT `option`: uses the default/main model. This is the
  user's main-model behavior (e.g., `sealion coding`). It is NOT redirected
  through a newly invented policy. The Scheduler remains the sole route-
  selection authority for orchestrator-managed tasks, but the main-model
  path is outside the orchestration scope.
- ask_model_once WITHOUT `model_route`: same exemption.

Shadow observation is NOT enforcement. The shadow observer evaluates the
Scheduler's decision for logging/analysis but does not block, modify, or
gate any invocation.

No component other than the Scheduler may independently choose an alternative
route. The hook enforces the policy of the explicitly selected route; it does
not select routes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import json
import os
import sqlite3
import sys
from datetime import UTC, datetime

ROUTER_DB = os.environ.get('HERMES_ROUTER_DB', str(Path(__file__).resolve().parent.parent.parent / 'data' / 'runtime' / 'router.db'))
HERMES_CONFIG = os.environ.get('HERMES_CONFIG')
# sys.path: canonical workspace root already on path
# sys.path: canonical workspace root already on path

from grants import consume_grant


def _load_model_map_keys():
    """Resolve model_map option names to model IDs from Hermes config.

    Returns {option_name: model_id}. Empty dict on any error.
    """
    try:
        with open(HERMES_CONFIG, "r", encoding="utf-8") as f:
            # Minimal YAML parse: find delegation.backends.model_map.options
            in_model_map = False
            in_options = False
            mapping = {}
            current_name = None
            for line in f:
                stripped = line.strip()
                if "model_map:" in stripped:
                    in_model_map = True
                    continue
                if in_model_map:
                    if "options:" in stripped:
                        in_options = True
                        continue
                    if in_options:
                        if stripped.startswith("- name:"):
                            if current_name:
                                pass  # previous entry already captured
                            current_name = stripped.split(":", 1)[1].strip().strip("'\"")
                            mapping[current_name] = None
                        elif stripped.startswith("model:") and current_name:
                            mapping[current_name] = stripped.split(":", 1)[1].strip().strip("'\"")
                        elif stripped.startswith("name:") and not stripped.startswith("- name:"):
                            pass
                    # Leave model_map section on indent change
                    if stripped and not stripped.startswith("#") and not line.startswith(" ") and not line.startswith("\t"):
                        in_model_map = False
                        in_options = False
        return {k: v for k, v in mapping.items() if v}
    except Exception:  # noqa: BLE001 - fail-soft: parse errors return empty mapping
        return {}

def main():
    try:
        data = json.load(sys.stdin)
        tool_name = data.get("tool_name", "")
        tool_input = data.get("tool_input", {})
        session_id = data.get("session_id", "")

        # Ignore unrelated tools
        if tool_name not in ("delegate_task", "ask_model_once"):
            return  # Allow

        # Check SQLite availability
        if not os.path.exists(ROUTER_DB):
            _block(f"ROUTER_DB not found at {ROUTER_DB}")

        conn = sqlite3.connect(ROUTER_DB)

        if tool_name == "delegate_task":
            _handle_delegate_task(tool_input, conn, session_id)
        elif tool_name == "ask_model_once":
            _handle_ask_model_once(tool_input, conn, session_id)

        conn.close()
    except PermissionError as e:
        _block(str(e))
    except Exception as e:  # noqa: BLE001 - fail-closed: block on any hook error
        _block(f"Hook error: {str(e)[:200]}")


def _block(message):
    print(json.dumps({"action": "block", "message": message}))
    sys.exit(0)  # exit 0 with block JSON


def _validate_policy(policy, model_route):
    """Strict Access Policy validation at Hook boundary.
    
    Only NORMAL, RESERVED, DISABLED, QUARANTINED are supported.
    NULL, empty, whitespace-only, unknown, and invalid values fail closed.
    """
    if policy is None:
        _block(f"Model route '{model_route}' has NULL access policy")
    if policy == "":
        _block(f"Model route '{model_route}' has empty access policy")
    if policy.strip() == "":
        _block(f"Model route '{model_route}' has whitespace-only access policy")
    if policy not in ("NORMAL", "RESERVED", "DISABLED", "QUARANTINED"):
        _block(f"Model route '{model_route}' has invalid access policy '{policy}'")

def _handle_delegate_task(tool_input, conn, session_id):
    """Enforce policy on delegate_task calls."""
    tasks = tool_input.get("tasks", [])
    # Load model_map key → model_id mapping once per hook invocation
    model_map_keys = _load_model_map_keys()
    for task in tasks:
        option = task.get("option", "")
        task.get("goal", "")

        # If no specific model option, allow (uses default)
        if not option:
            continue

        # Resolve model_map key to registry model ID
        resolved_model = model_map_keys.get(option, option)

        # Check if the model is in the registry
        row = conn.execute(
            """SELECT p.policy, c.model_id, c.availability, c.retired
               FROM access_policy p
               LEFT JOIN catalog c ON p.model_id = c.model_id
               WHERE c.model_id=? OR c.alias=?""",
            (resolved_model, resolved_model)).fetchone()
        if not row:
            _block(f"Route '{option}' (resolved: '{resolved_model}') not found in registry")

        policy, model_id, availability, retired = row
        if retired:
            _block(f"Model '{option}' is retired")
        if availability == "QUOTA_EXHAUSTED":
            _block(f"Model '{option}' quota exhausted")
        
        # Strict policy validation before any authorization or dispatch
        _validate_policy(policy, option)
        
        if policy == "DISABLED":
            _block(f"Model '{option}' is disabled")
        if policy == "QUARANTINED":
            _block(f"Model '{option}' is quarantined")
        if policy == "RESERVED":
            # Check for valid grant AND consume it atomically
            now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            grant = conn.execute(
                "SELECT grant_id FROM grants WHERE model_id=? AND status='active' AND expires_at>=? AND calls_used<max_calls",
                (model_id, now)).fetchone()
            if not grant:
                _block(f"Reserved model '{option}' requires a valid grant")
            
            # Extract task_class from the task (validated by consume_grant against grant's allowed_task_classes)
            task_class = task.get("task_class")
            
            # Consume the grant at dispatch boundary using canonical API
            consume_grant(grant_id=grant[0], run_id=session_id, model_id=model_id, execution_mode="AGENTIC", task_class=task_class)

    # Shadow Observer: evaluate and record without blocking
    _shadow_observe("delegate_task", tool_input, session_id)


def _handle_ask_model_once(tool_input, conn, session_id):
    """Enforce policy on ask_model_once calls."""
    model_route = tool_input.get("model_route", "")
    if not model_route:
        return

    # Resolve model_map key to registry model ID
    model_map_keys = _load_model_map_keys()
    resolved_model = model_map_keys.get(model_route, model_route)

    # Check if the model is in the registry
    row = conn.execute(
        """SELECT p.policy, c.model_id, c.availability, c.retired
           FROM access_policy p
           LEFT JOIN catalog c ON p.model_id = c.model_id
           WHERE c.model_id=? OR c.alias=?""",
        (resolved_model, resolved_model)).fetchone()
    if not row:
        _block(f"Model route '{model_route}' (resolved: '{resolved_model}') not found in registry")

    policy, model_id, availability, retired = row
    if retired:
        _block(f"Model '{model_route}' is retired")
    if availability == "QUOTA_EXHAUSTED":
        _block(f"Model '{model_route}' quota exhausted")
    
    # Strict policy validation before any authorization or dispatch
    _validate_policy(policy, model_route)
    
    if policy == "DISABLED":
        _block(f"Model '{model_route}' is disabled")
    if policy == "QUARANTINED":
        _block(f"Model '{model_route}' is quarantined")
    if policy == "RESERVED":
        # Check for valid grant AND consume it atomically
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        grant = conn.execute(
            "SELECT grant_id FROM grants WHERE model_id=? AND status='active' AND expires_at>=? AND calls_used<max_calls",
            (model_id, now)).fetchone()
        if not grant:
            _block(f"Reserved model '{model_route}' requires a valid grant")
        
        # Extract task_class from tool_input (validated by consume_grant against grant's allowed_task_classes)
        task_class = tool_input.get("task_class")
        
        # Consume the grant at dispatch boundary using canonical API
        consume_grant(grant_id=grant[0], run_id=session_id, model_id=model_id, execution_mode="ONE_SHOT", task_class=task_class)




def _shadow_observe(tool_name, tool_input, session_id):
    """Shadow Observer: evaluate the actual routing decision without changing it."""
    import os
    import time
    
    shadow_log_path = os.environ.get('HERMES_SHADOW_LOG', str(Path(__file__).resolve().parent.parent.parent / 'data' / 'runtime' / 'shadow_log.json'))
    
    try:
        # Build Task Contract from actual tool input
        task_id = f"shadow-{int(time.time() * 1000)}"
        run_id = session_id or "unknown"
        
        if tool_name == "delegate_task":
            tasks = tool_input.get("tasks", [])
            for task in tasks:
                option = task.get("option", "")
                goal = task.get("goal", "")
                context = task.get("context", "")
                if not option:
                    continue
                _run_shadow(task_id, run_id, option, goal, context, "AGENTIC", shadow_log_path)
        elif tool_name == "ask_model_once":
            model_route = tool_input.get("model_route", "")
            task = tool_input.get("task", "")
            if model_route:
                _run_shadow(task_id, run_id, model_route, task, "", "ONE_SHOT", shadow_log_path)
    except Exception:  # noqa: BLE001,S110 - shadow failure must NOT block actual execution
        # Shadow failure must NOT block the actual execution
        pass


def _run_shadow(task_id, run_id, option, goal, context, exec_mode, shadow_log_path):
    """Run the Scheduler in Shadow mode and record the decision."""
    import json
    import os
    import time
    from datetime import datetime
    
    start = time.time()
    
    try:
        from scheduler import Scheduler, TaskContract
        
        db_path = ROUTER_DB
        scheduler = Scheduler(db_path)
        
        # Infer capability from option (simple mapping for Shadow)
        capability = "ROUTINE_CODING"
        task_class = "coding"
        
        contract = TaskContract(
            capability=capability,
            task_class=task_class,
            allowed_execution_adapters=[exec_mode]
        )
        
        decision = scheduler.schedule(contract, run_id, task_id)
        duration = time.time() - start
        
        # Determine predicted route from model_map (same option -> same model)
        predicted_route = option  # In model_map, option maps directly to a model route
        
        # Build selection reason from decision
        selection_reason = None
        if decision.selected_model:
            # Find the selected model's evidence
            for cand in (decision.candidates if hasattr(decision, 'candidates') else []):
                if cand.get('model_id') == decision.selected_model:
                    selection_reason = "Selected for ROUTINE_CODING capability with VERIFIED evidence"
                    break
        
        shadow_record = {
            "shadow_decision_id": task_id,
            "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "run_id": run_id,
            "task_id": task_id,
            "task_class": task_class,
            "requested_route": option,
            "predicted_route": predicted_route,
            "shadow_proposed_route": decision.selected_model if decision.selected_model else None,
            "resolved_route": None,
            "physical_upstream_route": None,
            "comparison_status": "UNRESOLVED",
            "candidate_ranking": decision.candidates if hasattr(decision, 'candidates') else [],
            "rejected_candidates": decision.rejected if hasattr(decision, 'rejected') else [],
            "execution_mode": exec_mode,
            "selection_reason": selection_reason,
            "quota_identity": decision.quota_identity if hasattr(decision, 'quota_identity') else None,
            "quota_source": "UNKNOWN",
            "quota_confidence": "UNKNOWN",
            "internal_capacity_assessment": (
                decision.quota_state if hasattr(decision, 'quota_state') else "UNKNOWN"
            ) if (decision.quota_identity if hasattr(decision, 'quota_identity') else None) is not None
            else "QUOTA_IDENTITY_UNKNOWN",
            "usage_state": decision.usage_state if hasattr(decision, 'usage_state') else "UNKNOWN",
            "decision_duration_ms": round(duration * 1000, 2),
            "result_status": "SHADOW_EVALUATED" if decision.selected_model else "SHADOW_REJECTED_NO_ELIGIBLE_MODEL"
        }
        
        # Append to shadow log
        log_entries = []
        if os.path.exists(shadow_log_path):
            try:
                with open(shadow_log_path, "r") as f:
                    log_entries = json.load(f)
            except Exception:  # noqa: BLE001 - fail-soft: corrupt log returns empty list
                log_entries = []
        
        log_entries.append(shadow_record)
        
        # Keep last 100 entries
        if len(log_entries) > 100:
            log_entries = log_entries[-100:]
        
        with open(shadow_log_path, "w") as f:
            json.dump(log_entries, f, indent=2)
    
    except Exception as e:  # noqa: BLE001 - record failure for any exception
        # Record failure
        try:
            log_entries = []
            if os.path.exists(shadow_log_path):
                with open(shadow_log_path, "r") as f:
                    log_entries = json.load(f)
            log_entries.append({
                "shadow_decision_id": task_id,
                "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "run_id": run_id,
                "task_id": task_id,
                "requested_route": option,
                "predicted_route": option,
                "shadow_proposed_route": None,
                "resolved_route": None,
                "physical_upstream_route": None,
                "comparison_status": "SHADOW_FAILED",
                "result_status": "SHADOW_EVALUATION_FAILED",
                "error": str(e)[:200]
            })
            if len(log_entries) > 100:
                log_entries = log_entries[-100:]
            with open(shadow_log_path, "w") as f:
                json.dump(log_entries, f, indent=2)
        except Exception:  # noqa: BLE001,S110 - fail-soft: log write must not crash hook
            pass


if __name__ == "__main__":
    main()
