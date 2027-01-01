"""Quality-Aware Quota Scheduler.

Deterministic, quality-aware model selection with quota constraints,
token/latency optimization, and classified fallback.
"""
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

try:  # package-qualified context (repository root on sys.path)
    from router.capacity import available, finish
    from router.liveness import live as route_live
    from router.liveness import snapshot
    from router.registry import ROUTER_DB
    from router.requirement_evidence import (
        load_requirement_evidence,
        requirement_rejections,
    )
except ImportError:  # standalone context: router/ directory itself on sys.path
    from capacity import available, finish  # type: ignore[no-redef]
    from liveness import live as route_live  # type: ignore[no-redef]
    from liveness import snapshot  # type: ignore[no-redef]
    from registry import ROUTER_DB  # type: ignore[no-redef]  # dual-context import fallback
    from requirement_evidence import load_requirement_evidence, requirement_rejections


class IdempotencyConflictError(Exception):
    """Raised when an idempotency key is reused with conflicting reservation identity."""


def _parse_score(score_str: str | None) -> float | None:
    """Parse a score string like '7/7' into a float (0.0-1.0).

    Returns None if the score is missing or unparseable.
    """
    if not score_str:
        return None
    try:
        parts = score_str.strip().split("/")
        if len(parts) != 2:
            return None
        correct = int(parts[0])
        total = int(parts[1])
        if total == 0:
            return None
        return correct / total
    except (ValueError, ZeroDivisionError):
        return None


def _compute_quality_score(coding: str | None, debugging: str | None,
                           architecture: str | None, review: str | None) -> tuple:
    """Compute a composite quality score from evidence scores.

    Returns (score, provenance, comparable) where:
    - score: float or None if no evidence (diagnostic only)
    - provenance: description of the evidence source
    - comparable: False — comparability cannot be verified from current metadata

    NOTE: A shared evidence_source string does NOT prove comparability.
    Evaluation criteria, methodology version, and Task Contract metadata
    are not stored in the database. Diagnostic scores are preserved for
    visibility but must not influence candidate ranking.
    """
    scores = []
    labels = []
    if coding:
        s = _parse_score(coding)
        if s is not None:
            scores.append(s)
            labels.append("coding")
    if debugging:
        s = _parse_score(debugging)
        if s is not None:
            scores.append(s)
            labels.append("debugging")
    if architecture:
        s = _parse_score(architecture)
        if s is not None:
            scores.append(s)
            labels.append("architecture")
    if review:
        s = _parse_score(review)
        if s is not None:
            scores.append(s)
            labels.append("review")

    if not scores:
        return None, None, False

    avg = sum(scores) / len(scores)
    provenance = "avg({}) from phase1_benchmark [DIAGNOSTIC ONLY]".format("+".join(labels))
    return avg, provenance, False

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class TaskContract:
    """Scheduler TaskContract.

    Preserves all fields from the Orchestrator TaskContract that are relevant
    to routing, execution, verification, or fallback. The conversion from the
    Orchestrator contract must be semantically faithful — no silent loss or
    weakening of constraints.
    """
    capability: str
    task_class: str
    # Orchestrator fields preserved for routing/execution/verification/fallback
    task_id: str = ""
    parent_request_id: str = ""
    objective: str = ""
    acceptance_criteria: str = ""
    acceptance_criteria_structured: list = field(default_factory=list)
    dependencies: list = field(default_factory=list)
    tools: list = field(default_factory=list)
    constraints: dict | None = None
    expected_artifacts: list = field(default_factory=list)
    verification: str = ""
    fallback_policy: str | None = None
    priority: int = 5
    required: bool = True
    # Scheduler-specific routing fields
    required_repository_access: bool = False
    required_tools: list = field(default_factory=list)
    side_effect_scope: str = "none"
    output_kind: str = "text"
    risk_level: str = "low"
    context_budget: int = 32768
    allowed_execution_adapters: list = field(default_factory=list)
    # Explicit fit requirements, not generation limits or legacy budget defaults.
    required_context_tokens: int | None = None
    required_output_tokens: int | None = None


@dataclass
class Candidate:
    model_id: str
    provider: str
    quota_identity: str
    capability_group: str
    task_class: str
    execution_mode: str
    quality_score: float
    evidence_state: str
    lifecycle: str
    latency_p50_s: float | None = None
    token_efficiency: float | None = None
    rpm_limit: int | None = None
    tool_calling: str | None = None
    available: bool = True
    reserved: bool = False
    disabled: bool = False
    policy: str = "NORMAL"
    rejection_reasons: list = field(default_factory=list)
    quality_provenance: str | None = None
    quality_comparable: bool = False
    upstream_model_id: str | None = None
    requirement_evidence: tuple | None = None


@dataclass
class ScheduleDecision:
    task_id: str
    run_id: str
    task_class: str
    execution_mode: str
    candidates: list
    rejected: list
    selected_model: str | None
    provider: str | None
    quota_identity: str | None
    capability_evidence: str | None
    selection_reason: str
    quota_state: str
    budget_reservations: dict
    usage_state: str
    fallback_eligible: bool
    decision_timestamp: str
    shadow_mode: bool = False
    current_route: str | None = None
    proposed_route: str | None = None
    capability_group: str | None = None
    # Provider quota state: UNKNOWN when no Provider-reported capacity evidence
    # exists. Internal concurrency reservations do NOT confirm Provider quota.
    provider_quota_state: str = "UNKNOWN"
    provider_quota_source: str = "none"


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

