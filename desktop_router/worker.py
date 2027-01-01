"""Private process: bind the profile ledger and short-lived liveness evidence."""

import hashlib
import http.client
import json
import os
import sqlite3
import sys
import time
import uuid
from contextlib import closing
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "runtime"))

import re

from orchestrator.agentic import Tool
from orchestrator.cliproxy_adapter import (
    CliProxyApiAdapter,
    HttpResponse,
    ManagedTransport,
)
from orchestrator.contracts import (
    AcceptanceCriterion,
    Artifact,
    ExecutionMode,
    ExecutionStrategy,
    ParentRequest,
    ResourceConstraints,
    TaskContract,
    VerificationType,
)
from orchestrator.dag import validate_dag
from orchestrator.runtime import RequestRuntime
from router import intelligence, registry
from router.capacity import allocations
from router.grants import issue_grant
from router.liveness import _unique
from router.requirement_evidence import install_requirement_evidence


class WorkspaceSet:
    def __init__(self):
        self.by_task = {}

    def add(self, name, scope):
        root = scope.root.resolve()
        for prior in self.by_task.values():
            other = prior.root.resolve()
            if root.is_relative_to(other) or other.is_relative_to(root):
                raise ValueError("Overlapping mutable roots")
        if name in self.by_task:
            raise ValueError("Duplicate mutable task")
        self.by_task[name] = scope

    def verify(self, task, content):
        return self.by_task[task.task_id].verify(task, content)

    @property
    def report(self):
        if len(self.by_task) == 1:
            return next(iter(self.by_task.values())).report
        return {"by_task": {k: v.report for k, v in self.by_task.items()}}


def plan(spec, run):
    scopes = WorkspaceSet()
    tasks = []
    if (
        spec.keys() - {"tasks", "recover", "parallel", "joined", "providers", "wait"}
        or (
            "providers" in spec
            and (
                not isinstance(spec["providers"], list)
                or not spec["providers"]
                or not all(isinstance(p, str) and p.strip() for p in spec["providers"])
            )
        )
        or not isinstance(spec.get("joined", ""), str)
        or type(spec.get("recover", False)) is not bool
        or type(spec.get("parallel", False)) is not bool
        or type(spec.get("wait", False)) is not bool
        or not isinstance(spec["tasks"], list)
        or not spec["tasks"]
    ):
        raise ValueError("Invalid plan")
    multiple = sum(isinstance(t, dict) and "workspace" in t for t in spec["tasks"]) > 1
    for item in spec["tasks"]:
        if (
            not isinstance(item, dict)
            or item.keys()
            - {
                "id",
                "objective",
                "expected",
                "workspace",
                "dependencies",
                "csv_row",
                "deliverable",
                "category",
            }
            or ("category" in item and (
                not isinstance(item["category"], str)
                or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", item["category"])
            ))
            or not all(
                isinstance(item.get(k), str)
                and bool(item[k].strip())
                for k in ("id", "objective")
            )
            or len(item.keys() & {"workspace", "csv_row", "expected", "deliverable"})
            != 1
            or (
                "csv_row" in item
                and (
                    not isinstance(item["csv_row"], list)
                    or not 1 <= len(item["csv_row"]) <= 128
                    or not all(
                        isinstance(value, str)
                        for value in item["csv_row"]
                    )
                )
            )
            or (
                "expected" in item
                and (
                    not isinstance(item["expected"], str)
                    or not item["expected"].strip()
                )
            )
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", item["id"])
            or not isinstance(item.get("dependencies", []), list)
            or not all(isinstance(d, str) for d in item.get("dependencies", []))
        ):
            raise ValueError("Invalid child")
        name = item["id"]
        if "deliverable" in item and (
            item["deliverable"] not in ("text", "json-object")
            or any(
                name in child.get("dependencies", [])
                for child in spec["tasks"]
                if isinstance(child, dict)
            )
            or "joined" in spec
        ):
            raise ValueError("Unverified deliverables must be terminal")
        if "workspace" in item:
            if __package__:
                from .workspace import Workspace
            else:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from workspace import Workspace
            project_scope = set(item["workspace"]) == {"project"}
            if project_scope:
                if __package__:
                    from .project import Project
                else:
                    from project import Project
                scope = Project(item["workspace"], name)
            else:
                scope = Workspace(item["workspace"], name)
            tool_name = f"check_fix_{len(scopes.by_task)}" if multiple else "check_fix"
            scopes.add(name, scope)
            scope.iterative = True
            criterion = AcceptanceCriterion(
                "workspace-cases",
                "Change and verify",
                VerificationType.AUTO,
                item["workspace"],
            )
            tasks.append(
                TaskContract(
                    task_id=name,
                    parent_request_id=run,
                    objective=(scope.prompt(item["objective"], tool_name) if project_scope else scope.prompt(item["objective"]))
                    + (f" First call {tool_name} with source containing a JSON file mapping. Return the checked_sha256 JSON receipt."
                       if project_scope else
                       f" First call {tool_name} with proposed source. Correct failures and return the tested source as JSON."),
                    dependencies=item.get("dependencies", []),
                    expected_artifacts=[Artifact(name, name + ".txt")],
                    required_capability="ROUTINE_CODING",
                    task_class="coding",
                    tools=[tool_name],
                    execution_mode_requirement=ExecutionMode.AGENTIC,
                    acceptance_criteria=[criterion],
                    fallback_policy="exhaust" if spec.get("recover") else None,
                    constraints={
                        "workspace": item["workspace"],
                        "max_output_tokens": scope.max_output_tokens if project_scope else 1024,
                        "max_iterations": 4,
                    },
                )
            )
            continue
        criterion = AcceptanceCriterion(
            "output-shape"
            if "deliverable" in item
            else "csv-row"
            if "csv_row" in item
            else "exact",
            "Required output",
            VerificationType.AUTO,
            item.get("deliverable", item.get("csv_row", item.get("expected"))),
        )
        tasks.append(
            TaskContract(
                task_id=name,
                parent_request_id=run,
                objective=item["objective"],
                dependencies=item.get("dependencies", []),
                expected_artifacts=[Artifact(name, name + ".txt")],
                required_capability="ONE_SHOT_TEXT",
                task_class="consultation",
                execution_mode_requirement=ExecutionMode.ONE_SHOT,
                acceptance_criteria=[criterion],
                fallback_policy="exhaust" if spec.get("recover") else None,
                constraints={"max_output_tokens": 1024, "max_iterations": 1},
            )
        )
    for task, child in zip(tasks, spec["tasks"], strict=True):
        if spec.get("wait"):
            task.constraints["wait"] = True
        if "category" in child:
            task.constraints["category"] = child["category"]
    return tasks, scopes if scopes.by_task else None


BASE = "http://127.0.0.1:8317/v1"
KEY = "HERMES_PROVIDER_CLI_PROXY_78966EC8_API_KEY"


class LocalProxy:
    """No redirects, ambient HTTP proxies or HTTP retries."""

    reported_model = None
    status = None

    def models(self):
        with closing(http.client.HTTPConnection("127.0.0.1", 8317, timeout=5)) as conn:
            conn.request(
                "GET",
                "/v1/models",
                headers={"Authorization": "Bearer " + os.environ[KEY]},
            )
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("Proxy inventory unavailable")
            return {row["id"] for row in json.loads(response.read(2000000))["data"]}

    def post(self, url, headers, body, timeout_s):
        if url != BASE + "/chat/completions":
            raise ValueError("Unexpected destination")
        with closing(
            http.client.HTTPConnection("127.0.0.1", 8317, timeout=timeout_s)
        ) as conn:
            conn.request("POST", "/v1/chat/completions", body, headers)
            response = conn.getresponse()
            self.status = response.status
            data = response.read(2000000)
            if self.status == 200:
                try:
                    self.reported_model = json.loads(data).get("model")
                except (ValueError, AttributeError):
                    pass
            return HttpResponse(self.status, dict(response.getheaders()), data)