class Scheduler:
    def __init__(self, db_path: str = ROUTER_DB, shadow_mode: bool = False, *, state_provider=None):
        self.db_path = db_path
        self._state_provider = state_provider
        self.shadow_mode = shadow_mode
        self._created: set[str] = set()
        self.main_model: str | None = None
        self.rejected_pools: set[str] = set()
        self.inventory_order: tuple[str, ...] = ()
        self.receipt: dict = {}
        self.waitable = False
        self.excluded: tuple[str, str] | None = None
        self.pinned_route: tuple[str, str, str, str] | None = None
        self.resume_reservation: str | None = None

    def _state(self):
        """Trusted in-process projection; legacy callers retain file snapshots."""
        return self._state_provider() if self._state_provider is not None else snapshot()

    @contextmanager
    def _transaction(self, *, claim: bool = False):
        """Robust SQLite immediate-transaction context manager.

        Mirrors the consume_grant() cleanup lifecycle:
        - Exactly one connection is created and closed exactly once.
        - BEGIN IMMEDIATE is started inside protected handling.
        - On success: COMMIT (transaction_active cleared).
        - On exception: ROLLBACK only when a transaction is actually active,
          then re-raise the primary exception, chaining any cleanup failure
          as the primary exception's __cause__.
        - If connection creation or BEGIN itself fails, the connection is
          closed and no ROLLBACK is attempted (no active transaction).

        Usage:
            with self._transaction() as conn:
                conn.execute(...)
            # COMMIT on normal exit; ROLLBACK + close on exception.
        """
        conn = None
        transaction_active = False
        primary_exception = None
        cleanup_exception = None

        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("BEGIN IMMEDIATE")
            transaction_active = True
            try:
                yield conn
            except Exception as e:
                primary_exception = e
                raise
            else:
                conn.execute("COMMIT")
                transaction_active = False
        except Exception as e:
            if primary_exception is None:
                primary_exception = e
            raise
        finally:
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
            if claim and primary_exception is None and cleanup_exception is not None:
                raise sqlite3.OperationalError("Claim committed; cleanup uncertain, hold retained") from cleanup_exception
            if claim and primary_exception is not None and cleanup_exception is None:
                # BEGIN never returned or an active transaction rolled back successfully.
                primary_exception.__dict__["claim_not_committed"] = True
            if primary_exception is not None and cleanup_exception is not None:
                primary_exception.__cause__ = cleanup_exception

    def schedule(self, contract: TaskContract, run_id: str, task_id: str,
                 current_route: str | None = None) -> ScheduleDecision:
        """Run the deterministic scheduling decision.

        Returns a ScheduleDecision with the selected model and all evidence.
        """
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Step 1: Discover candidates
        candidates = self._discover_candidates(contract)

        # Step 2: Filter eligibility
        eligible = self._filter_eligible(candidates, contract)

        # Rank only routes that can compete for this dispatch. Held Main and
        # exhausted pools must not invalidate comparable specialist evidence.
        self.waitable = False
        quota_ok = self._check_quota(eligible, contract)
        if self.waitable and not self.pinned_route and self.main_model:
            quota_ok = [c for c in quota_ok if c.model_id != self.main_model]
        if self.main_model:
            specialists = [c for c in quota_ok if c.model_id != self.main_model]
            if specialists:
                for c in quota_ok:
                    if c.model_id == self.main_model:
                        c.rejection_reasons.append("main_held_in_reserve")
                quota_ok = specialists
        quota_ok = self._rank_by_quality(quota_ok, contract)
        overlay = self._state().get("overlay", {}) if self.inventory_order else {}
        priority = overlay.get("tasks", {}).get(contract.task_class, overlay.get("priority", []))
        if priority:
            quota_ok.sort(key=lambda c: next((i for i, key in enumerate(priority)
                          if key in ("model:" + c.model_id, "provider:" + c.provider)), len(priority)))
        selected = quota_ok[0] if quota_ok else None

        # Step 6: Build decision record
        decision = ScheduleDecision(
            task_id=task_id,
            run_id=run_id,
            task_class=contract.task_class,
            execution_mode=selected.execution_mode if selected else "AGENTIC",
            candidates=[self._candidate_to_dict(c) for c in candidates],
            rejected=[{"model_id": c.model_id, "reasons": c.rejection_reasons}
                      for c in candidates if c.rejection_reasons],
            selected_model=selected.model_id if selected else None,
            provider=selected.provider if selected else None,
            quota_identity=selected.quota_identity if selected else None,
            capability_evidence=selected.evidence_state if selected else None,
            capability_group=selected.capability_group if selected else None,
            selection_reason=(f"Capability mismatch: required={contract.capability}, "
                              f"available={[c.capability_group for c in candidates]}"
                              if candidates and getattr(contract, "capability", None) and
                              all(c.capability_group != contract.capability for c in candidates)
                              else self._selection_reason(selected, contract, quota_ok)),
            quota_state="INTERNAL_CAPACITY_OK" if selected else "NO_ELIGIBLE_MODEL",
            budget_reservations={},
            usage_state="UNKNOWN",
            fallback_eligible=bool(quota_ok),
            decision_timestamp=now,
            shadow_mode=self.shadow_mode,
            current_route=current_route,
            proposed_route=selected.model_id if selected else None,
            # Provider quota is UNKNOWN unless the Provider explicitly reports
            # capacity. Internal reservations do NOT confirm Provider quota.
            provider_quota_state="UNKNOWN",
            provider_quota_source="none",
        )

        if priority:
            decision.selection_reason += f"; operator priority {priority}"
        self.receipt = {"reason": decision.selection_reason, "rejected": decision.rejected,
                        "upstream_quota": decision.provider_quota_state,
                        "capability": decision.capability_evidence,
                        "tool_calling": selected.tool_calling if selected else None,
                        "quality_source": selected.quality_provenance if selected and selected.quality_comparable else None,
                        "access": selected.policy if selected else None,
                        "capacity": decision.quota_state}
        return decision

    def _discover_candidates(self, contract: TaskContract, *, conn=None) -> list:
        """Discover candidate models from the registry."""
        owned = conn is None
        if owned:
            conn = sqlite3.connect(self.db_path)
        try:
            columns = {r[1] for r in conn.execute("PRAGMA table_info(capability_evidence)")}
            tool_column = "ce.tool_calling" if "tool_calling" in columns else "NULL"
            rows = conn.execute(
                "SELECT c.model_id, c.provider, c.credential_identity, "
                "ce.capability_group, ce.task_class, ce.adapter, "
                "ce.evidence_state, c.availability, c.live, c.retired, "
                "ap.policy, ce.coding_score, ce.debugging_score, "
                f"ce.architecture_score, ce.review_score, ce.evidence_source, {tool_column}, c.upstream_model_id "
                "FROM catalog c "
                "LEFT JOIN capability_evidence ce ON c.model_id = ce.model_id "
                "LEFT JOIN access_policy ap ON c.model_id = ap.model_id "
                "WHERE ce.task_class = ? OR ce.task_class IS NULL",
                (contract.task_class,)).fetchall()
            requirements = load_requirement_evidence(conn)
        finally:
            if owned:
                conn.close()

        candidates = []
        for row in rows:
            model_id, provider, credential_identity, cap_group, task_class, \
                adapter, evidence_state, _availability, live, retired, policy, \
                coding_score, debugging_score, arch_score, review_score, \
                _evidence_source, tool_calling, upstream_model_id = row

            # Compute quality score from evidence
            q_score, q_prov, q_comparable = _compute_quality_score(
                coding_score, debugging_score, arch_score, review_score)

            candidate = Candidate(
                model_id=model_id,
                upstream_model_id=upstream_model_id,
                requirement_evidence=requirements.get(model_id),
                tool_calling=tool_calling,
                available=_availability == "AVAILABLE",
                provider=provider,
                quota_identity=credential_identity or provider,
                capability_group=cap_group or "UNKNOWN",
                task_class=task_class or contract.task_class,
                execution_mode=adapter or "UNKNOWN",
                quality_score=q_score if q_score is not None else 0.0,
                evidence_state=evidence_state or "UNVERIFIED",
                lifecycle="active" if (live == 1 and retired == 0) else "retired",
                reserved=(policy == "RESERVED"),
                disabled=(policy == "DISABLED"),
                policy=policy,
                quality_provenance=q_prov,
                quality_comparable=q_comparable,
            )
            candidates.append(candidate)
        return candidates

    def _filter_eligible(self, candidates: list, contract: TaskContract, *, state=None) -> list:
        """Filter candidates by eligibility requirements."""
        eligible = []
        state = self._state() if state is None else state
        for c in candidates:
            # 1. Not disabled
            if c.disabled:
                c.rejection_reasons.append("disabled")
                continue
            # 2. Not retired
            if c.lifecycle != "active":
                c.rejection_reasons.append("retired")
                continue
            # 3. Reserved without explicit authorization
            if c.reserved:
                c.rejection_reasons.append("reserved_requires_grant")
                continue
            # 4. Quarantined models are blocked
            if c.policy == "QUARANTINED":
                c.rejection_reasons.append("quarantined")
                continue
            # 4b. NULL/unknown policy fails closed
            if c.policy is None:
                c.rejection_reasons.append("unknown_access_policy")
                continue
            # 4c. Empty string policy fails closed
            if c.policy == "":
                c.rejection_reasons.append("empty_access_policy")
                continue
            # 4d. Only established policy values may proceed
            if c.policy not in ("NORMAL", "RESERVED", "DISABLED", "QUARANTINED"):
                c.rejection_reasons.append("invalid_access_policy")
                continue
            if c.execution_mode not in ("AGENTIC", "ONE_SHOT", "MAIN"):
                c.rejection_reasons.append("unknown_execution_mode")
                continue
            # 5. Execution mode compatibility
            if contract.allowed_execution_adapters \
                    and c.execution_mode not in contract.allowed_execution_adapters:
                c.rejection_reasons.append("incompatible_execution_mode")
                continue
            # 6. Evidence state - only VERIFIED for production eligibility
            if c.evidence_state != "VERIFIED":
                c.rejection_reasons.append("insufficient_evidence")
                continue
            if not c.available or c.capability_group != getattr(contract, "capability", None):
                c.rejection_reasons.append("unavailable_or_incompatible")
                continue
            reasons = requirement_rejections(c, contract, state)
            if reasons:
                c.rejection_reasons.extend(reasons)
                continue
            if (getattr(contract, "tools", None) or getattr(contract, "required_tools", None)) and (
                    c.tool_calling != "VERIFIED" or c.execution_mode != "AGENTIC"):
                c.rejection_reasons.append("unverified_tool_route")
                continue
            if self.inventory_order and c.model_id not in self.inventory_order:
                c.rejection_reasons.append("outside_host_inventory")
                continue
            if self.inventory_order and c.execution_mode == "AGENTIC":
                limit = state.get("allocations", {}).get(c.quota_identity, {})
                if limit.get("rpm", 0) < 5 or (contract.tools and c.tool_calling != "VERIFIED"):
                    c.rejection_reasons.append("agentic_requires_verified_tools_and_5rpm")
                    continue
            category = (contract.constraints or {}).get("category")
            if category and self.inventory_order:
                categories = state.get("categories", {}).get(c.model_id)
                if not isinstance(categories, list) or category not in categories:
                    c.rejection_reasons.append("unsupported_task_category")
                    continue
            if c.quota_identity in self.rejected_pools:
                c.rejection_reasons.append("previously_rejected_pool")
                continue
            if c.model_id == self.main_model and contract.fallback_policy != "exhaust":
                c.rejection_reasons.append("main_fallback_not_authorized")
                continue
            if self.excluded and (c.model_id == self.excluded[0] or c.quota_identity == self.excluded[1]):
                c.rejection_reasons.append("previously_rejected_route_or_pool")
                continue
            if self.pinned_route and self.pinned_route != (
                    c.model_id, c.provider, c.quota_identity, c.execution_mode):
                c.rejection_reasons.append("different_continuation_route")
                continue
            if not route_live(state, c.provider, c.model_id):
                c.rejection_reasons.append("no_current_route_evidence")
                continue
            eligible.append(c)
        return eligible

    @staticmethod
    def _apply_evaluations(eligible, evaluations):
        """Use only external, like-for-like results; never derive scores here."""
        cohort = None
        for candidate in eligible:
            item = evaluations.get(candidate.model_id)
            if (not isinstance(item, dict) or not isinstance(item.get("source"), str)
                    or not item["source"].strip() or not isinstance(item.get("cohort"), str)
                    or not item["cohort"].strip() or item.get("method") != candidate.execution_mode
                    or item.get("capability") != candidate.capability_group
                    or type(item.get("valid_until")) is not int
                    or item["valid_until"] <= datetime.now(UTC).timestamp()
                    or type(item.get("score")) is not int or not 0 <= item["score"] <= 100
                    or (cohort is not None and cohort != item["cohort"])):
                return
            cohort = item["cohort"]
        for candidate in eligible:
            item = evaluations[candidate.model_id]
            candidate.quality_comparable = True
            candidate.quality_score = item["score"]
            candidate.quality_provenance = item["source"]
            latency = item.get("latency_ms")
            if type(latency) is int and 0 <= latency <= 3600000:
                candidate.latency_p50_s = latency / 1000

    def _rank_by_quality(self, eligible: list, contract: TaskContract) -> list:
        """Rank eligible candidates by quality.

        Ranking safety gate:
        - If ALL candidates have verified comparable evidence: rank by quality score
        - If ANY candidate lacks comparable evidence: fall back to deterministic model_id ordering
        - Diagnostic scores are preserved for visibility but do not influence ranking

        Ranking priority (when comparable):
        1. Quality score descending
        2. Latency ascending
        3. Model ID alphabetical

        Fallback priority (when incomparable):
        1. Model ID alphabetical (deterministic, NOT quality)
        """
        # Host inventory order is explicit, not inferred quality. Legacy callers
        # without ordered inventory retain their deterministic ID tie break.
        def order(c):
            return self.inventory_order.index(c.model_id) if self.inventory_order else c.model_id

        if self.inventory_order:
            self._apply_evaluations(eligible, self._state().get("evaluations", {}))
        # Check comparability
        comparable = [c for c in eligible if c.quality_comparable]
        all_comparable = len(comparable) == len(eligible) and len(eligible) > 0

        if all_comparable:
            # Rule 1: All candidates have comparable evidence
            return sorted(eligible, key=lambda c: (-c.quality_score,
                                                   c.latency_p50_s if c.latency_p50_s is not None else float('inf'),
                                                   order(c)))
        else:
            # Rule 2: Incomparable or unknown evidence
            # Fall back to deterministic model_id ordering (NOT quality-based)
            return sorted(eligible, key=order)

    @staticmethod
    def _active_count(conn, pool, now):
        # TTL applies only before dispatch. A crash or slow response after
        # claiming must not make capacity available without settlement.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(quota_reservations)")}
        claimed = ""
        if "dispatched_at" in columns:
            claimed = " OR dispatched_at IS NOT NULL"
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='pool_calls'").fetchone():
                claimed = (" OR (dispatched_at IS NOT NULL AND NOT EXISTS "
                           "(SELECT 1 FROM pool_calls WHERE reservation=quota_reservations.id))")
        pending = "dispatched_at IS NULL AND " if claimed else ""
        return conn.execute(
            "SELECT COUNT(*) FROM quota_reservations WHERE quota_identity=? AND ("
            f"(status='RESERVED' AND (({pending}(expires_at IS NULL OR expires_at>?)){claimed})) "
            "OR status='UNKNOWN_OUTCOME')", (pool, now.strftime("%Y-%m-%dT%H:%M:%SZ"))
        ).fetchone()[0]

    def _pool_open(self, conn, pool, now):
        active = self._active_count(conn, pool, now)
        if self.inventory_order:
            return available(conn, pool, self._state().get("allocations", {}).get(pool), active)
        if pool == "uno-free":
            # Low-level reservation API: never turn six aliases into six slots.
            cutoff = (now - timedelta(seconds=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
            return not active and not conn.execute(
                "SELECT 1 FROM quota_reservations WHERE quota_identity=? AND dispatched_at>=?",
                (pool, cutoff)).fetchone()
        return active < 10  # Legacy internal harness ceiling, not provider permission.

    def _check_quota(self, ranked: list, contract: TaskContract) -> list:
        """Advisory filter; reservation repeats the check under BEGIN IMMEDIATE."""
        eligible = []
        with self._transaction() as conn:
            for candidate in ranked:
                if self.resume_reservation:
                    row = conn.execute(
                        "SELECT model_id,quota_identity,status,dispatched_at,expires_at FROM quota_reservations WHERE id=?",
                        (self.resume_reservation,)).fetchone()
                    if (not row or row[0:2] != (candidate.model_id, candidate.quota_identity)
                            or row[2] != "RESERVED" or row[3] is not None
                            or not row[4] or row[4] <= datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")):
                        candidate.rejection_reasons.append("existing_attempt_not_resumable")
                        continue
                    active = max(0, self._active_count(conn, row[1], datetime.now(UTC)) - 1)
                    if self.inventory_order and not available(conn, row[1], self._state().get("allocations", {}).get(row[1]), active):
                        continue
                    eligible.append(candidate)
                    continue
                if self._pool_open(conn, candidate.quota_identity, datetime.now(UTC)):
                    eligible.append(candidate)
                else:
                    candidate.rejection_reasons.append("internal_capacity_exceeded")
                    # Completion can free width between the first admission read
                    # and the contention query. Retry scheduling if it is open now;
                    # the subsequent reservation still atomically revalidates it.
                    if self.inventory_order and self._pool_open(
                            conn, candidate.quota_identity, datetime.now(UTC)):
                        self.waitable = True
                    if self.inventory_order and (candidate.model_id != self.main_model or len(ranked) == 1):
                        pool = candidate.quota_identity
                        if (contract.constraints or {}).get("wait") and available(
                            conn, pool, self._state().get("allocations", {}).get(pool),
                            self._active_count(conn, pool, datetime.now(UTC)), window_wait=True,
                        ):
                            self.waitable = True
                        if conn.execute(
                            "SELECT 1 FROM quota_reservations q LEFT JOIN pool_calls p ON q.id=p.reservation "
                            "WHERE q.quota_identity=? AND q.status='RESERVED' AND p.finished IS NULL "
                            "AND q.expires_at>?", (pool, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
                        ).fetchone():
                            self.waitable = True
        return eligible

    def create_reservation(self, quota_identity: str, run_id: str, model_id: str,
                           estimated_requests: int = 1, ttl_seconds: int = 300,
                           idempotency_key: str | None = None) -> dict:
        """Create an atomic internal quota reservation.
        
        This is NOT a provider quota deduction. It is an internal admission control.
        
        If idempotency_key is provided:
        - If a reservation with that key exists, return it (idempotent).
        - If a reservation with that key exists with conflicting parameters, raise IntegrationError.
        - Otherwise, create a new reservation with that key.
        """
        now = datetime.now(UTC)
        expires = now + timedelta(seconds=ttl_seconds)
        reservation_id = str(uuid.uuid4())[:12]

        with self._transaction() as conn:
            # If idempotency key is provided, check for existing reservation
            if idempotency_key:
                existing = conn.execute(
                    "SELECT id, quota_identity, run_id, model_id, status "
                    "FROM quota_reservations WHERE idempotency_key=?",
                    (idempotency_key,)).fetchone()

                if existing:
                    existing_id, existing_quota, existing_run, existing_model, existing_status = existing

                    # Compare immutable reservation identity
                    # (quota_identity, run_id, model_id)
                    if existing_quota != quota_identity or existing_run != run_id or existing_model != model_id:
                        raise IdempotencyConflictError(
                            f"Idempotency key conflict: key={idempotency_key}, "
                            f"existing=({existing_quota}, {existing_run}, {existing_model}), "
                            f"requested=({quota_identity}, {run_id}, {model_id})"
                        )

                    # Return existing reservation (idempotent). No changes were
                    # made, so the context manager's COMMIT is a no-op.
                    return {
                        "reservation_id": existing_id,
                        "quota_identity": existing_quota,
                        "run_id": existing_run,
                        "model_id": existing_model,
                        "status": existing_status,
                        "idempotent": True
                    }

            if not self._pool_open(conn, quota_identity, datetime.now(UTC)):
                self.waitable = bool(self.inventory_order)
                raise PermissionError(
                    f"Internal capacity exceeded for quota identity: "
                    f"{quota_identity} (internal ceiling, NOT Provider quota)")

            # Create reservation
            if idempotency_key:
                conn.execute(
                    "INSERT INTO quota_reservations "
                    "(id, quota_identity, run_id, model_id, estimated_requests, "
                    "reserved_at, expires_at, actual_usage, accounting_confidence, status, idempotency_key) "
                    "VALUES (?,?,?,?,?,?,?,?,?,'RESERVED',?)",
                    (reservation_id, quota_identity, run_id, model_id, estimated_requests,
                     now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     expires.strftime("%Y-%m-%dT%H:%M:%SZ"), None, "UNKNOWN", idempotency_key))
            else:
                conn.execute(
                    "INSERT INTO quota_reservations "
                    "(id, quota_identity, run_id, model_id, estimated_requests, "
                    "reserved_at, expires_at, actual_usage, accounting_confidence, status) "
                    "VALUES (?,?,?,?,?,?,?,?,?,'RESERVED')",
                    (reservation_id, quota_identity, run_id, model_id, estimated_requests,
                     now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     expires.strftime("%Y-%m-%dT%H:%M:%SZ"), None, "UNKNOWN"))

        self._created.add(reservation_id)
        return {"reservation_id": reservation_id, "quota_identity": quota_identity,
                "run_id": run_id, "model_id": model_id, "status": "RESERVED",
                "idempotent": False}

    def get_reservation_by_idempotency_key(self, idempotency_key: str) -> dict | None:
        """Retrieve a reservation by its idempotency key.

        Returns the reservation dict if found, None otherwise.
        """
        conn = sqlite3.connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT id, quota_identity, run_id, model_id, status "
                "FROM quota_reservations WHERE idempotency_key=?",
                (idempotency_key,)).fetchone()
        finally:
            conn.close()

        if row:
            return {
                "reservation_id": row[0],
                "quota_identity": row[1],
                "run_id": row[2],
                "model_id": row[3],
                "status": row[4]
            }
        return None

    def dispatch_state(self, reservation_id):
        with self._transaction() as conn:
            row = conn.execute("SELECT status,dispatched_at,model_id,quota_identity FROM quota_reservations WHERE id=?",
                               (reservation_id,)).fetchone()
        return dict(zip(("status", "dispatched_at", "model_id", "quota_identity"), row)) if row else None

    def consume_reservation(self, reservation_id: str) -> dict | None:
        """Mark a reservation as consumed.
        
        Returns CONSUMED if the reservation existed and was in a valid state.
        Returns None if the reservation did not exist.
        Raises ValueError if the reservation is in an invalid state for consumption.
        """
        with self._transaction() as conn:
            row = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (reservation_id,)).fetchone()
            if row is None:
                return None  # Non-existent reservation
            if row[0] != "RESERVED":
                raise ValueError(f"Cannot consume reservation in state: {row[0]}")
            conn.execute("UPDATE quota_reservations SET status='CONSUMED' WHERE id=?", (reservation_id,))
            # Definitive consumption and pool completion are one admission-visible
            # transition. Never expose CONSUMED with an unfinished active call.
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='pool_calls'").fetchone():
                finish(conn, reservation_id, None, True)
        return {"reservation_id": reservation_id, "status": "CONSUMED"}

    def release_reservation(self, reservation_id: str) -> dict | None:
        """Release a reservation (request not started or rejected).
        
        Returns RELEASED if the reservation existed and was in a valid state.
        Returns None if the reservation did not exist.
        Raises ValueError if the reservation is in an invalid state for release.
        """
        with self._transaction() as conn:
            row = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (reservation_id,)).fetchone()
            if row is None:
                return None  # Non-existent reservation
            if row[0] != "RESERVED":
                raise ValueError(f"Cannot release reservation in state: {row[0]}")
            conn.execute("UPDATE quota_reservations SET status='RELEASED' WHERE id=?", (reservation_id,))
        return {"reservation_id": reservation_id, "status": "RELEASED"}

    def mark_unknown_outcome(self, reservation_id: str) -> dict:
        """Mark a reservation with ambiguous outcome (timeout, network failure)."""
        with self._transaction() as conn:
            updated = conn.execute("UPDATE quota_reservations SET status='UNKNOWN_OUTCOME' WHERE id=? "
                                   "AND status IN ('RESERVED', 'UNKNOWN_OUTCOME')", (reservation_id,))
            if updated.rowcount != 1:
                raise ValueError("Cannot hold missing or settled reservation")
        return {"reservation_id": reservation_id, "status": "UNKNOWN_OUTCOME"}

    def reconcile_unknown_outcome(self, reservation_id: str, final_status: str, *, evidence: str = "") -> dict | None:
        """Reconcile an UNKNOWN_OUTCOME reservation to CONSUMED or RELEASED.
        
        Requires authoritative evidence for the final status.
        Returns the reconciliation result if successful.
        Returns None if the reservation does not exist.
        Raises ValueError if the reservation is not in UNKNOWN_OUTCOME state.
        Raises ValueError if final_status is not CONSUMED or RELEASED.
        """
        if final_status not in ("CONSUMED", "RELEASED"):
            raise ValueError(f"Invalid final_status: {final_status}. Must be CONSUMED or RELEASED.")
        
        with self._transaction() as conn:
            row = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (reservation_id,)).fetchone()
            if row is None:
                return None  # Non-existent reservation
            if row[0] == final_status:
                return {"reservation_id": reservation_id, "status": final_status, "reconciled": True, "idempotent": True}
            if row[0] != "UNKNOWN_OUTCOME":
                raise ValueError(f"Cannot reconcile reservation in state: {row[0]}")
            conn.execute("UPDATE quota_reservations SET status=? WHERE id=?", (final_status, reservation_id))
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='pool_calls'").fetchone():
                call = conn.execute("SELECT finished FROM pool_calls WHERE reservation=?", (reservation_id,)).fetchone()
                if call:
                    if not isinstance(evidence, str) or not evidence.strip():
                        raise ValueError("Operator settlement evidence required")
                    conn.execute("CREATE TABLE IF NOT EXISTS settlements(reservation TEXT PRIMARY KEY, outcome TEXT, evidence TEXT)")
                    conn.execute("INSERT INTO settlements VALUES(?,?,?)", (reservation_id, final_status, evidence))
                    if final_status == "RELEASED":
                        if call[0] is not None:
                            raise ValueError("Cannot erase recorded send")
                        finish(conn, reservation_id, None, False)
                    elif call[0] is None:
                        finish(conn, reservation_id, None, True)
        return {"reservation_id": reservation_id, "status": final_status, "reconciled": True}

    def claim_dispatch(self, reservation_id: str, *, contract: TaskContract | None = None,
                       selected_candidate: dict | None = None) -> dict | None:
        """Atomically claim dispatch for a reservation (durable execution idempotency).

        Sets dispatched_at on a RESERVED reservation so that a repeated request
        (even across coordinator instances or process restarts) never re-dispatches
        an already-dispatched side effect.

        Trusted managed callers pass both the checked TaskContract and the exact
        selected entry from ScheduleDecision.candidates. The claim re-reads that
        profile and requirement proof under its write transaction and rechecks
        current eligibility before any dispatch accounting. Missing/expired or
        changed proof requires a fresh scheduling decision. Omitting both keeps
        the legacy reservation-only API; it does not qualify Task requirements.

        Returns:
            {"reservation_id", "status", "dispatched_at", "already_dispatched"}
            where already_dispatched is True if a prior caller already claimed it.

        Raises:
            ValueError: if the reservation is in a terminal state (CONSUMED,
                        RELEASED) or in UNKNOWN_OUTCOME (must be reconciled first).
            None: if the reservation does not exist.
        """
        try:
            return self._claim(reservation_id, contract=contract, selected_candidate=selected_candidate)
        except ValueError:
            if self.inventory_order:
                self.release_unclaimed(reservation_id)
            raise
        except sqlite3.Error as exc:
            if getattr(exc, "claim_not_committed", False) and self.release_unclaimed(reservation_id):
                raise sqlite3.OperationalError(f"Claim rolled back; released: {exc}") from exc
            raise sqlite3.OperationalError(f"Claim uncertain or not owned; reconcile: {exc}") from exc

    def finish_call(self, reservation_id, status, sent):
        with self._transaction() as conn:
            if not sent:
                row = conn.execute("SELECT status FROM quota_reservations WHERE id=?", (reservation_id,)).fetchone()
                # A current executor's false flag cannot erase an old ambiguous
                # or consumed call. Only definitive RELEASED no-send may unwind.
                if not row or row[0] != "RELEASED":
                    return
            finish(conn, reservation_id, status, sent)

    def release_unclaimed(self, reservation_id: str) -> bool:
        if reservation_id not in self._created:
            return False
        with self._transaction() as conn:
            return conn.execute(
                "UPDATE quota_reservations SET status='RELEASED' WHERE id=? "
                "AND status='RESERVED' AND dispatched_at IS NULL", (reservation_id,)
            ).rowcount == 1

    def _claim(self, reservation_id: str, *, contract=None, selected_candidate=None) -> dict | None:
        with self._transaction(claim=True) as conn:
            row = conn.execute(
                "SELECT status, dispatched_at, expires_at FROM quota_reservations WHERE id=?",
                (reservation_id,)
            ).fetchone()

            if row is None:
                return None

            status, dispatched_at = row[0], row[1]

            if status in ("CONSUMED", "RELEASED"):
                raise ValueError(
                    f"Cannot claim dispatch for reservation in terminal state: {status}"
                )

            if status == "UNKNOWN_OUTCOME":
                raise ValueError(
                    "Cannot claim dispatch for reservation in UNKNOWN_OUTCOME state; "
                    "reconcile first"
                )

            if status != "RESERVED":
                raise ValueError(f"Cannot claim dispatch for reservation in state: {status}")

            if dispatched_at is None and (not row[2] or row[2] <= datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")):
                raise ValueError("Expired reservation")
            if dispatched_at is not None:
                # Already claimed by a prior caller (durable idempotency).
                # No changes made; the context manager's COMMIT is a no-op.
                return {
                    "reservation_id": reservation_id,
                    "status": status,
                    "dispatched_at": dispatched_at,
                    "already_dispatched": True,
                }

            if (contract is None) != (selected_candidate is None):
                raise ValueError("Requirement claim needs checked contract and selected candidate")
            if contract is not None:
                if not isinstance(contract, TaskContract) or not isinstance(selected_candidate, dict):
                    raise ValueError("Requirement claim needs checked contract and selected candidate")
                identity = conn.execute(
                    "SELECT model_id,quota_identity FROM quota_reservations WHERE id=?",
                    (reservation_id,)).fetchone()
                keys = ("model_id", "provider", "quota_identity", "capability_group",
                        "task_class", "execution_mode", "upstream_model_id", "requirement_evidence")
                # Re-read the exact profile and proof under the claim write lock.
                # Never use the advisory schedule's cached evidence to authorize send.
                fresh = next((c for c in self._discover_candidates(contract, conn=conn)
                              if all(self._candidate_to_dict(c).get(k) == selected_candidate.get(k)
                                     for k in keys)), None)
                if (identity != (selected_candidate.get("model_id"), selected_candidate.get("quota_identity"))
                        or fresh is None
                        or not self._filter_eligible([fresh], contract, state=self._state())):
                    raise ValueError("Requirement proof or selected route/profile no longer available")

            if self.inventory_order:
                pool = conn.execute("SELECT quota_identity FROM quota_reservations WHERE id=?",
                                    (reservation_id,)).fetchone()[0]
                state = self._state()
                model = conn.execute("SELECT model_id FROM quota_reservations WHERE id=?", (reservation_id,)).fetchone()[0]
                # Native state has no intelligence overlay. It still revokes
                # identities independently of shared-pool capacity. Legacy
                # capacity-only snapshot harnesses retain their existing API.
                if self._state_provider is not None or "overlay" in state:
                    identity = conn.execute(
                        "SELECT provider,credential_identity FROM catalog WHERE model_id=?",
                        (model,)).fetchone()
                    if (not identity or identity[1] != pool
                            or state.get("bindings", {}).get(model) != pool
                            or not route_live(state, identity[0], model)):
                        raise ValueError("Route identity no longer available")
                if "overlay" in state:
                    from router.intelligence import current, denied
                    if denied(current(conn)[1], model, state["models"][model]):
                        raise ValueError("Access revoked")
                limit = state.get("allocations", {}).get(pool)
                # The reservation being claimed is already included in the
                # pending exposure count.  Exclude it before testing the
                # post-claim state, where its pool_calls row replaces it.
                active = max(0, self._active_count(conn, pool, datetime.now(UTC)) - 1)
                if not available(conn, pool, limit, active):
                    raise ValueError("Pool allocation no longer available")
                conn.execute("INSERT INTO pool_calls(reservation,pool) VALUES (?,?)", (reservation_id, pool))
            now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            if conn.execute(
                "UPDATE quota_reservations SET dispatched_at=? WHERE id=? AND status='RESERVED' AND dispatched_at IS NULL",
                (now, reservation_id)
            ).rowcount != 1:
                raise sqlite3.OperationalError("Claim not written")
            return {
                "reservation_id": reservation_id,
                "status": status,
                "dispatched_at": now,
                "already_dispatched": False,
            }

    def clear_dispatch(self, reservation_id: str) -> None:
        """Clear the dispatched_at marker (used when a dispatch is rolled back)."""
        with self._transaction() as conn:
            conn.execute(
                "UPDATE quota_reservations SET dispatched_at=NULL WHERE id=? AND status='RELEASED' AND dispatched_at IS NOT NULL",
                (reservation_id,)
            )

    def _candidate_to_dict(self, c: Candidate) -> dict:
        return {
            "model_id": c.model_id,
            "upstream_model_id": c.upstream_model_id,
            "requirement_evidence": c.requirement_evidence,
            "provider": c.provider,
            "quota_identity": c.quota_identity,
            "capability_group": c.capability_group,
            "task_class": c.task_class,
            "execution_mode": c.execution_mode,
            "quality_score": c.quality_score,
            "quality_provenance": c.quality_provenance,
            "quality_comparable": c.quality_comparable,
            "evidence_state": c.evidence_state,
            "lifecycle": c.lifecycle,
            "latency_p50_s": c.latency_p50_s,
            "token_efficiency": c.token_efficiency,
            "rpm_limit": c.rpm_limit,
            "available": c.available,
            "reserved": c.reserved,
            "disabled": c.disabled,
            "rejection_reasons": c.rejection_reasons,
        }

    def _selection_reason(self, selected: Candidate | None, contract: TaskContract,
                          ranked: list | None = None) -> str:
        if not selected:
            return "No eligible model found"
        if self.inventory_order:
            role = "final Main worker" if selected.model_id == self.main_model else "specialist"
            comparable = all(c.quality_comparable for c in ranked or [])
            rule = "comparable quality then latency then inventory" if comparable else "inventory order; no quality comparison"
            return f"{role}: {rule}; eligible in order: {[c.model_id for c in ranked or []]}"

        # Determine quality comparability
        if ranked is None:
            ranked = []
        comparable_candidates = [c for c in ranked if c.quality_comparable]
        all_comparable = len(comparable_candidates) == len(ranked) and len(ranked) > 0

        if not all_comparable:
            # Rule B: Insufficient comparable quality evidence
            if len(comparable_candidates) == 0:
                return (f"INSUFFICIENT_COMPARABLE_QUALITY_EVIDENCE: {selected.model_id} selected via deterministic "
                        "tie-break (model_id alphabetical). No quality evidence available for any candidate.")
            else:
                return (f"INSUFFICIENT_COMPARABLE_QUALITY_EVIDENCE: {selected.model_id} selected via deterministic "
                        f"tie-break (model_id alphabetical). Only {len(comparable_candidates)} of {len(ranked)} candidates have comparable quality evidence.")

        # Rule A or C: All candidates have comparable evidence
        scores = {round(c.quality_score, 10) for c in comparable_candidates}
        if len(scores) == 1:
            # Genuine quality tie
            return (f"QUALITY_TIE: {selected.model_id} selected via deterministic tie-break (model_id alphabetical). "
                    f"All candidates have comparable quality evidence with equal score {selected.quality_score:.2f}. Provenance: {selected.quality_provenance}")
        else:
            # Comparable unequal scores
            return (f"QUALITY_RANKED: {selected.model_id} selected as highest-quality candidate (score {selected.quality_score:.2f}). "
                    f"Provenance: {selected.quality_provenance}")


# ---------------------------------------------------------------------------
# Fallback Policy
# ---------------------------------------------------------------------------

FAILURE_CATEGORIES = {
    "policy_rejection": {"fallback": False, "cooldown": False, "credential_unhealthy": False},
    "model_unavailable": {"fallback": True, "cooldown": True, "credential_unhealthy": False},
    "quota_exhausted": {"fallback": True, "cooldown": True, "credential_unhealthy": False},
    "rpm_rate_limit": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
    "concurrency_saturation": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
    "auth_credential_failure": {"fallback": False, "cooldown": False, "credential_unhealthy": True},
    "network_failure": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
    "upstream_timeout": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
    "provider_server_error": {"fallback": True, "cooldown": True, "credential_unhealthy": False},
    "empty_malformed_output": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
    "output_truncation": {"fallback": False, "cooldown": False, "credential_unhealthy": False},
    "contract_incompatibility": {"fallback": False, "cooldown": False, "credential_unhealthy": False},
    "quality_validation_failure": {"fallback": True, "cooldown": False, "credential_unhealthy": False},
}


def classify_failure(error_type: str, status_code: int | None = None) -> str:
    """Classify a failure into a category.
    
    NOTE: status_code may be None for errors that occur before HTTP dispatch
    (e.g., connection reset, timeout). String-based classification for timeout
    and network errors is checked before numeric status_code comparisons.
    """
    # String-based classification first (works with status_code=None)
    if "timeout" in str(error_type).lower():
        return "upstream_timeout"
    if "network" in str(error_type).lower() or "connection" in str(error_type).lower():
        return "network_failure"
    if "empty" in str(error_type).lower() or "malformed" in str(error_type).lower():
        return "empty_malformed_output"
    
    # Status-code-based classification (requires status_code not None)
    if status_code is not None:
        if status_code == 401 or status_code == 403:
            return "auth_credential_failure"
        if status_code == 402:
            return "quota_exhausted"
        if status_code == 429:
            return "rpm_rate_limit"
        if status_code == 400:
            return "contract_incompatibility"
        if status_code >= 500:
            return "provider_server_error"
    
    return "model_unavailable"


def get_fallback_policy(failure_category: str) -> dict:
    """Get the fallback policy for a failure category."""
    return FAILURE_CATEGORIES.get(failure_category, FAILURE_CATEGORIES["model_unavailable"])