def execute(args, work, catalog, cfg, inventory, wire, *, origin=None):
    from orchestrator.checkpoints import run_lock

    origin = uuid.uuid4().hex if origin is None else origin
    if not isinstance(origin, str) or not origin.strip():
        raise ValueError("Missing host identity")
    run = hashlib.sha256(origin.encode()).hexdigest()
    registry.init_router_db()
    try:
        with run_lock(registry.ROUTER_DB, run):
            return _execute_locked(args, work, catalog, cfg, inventory, wire, origin=origin)
    except BlockingIOError:
        return {"run_id": run, "status": "UNKNOWN", "parent_accepted": False,
                "outcome": "Run executor active; do not replay"}


def _execute_locked(args, work, catalog, cfg, inventory, wire, *, origin):
    # Only the trusted host supplies origin. Direct library calls start fresh runs.
    if origin is None:
        origin = uuid.uuid4().hex
    if not isinstance(origin, str) or not origin.strip():
        raise ValueError("Missing host identity")
    run = hashlib.sha256(origin.encode()).hexdigest()
    fingerprint = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
    registry.init_router_db()
    db = registry.ROUTER_DB
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS host_runs(run TEXT PRIMARY KEY, fingerprint TEXT, report TEXT, context TEXT)"
        )
        prior = conn.execute(
            "SELECT fingerprint,report FROM host_runs WHERE run=?", (run,)
        ).fetchone()
        if prior:
            if prior[0] != fingerprint:
                raise ValueError("Host invocation conflict")
            if prior[1] is not None:
                return json.loads(prior[1])
            # Only new checkpoint-aware runs are resumable. Legacy NULL reports
            # (including retained ambiguous runs) remain fenced and untouched.
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='runtime_requests'").fetchone() or not conn.execute(
                "SELECT 1 FROM runtime_requests WHERE run=?", (run,)
            ).fetchone():
                return {"run_id": run, "status": "UNKNOWN", "parent_accepted": False,
                        "outcome": "Pending or uncertain; do not replay"}
        else:
            conn.execute(
                "INSERT INTO host_runs(run,fingerprint) VALUES(?,?)", (run, fingerprint)
            )
    try:
        result = _execute(args, work, catalog, cfg, inventory, wire, run)
    except (ValueError, TypeError, KeyError, OSError):
        # Context is committed before any dispatch. Only preflight failures
        # may be classified as definitively unsent; later errors stay UNKNOWN.
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute(
                "UPDATE host_runs SET report=? WHERE run=? AND context IS NULL",
                (json.dumps({"run_id": run, "status": "BLOCKED",
                             "parent_accepted": False, "model_calls": 0,
                             "outcome": "Preflight rejected; no dispatch"}), run),
            )
        raise
    # Keep output artifacts, not planner prompts or injected workspace source.
    result.pop("objective", None)
    if isinstance(result.get("task_results"), dict):
        result["task_results"].pop("objective", None)
    for out in result.get("task_outputs", {}).values():
        out.pop("objective", None)
    report = json.dumps(result, allow_nan=False)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE host_runs SET report=? WHERE run=?", (report, run))
    return json.loads(report)


def _execute(args, work, catalog, cfg, inventory, wire, run):
    start = time.monotonic()
    objective, contract = args["task"], args["contract"]
    if (
        set(args) != {"task", "contract"}
        or not isinstance(contract, dict)
        or not isinstance(objective, str)
        or not objective.strip()
    ):
        raise ValueError("Invalid task")
    # Desktop may retain the old strict schema until its gateway restarts.
    # Require explicit framing on BOTH fields. No inferred workspace from text.
    marker = "workspace-v1:"
    if (
        objective.startswith(marker)
        and set(contract) == {"expected"}
        and isinstance(contract["expected"], str)
        and contract["expected"].startswith(marker)
    ):
        objective = objective[len(marker) :].strip()
        contract = json.loads(
            contract["expected"][len(marker) :], object_pairs_hook=_unique
        )
        if (
            not objective
            or not isinstance(contract, dict)
            or "expected" in contract
            or "tasks" in contract
        ):
            raise ValueError("Invalid workspace envelope")
    scope = None
    limits = {"max_output_tokens": 1024, "max_iterations": 1}
    managed = "tasks" in contract
    if managed:
        tasks, scope = plan(contract, run)
        errors = validate_dag(
            ParentRequest(parent_request_id=run, objective=objective, tasks=tasks)
        )
        if errors:
            raise ValueError("; ".join(errors))
    else:
        if set(contract) == {"expected"}:
            expected = contract["expected"]
            if (
                not isinstance(expected, str)
                or not expected.strip()
            ):
                raise ValueError("Exact output required")
            criterion = AcceptanceCriterion(
                "exact", "Required output", VerificationType.AUTO, expected
            )
        else:
            if __package__:
                from .workspace import Workspace
            else:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from workspace import Workspace
            scope = Workspace(contract, run)
            objective = scope.prompt(objective)
            limits["workspace"] = contract
            criterion = AcceptanceCriterion(
                "workspace-cases", "Change and verify", VerificationType.AUTO, contract
            )
        task = TaskContract(
            task_id=run,
            parent_request_id=run,
            objective=objective,
            required_capability="ROUTINE_CODING",
            task_class="coding",
            constraints=limits,
            acceptance_criteria=[criterion],
        )
        tasks = [task]
    main = os.environ.get("ROUTER_MAIN_MODEL") if managed else None
    if managed and not main:
        raise ValueError("Host main identity required")
    paths = {"HERMES_CONFIG": cfg, "ROUTER_PROVIDER_CONFIG": catalog}
    state = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}
    db = registry.ROUTER_DB
    registry.REGISTRY_PATH = str(catalog)
    rows = json.loads(catalog.read_bytes(), object_pairs_hook=_unique)["models"]
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        intelligence.initialize(c)
        version, policy = intelligence.current(c)
        context = {
            "registry_version": state["ROUTER_PROVIDER_CONFIG"],
            "policy_version": version,
            "policy": policy,
            "ranking_version": hashlib.sha256(
                Path(sys.modules["router.scheduler"].__file__).read_bytes()
            ).hexdigest(),
            "classes": {t.task_id: t.task_class for t in tasks},
            "categories": {t.task_id: t.constraints.get("category", t.task_class) for t in tasks},
            "main_model": main,
            "providers": {r.get("model_id"): r.get("provider") for r in rows},
            "registry": [
                {
                    k: r[k]
                    for k in (
                        "model_id",
                        "provider",
                        "evaluation",
                        "max_output_tokens",
                        "capacity",
                        "evidence_source",
                        "verified_method",
                        "task_categories",
                        "verified_capability",
                        "shared_quota_group",
                    )
                    if k in r
                }
                for r in rows
            ],
            "documented": "UNKNOWN unless sourced",
            "assumption": "operator limits; conservative completion window",
            "inventory": sorted(inventory),
        }
        prior_context = c.execute("SELECT context FROM host_runs WHERE run=?", (run,)).fetchone()
        if prior_context and prior_context[0] and json.loads(prior_context[0]).get("main_model") != main:
            raise ValueError("Pinned session Main changed during recovery")
        c.execute(
            "UPDATE host_runs SET context=COALESCE(context,?) WHERE run=?", (json.dumps(context), run)
        )
    main_allowed = (
        contract.get("recover") and os.environ.get("ROUTER_ALLOW_MAIN", "0") == "1"
    )
    main_state = "not in inventory" if managed else "legacy"
    models = {}
    bindings = {}
    evidence = []
    schedule = json.loads(os.environ.get("ROUTER_NATIVE_RETRY", "{}")) if managed else {}
    if not isinstance(schedule, dict) or any(
        key not in ("500", "503") or not isinstance(delays, list)
        or any(type(d) not in (int, float) or not 0 < d <= 60 for d in delays)
        for key, delays in schedule.items()
    ):
        raise ValueError("Invalid native retry schedule")
    requested = max(t.constraints["max_output_tokens"] for t in tasks)
    # Keep a conservative grant when the route has no trusted limit. For
    # implicit project budgets only, defer sizing to each physical route.
    implicit = [task for task in tasks if managed and scope and
                getattr(scope.by_task.get(task.task_id), "explicit_output_limit", True) is False]
    output_caps = {}
    limits_by_pool = allocations(rows)
    for row in rows:
        model = row.get("model_id")
        provider = row.get("provider")
        if (
            intelligence.denied(policy, model, provider)
            or row.get("shared_quota_group") not in limits_by_pool
            or row.get("enabled") is not True
            or row.get("access_policy", "NORMAL") != "NORMAL"
            or row.get("approval_required", False) is not False
            or row.get("excluded", False) is not False
            or row.get("route_name", model) != model
            or not isinstance(row.get("evidence_source"), str)
            or not row["evidence_source"].strip()
        ):
            if managed and model == main:
                main_state = "missing capacity or authorization"
            continue
        caps = [source["max_output_tokens"] for source in (row, row.get("capacity") or {})
                if "max_output_tokens" in source]
        if any(type(cap) is not int or not 0 < cap < 2**63 for cap in caps):
            continue
        output_caps[model] = min(caps) if implicit and caps else min([requested, *caps])
        bindings[model] = row["shared_quota_group"]
        if managed and provider not in contract.get("providers", [provider]):
            if model == main:
                main_state = "excluded by request"
            continue
        if managed and model == main:
            if row.get("reserved"):
                main_state = "reserved"
            elif (
                row.get("removed")
                or row.get("enabled") is not True
                or row.get("usage_mode") != "active"
            ):
                main_state = "disabled or removed"
            elif model not in inventory:
                main_state = "absent from proxy"
            elif not registry.managed_evidence(row):
                main_state = "unsupported binding or insufficient evidence"
            elif not main_allowed:
                main_state = "recovery not authorized"
            else:
                main_state = "subject to per-task Scheduler and grant checks"
        if managed:
            entry = registry.managed_evidence(row)
            if model == main and not main_allowed:
                continue
            if entry and model in inventory:
                if (
                    sum(r.get("model_id", r.get("route_name")) == model for r in rows)
                    != 1
                ):
                    raise ValueError("Ambiguous inventory")
                models[model] = provider
                evidence.append(entry)
                for method in ("AGENTIC", "ONE_SHOT"):
                    extra = registry.managed_evidence(row, mode=method)
                    if extra is not None and extra != entry:
                        evidence.append(extra)
            continue
        if (
            provider == "sealion"
            and model in inventory
            and row.get("usage_mode") == "agentic"
            and row.get("verification_status") == "verified"
            and row.get("agentic") is True
            and row.get("shared_quota_group") == provider
            and not row.get("removed")
            and not row.get("reserved")
        ):
            if sum(r.get("model_id", r.get("route_name")) == model for r in rows) != 1:
                raise ValueError("Ambiguous inventory")
            models[model] = provider
    with closing(sqlite3.connect(db)) as c:
        resuming = bool(c.execute("SELECT 1 FROM sqlite_master WHERE name='runtime_requests'").fetchone()
                        and c.execute("SELECT 1 FROM runtime_requests WHERE run=?", (run,)).fetchone())
    if not models and not resuming:
        if managed:
            return {
                "run_id": run,
                "status": "BLOCKED",
                "parent_accepted": False,
                "main_eligibility": main_state,
                "error": "No authorized route with current capacity and verified binding",
                "objective": objective,
                "usage": {"accounting": "UNKNOWN", "total_tokens": None},
                "model_calls": 0,
                "duration_s": time.monotonic() - start,
                "settlement": [],
                "task_outputs": {
                    t.task_id: {
                        "objective": t.objective,
                        "status": "blocked",
                        "attempts": [],
                    }
                    for t in tasks
                },
            }
        raise ValueError("No authorized legacy route with current capacity")
    projection = work / "routes.json"
    os.environ.update(
        {k: str(v) for k, v in paths.items()},
        HERMES_ROUTE_STATE=str(projection),
        HERMES_SHADOW_LOG=str(work / "shadow.json"),
    )
    state.update(
        observed_at=int(time.time()),
        allocations=limits_by_pool,
        categories={r["model_id"]: r.get("task_categories", []) for r in rows if r.get("model_id") in models},
        overlay=policy,
        bindings=bindings,
        evaluations={
            row["model_id"]: row["evaluation"]
            for row in rows
            if row.get("model_id") in models and "evaluation" in row
        },
        providers=dict.fromkeys(models.values(), True),
        models=models,
        routes={r["model_id"]: r.get("route_name", r["model_id"])
                for r in rows if r.get("model_id") in models},
        options={},
    )
    projection.write_text(json.dumps(state))
    registry.populate_router_db(evidence)
    if managed:
        # Only reviewed catalog rows qualify requirements. Neither the plan nor
        # generic tool_calling evidence proves support for a named tool.
        with closing(sqlite3.connect(db)) as conn, conn:
            for row in rows:
                model = row.get("model_id")
                if model not in models:
                    continue
                entry = registry.managed_evidence(row)
                install_requirement_evidence(
                    conn, model_id=model, provider=row["provider"],
                    upstream_model_id=row.get("upstream_model_id", model),
                    route=row.get("route_name", model), adapter=entry.adapter,
                    capability_group=entry.capability_group, task_class=entry.task_class,
                    evidence=row.get("requirement_evidence"))
    # The adapter clamps this envelope again to the selected grant on every send.
    for task in implicit:
        task.constraints["max_output_tokens"] = max(
            (output_caps[model] for model in models), default=task.constraints["max_output_tokens"]
        )
    # Only an operator-approved large project gets the longer non-streaming
    # window. Leave time for checks and a fresh continuation before grant expiry.
    large_project = managed and any(
        "project" in task.constraints.get("workspace", {})
        and task.constraints["max_output_tokens"] > 1024 for task in tasks
    )
    # Two full writer windows plus time for checks and recovery.
    duration = 360 if large_project else 110
    grants = {}
    for model, provider in models.items():
        with closing(sqlite3.connect(db)) as conn, conn:
            # 'agentic' describes mode, not availability. Require current /models evidence.
            current = conn.execute(
                "UPDATE catalog SET availability='AVAILABLE' WHERE model_id=? "
                "AND live=1 AND retired=0 AND provider=? AND model_id IN "
                "(SELECT model_id FROM access_policy WHERE policy='NORMAL')",
                (model, provider),
            ).rowcount
        if current:
            route_evidence = [e for e in evidence if e.model_id == model]
            grants[model] = issue_grant(
                model,
                provider,
                bindings[model],
                run,
                "advanced-router-orc",
                sum(2 * t.constraints["max_iterations"] - 1 for t in tasks)
                + sum(max(map(len, schedule.values()), default=0) for t in tasks
                      if t.fallback_policy == "exhaust"),
                output_caps[model],
                ttl_minutes=7 if large_project else 3,
                execution_modes=",".join(sorted({e.adapter for e in route_evidence})) if route_evidence else "AGENTIC",
                allowed_task_classes=",".join(sorted({e.task_class for e in route_evidence})) if route_evidence else "coding",
                db_path=db,
            )["grant_id"]
    if not grants and not resuming:
        raise ValueError("No authorized pool")

    if large_project:
        upstream = wire
        deadline = time.monotonic() + duration

        class ProjectWire:
            def post(self, url, headers, body, timeout_s):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Project deadline exceeded")
                # A sibling review does not inherit the project writer's timeout.
                if json.loads(body)["max_tokens"] <= 1024:
                    timeout_s = min(timeout_s, 100)
                return upstream.post(url, headers, body, min(timeout_s, remaining))

        wire = ProjectWire()
    transport = ManagedTransport(wire, db, BASE + "/chat/completions")
    adapter = CliProxyApiAdapter(
        BASE,
        api_key_env=KEY,
        http_client=transport,
        timeout_s=150 if large_project else 100,
        require_managed=True,
    )
    tools = {}
    if managed and scope:
        for task in tasks:
            if task.task_id in scope.by_task:
                tools[task.tools[0]] = Tool(
                    "Test a replacement without writing",
                    {"source": "string"},
                    # Runtime deep-copies tool definitions. Keep the verifier's exact scope.
                    lambda source, bound=scope.by_task[task.task_id]: (
                        getattr(bound, "tool_check", bound.check_candidate)(source)
                    ),
                )

    def record_task(task, response):
        # Commit before starting a dependent task. Do not store prompts or output bodies.
        status = response["status"]
        if status == "success" and any(c.criterion_id == "output-shape" for c in task.acceptance_criteria):
            status = "UNVERIFIED"
        attempts = [{key: attempt.get(key) for key in (
            "number", "selected_model", "provider", "execution_mode", "role", "kind",
            "reservation_id", "quota_identity", "settlement", "managed_receipt", "acceptance_outcome",
            "duration_s", "http_status", "failure_category", "transport",
            "execution_outcome", "token_usage", "invocation_outcome", "length_continuation",
        )} for attempt in response["attempts"]]
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS task_history("
                "run TEXT, task TEXT, category TEXT, status TEXT, attempts TEXT, "
                "completed_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(run,task))"
            )
            conn.execute(
                "INSERT OR IGNORE INTO task_history(run,task,category,status,attempts) VALUES(?,?,?,?,?)",
                (run, task.task_id, context["categories"][task.task_id], status,
                 json.dumps(attempts, allow_nan=False)),
            )

    runtime = RequestRuntime(
        task_observer=record_task,
        durable_recovery=True,
        retry_schedule=schedule,
        db_path=db,
        run_id=run,
        grant_id="no-default",
        route_grants=grants,
        adapter=adapter,
        main_model=main,
        inventory_order=tuple(grants),
        tools=tools,
        workspace_verifier=scope.verify if scope else None,
    )
    result = runtime.execute(
        ParentRequest(
            parent_request_id=run,
            objective=objective,
            tasks=tasks,
            expected_joined=contract.get("joined"),
            execution_strategy=ExecutionStrategy.HYBRID
            if len(tasks) > 1
            else ExecutionStrategy.SINGLE,
            resource_constraints=ResourceConstraints(
                max_duration_s=duration,
                max_concurrent_children=2 if contract.get("parallel") else 1,
            ),
        )
    )
    if managed:
        for child in contract["tasks"]:
            if "deliverable" in child:
                out = result["task_outputs"][child["id"]]
                if out.get("acceptance_outcome") == "passed":
                    out["shape_verified"] = child["deliverable"]
                    out["acceptance_outcome"] = "UNVERIFIED"
                    result["parent_accepted"] = False
    elapsed = round(time.monotonic() - start, 3)
    with closing(sqlite3.connect(db)) as conn:
        statuses = dict(
            conn.execute(
                "SELECT id,status FROM quota_reservations WHERE run_id=?", (run,)
            )
        )
        settlement = conn.execute(
            "SELECT status, dispatched_at FROM quota_reservations WHERE run_id=?",
            (run,),
        ).fetchall()
    if prior_context and prior_context[0] and any(status == "UNKNOWN_OUTCOME" for status, _ in settlement):
        result.update(status="UNKNOWN", parent_accepted=False)
    attempts = [
        a for output in result["task_outputs"].values() for a in output["attempts"]
    ]
    for attempt in attempts:
        attempt["settlement"] = statuses.get(attempt["reservation_id"])
    measured = [
        a["token_usage"]
        for a in attempts
        if (a["token_usage"] or {}).get("accounting") == "ACTUAL"
    ]
    return {
        **result,
        "coverage": {
            "observed": len(measured),
            "attempted": len(attempts),
            "input": sum(u["prompt_tokens"] for u in measured) if measured else None,
            "output": sum(u["completion_tokens"] for u in measured)
            if measured
            else None,
        },
        "main_eligibility": main_state,
        "duration_s": elapsed,
        "settlement": settlement,
        "output": result["task_outputs"].get(run),
        "workspace": scope.report if scope else None,
        "model_calls": sum(a["adapter_invoked"] for a in attempts),
        "retries": sum(a["kind"] == "retry" and a["adapter_invoked"] for a in attempts),
        "fallbacks": sum(
            a["kind"] == "fallback" and a["adapter_invoked"] for a in attempts
        ),
    }


if __name__ == "__main__":
    home = Path(os.environ["HERMES_HOME"])
    wire = LocalProxy()
    try:
        report = execute(
            json.load(sys.stdin),
            Path.cwd(),
            home / "skills/model-routing-policy/registry.json",
            home / "config.yaml",
            wire.models(),
            wire,
            origin=os.environ["ROUTER_ORIGIN"],
        )
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        sqlite3.Error,
        http.client.HTTPException,
    ) as exc:
        report = {"error": type(exc).__name__, "outcome": "UNKNOWN; do not replay"}
    if report.get("model_calls") == 1:
        report.update(proxy_http=wire.status, proxy_model=wire.reported_model)
    print(json.dumps(report))