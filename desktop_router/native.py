"""Opt-in native child adapter; deliberately not registered with the Worker.

Only trusted integration code may supply ``NativeIntegration``. Its installer must
establish fail-closed admission/settlement at *every physical send*, bind the
exact configured native provider/model/route before launch, and leave native
same-route retries enabled while preventing unqualified native route fallback.
Outer LLM middleware/observer hooks alone do NOT meet this contract. No such
supported integration has yet been verified in the installed Hermes build.

The installer returns a context manager whose lifetime spans the child, not just
launch(). ``exhausted`` must consult durable send/effect settlement and native
exhaustion evidence; a FAILED child alone is insufficient. A True result only
permits the caller to ask Scheduler for qualified fallback; it does not dispatch.
The injected object is executable application authority, never planner JSON.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Callable
from contextlib import AbstractContextManager, closing
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import RLock
from time import time
from typing import Any


class NativeUnavailable(RuntimeError):
    """Required supported integration is absent or unverified."""


class NativeUnknown(RuntimeError):
    """Possible native execution: reconcile, never relaunch this Attempt."""


@dataclass(frozen=True)
class NativeBinding:
    job: str
    task: str
    attempt: str
    route: str
    provider: str
    model: str
    parent: str
    mode: str = "AGENTIC"

    def __post_init__(self):
        if any(not isinstance(v, str) or not v.strip() or v.strip().upper() == "UNKNOWN"
               for v in asdict(self).values()):
            raise ValueError("Native binding requires exact attributable identities")

    @property
    def correlation(self):
        identity = [self.job, self.task, self.attempt]
        return "router-native-" + hashlib.sha256(json.dumps(identity).encode()).hexdigest()


@dataclass(frozen=True)
class NativeCoverage:
    """Trusted integration attestation, not a planner-set enable switch.

    Evidence must cover hidden transport reconnects/reissues/cache warming,
    UNKNOWN no-replay, native retries and Scheduler-only route fallback. Modes
    must be individually verified; lifecycle availability does not prove ONE_SHOT.
    """
    evidence: str
    physical_send_boundary: str
    fallback_ownership: str
    modes: frozenset[str]


@dataclass(frozen=True)
class NativeIntegration:
    """Application-injected bridge to supported transport enforcement.

    verify(service, binding) revalidates installed build/route correlation and
    returns its reviewed coverage. install(service, binding) arms the physical
    boundary *before launch*, keyed by parent+correlation, and keeps it armed
    until exit. Its guard.bind_handle(handle) atomically adds the native child
    identity without opening a send-before-bind window. guard.exhausted(result)
    returns True only for definitive exhausted, fully settled failure.
    guard.settlement_complete(result) must independently prove every send/effect
    settled before ANY terminal child releases enforcement, including success,
    cancellation and interruption. These
    callbacks must delegate existing Scheduler/Resource Coordination/ledger
    APIs, never implement a retry loop or grant planner authority.
    """
    verify: Callable[[Any, NativeBinding], NativeCoverage]
    install: Callable[[Any, NativeBinding], AbstractContextManager]


@dataclass(frozen=True)
class NativeOutcome:
    result: Any
    fallback_eligible: bool = False
    settlement_status: str = "UNKNOWN"
    acceptance_ready: bool = False


@dataclass(frozen=True)
class NativeSnapshot:
    """Descriptive evidence only: never a dispatch or fallback permission."""
    binding: NativeBinding
    state: str
    native_state: str | None = None
    settlement_status: str = "UNKNOWN"
    exhaustion_status: str = "UNKNOWN"
    acceptance_ready: bool = False
    fallback_review_eligible: bool = False
    failure_classification: str | None = None
    created_at: float | None = None
    updated_at: float | None = None
    finished_at: float | None = None
    duration_seconds: float | None = None
    recorded_state: str | None = None
    lifecycle_visibility: str = "UNAVAILABLE_TO_THIS_INSTANCE"


def _field(value, key):
    return value.get(key) if isinstance(value, dict) else getattr(value, key, None)


def _state(value):
    return getattr(value, "value", value)


class NativeLifecycleAdapter:
    """Uses only the public ctx.subagent_lifecycle API and a private SQLite fence.

    This fence is lifecycle history, NOT a replacement for the integration's
    per-wire admission ledger. No request type, tools, cwd, token, iteration or
    deadline policy is imposed here. Public native API restrictions propagate.
    After restart all unfinished Attempts stay UNKNOWN; process-local handles
    cannot recover dispatch permission. Use a fresh Scheduler-authorized Attempt
    only after independent reconciliation. Keep this database path durable.
    """

    def __init__(self, service, db_path, integration=None):
        self.service = service
        self.db_path = str(db_path)
        self.integration = integration
        self._active = {}
        self._identities = {}
        self._quarantined = []  # retain armed scopes across ambiguous launch errors
        self._lock = RLock()
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS native_lifecycle_attempts ("
                       "correlation TEXT PRIMARY KEY, binding TEXT NOT NULL, "
                       "state TEXT NOT NULL, handle TEXT)")

            # Atomic, idempotent migration also serializes concurrent constructors.
            db.execute("BEGIN IMMEDIATE")
            columns = {row[1] for row in db.execute("PRAGMA table_info(native_lifecycle_attempts)")}
            if "snapshot" not in columns:
                db.execute("ALTER TABLE native_lifecycle_attempts ADD COLUMN snapshot TEXT NOT NULL DEFAULT '{}'")

    def history(self):
        """Read-only minimal snapshots, without handles, payloads or authority.

        Legacy rows retain UNKNOWN settlement and no inferred acceptance.
        Unfinished records without a local handle are descriptively UNKNOWN;
        the retained state is not rewritten because another owner may be live.
        """
        uri = Path(self.db_path).resolve().as_uri() + "?mode=ro"
        with self._lock:
            with closing(sqlite3.connect(uri, uri=True)) as db:
                rows = db.execute("SELECT binding,state,snapshot FROM native_lifecycle_attempts "
                                  "ORDER BY correlation").fetchall()
            snapshots = []
            for raw_binding, state, raw_snapshot in rows:
                binding = NativeBinding(**json.loads(raw_binding))
                evidence = json.loads(raw_snapshot)
                local = binding.correlation in self._active
                unavailable = not local and state in {"LAUNCH_INTENT", "RUNNING", "FINALIZING"}
                if unavailable:
                    evidence.update(settlement_status="UNKNOWN", acceptance_ready=False,
                                    fallback_review_eligible=False)
                snapshots.append(NativeSnapshot(
                    binding, "UNKNOWN" if unavailable else state, **evidence,
                    recorded_state=state,
                    lifecycle_visibility="LOCAL_HANDLE" if local else "UNAVAILABLE_TO_THIS_INSTANCE"))
            return tuple(snapshots)

    def _update(self, correlation, state, handle=None, **evidence):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT snapshot FROM native_lifecycle_attempts WHERE correlation=?",
                             (correlation,)).fetchone()
            if row is None:
                raise NativeUnknown("Durable native Attempt fence missing")
            snapshot = json.loads(row[0])
            snapshot.update(evidence, updated_at=time())
            if evidence.get("finished_at") is not None and snapshot.get("created_at") is not None:
                snapshot["duration_seconds"] = evidence["finished_at"] - snapshot["created_at"]
            # Handles can contain capabilities; retain only attributable identity.
            safe_handle = None if handle is None else {key: _field(handle, key) for key in
                ("subagent_id", "provider", "model", "parent_session_id", "correlation_id",
                 "version", "contract_version")}
            cursor = db.execute("UPDATE native_lifecycle_attempts SET state=?, "
                                "handle=COALESCE(?,handle), snapshot=? WHERE correlation=?",
                                (state, json.dumps(safe_handle) if safe_handle is not None else None,
                                 json.dumps(snapshot), correlation))
            if cursor.rowcount != 1:
                raise NativeUnknown("Durable native Attempt fence missing")

    def launch(self, binding: NativeBinding, goal: str, *, context=None):
        with self._lock:
            if not isinstance(self.integration, NativeIntegration):
                raise NativeUnavailable("Verified per-wire admission and native fallback ownership "
                                        "integration unavailable; no native child launched")
            coverage = self.integration.verify(self.service, binding)
            if (not isinstance(coverage, NativeCoverage) or not coverage.evidence.strip()
                    or not coverage.physical_send_boundary.strip()
                    or coverage.fallback_ownership != "SCHEDULER_AFTER_NATIVE_EXHAUSTION"
                    or binding.mode not in coverage.modes):
                raise NativeUnavailable("Unverified per-wire admission/fallback ownership or execution mode")
            # Mapping requests are explicitly supported by the public facade,
            # including plugin-host wire services. No private native imports.
            request = {"goal": goal, "context": context, "role": "leaf", "model": binding.model,
                       "provider": binding.provider, "parent_session_id": binding.parent,
                       "correlation_id": binding.correlation,
                       "metadata": {"router": asdict(binding)}}
            with closing(sqlite3.connect(self.db_path)) as db, db:
                try:
                    db.execute("INSERT INTO native_lifecycle_attempts "
                               "(correlation,binding,state,snapshot) VALUES(?,?,?,?)",
                               (binding.correlation, json.dumps(asdict(binding)), "LAUNCH_INTENT",
                                json.dumps({"created_at": time(), "updated_at": time()})))
                except sqlite3.IntegrityError as exc:
                    raise NativeUnknown("Attempt already recorded; no relaunch, reconcile retained evidence") from exc
            scope = None
            try:
                scope = self.integration.install(self.service, binding)
                guard = scope.__enter__()
                if not all(callable(getattr(guard, name, None)) for name in
                           ("bind_handle", "exhausted", "settlement_complete")):
                    raise NativeUnavailable("Integration lacks child binding or definitive send/effect settlement")
                handle = self.service.launch(request)
                self._validate_handle(binding, handle)
                guard.bind_handle(handle)
                wire_handle = handle.to_dict() if hasattr(handle, "to_dict") else dict(handle)
                self._update(binding.correlation, "RUNNING", wire_handle)
                self._identities[binding.correlation] = json.loads(json.dumps(wire_handle))
                self._active[binding.correlation] = (binding, handle, scope, guard)
                return handle
            except BaseException:
                # Even a launch exception can follow child creation. No retry.
                # Keep enforcement armed: launch may have created a child before
                # throwing. Only trusted reconciliation may release quarantine.
                # Integration must additionally persist UNKNOWN fences across exit.
                if scope is not None:
                    self._quarantined.append(scope)
                self._update(binding.correlation, "UNKNOWN")
                raise

    @staticmethod
    def _validate_handle(binding, handle):
        child = _field(handle, "subagent_id")
        if not isinstance(child, str) or not child.strip() or child.strip().upper() == "UNKNOWN":
            raise NativeUnknown("Native child identity missing; possible child execution")
        expected = {"provider": binding.provider, "model": binding.model,
                    "parent_session_id": binding.parent, "correlation_id": binding.correlation}
        if any(_field(handle, key) != val for key, val in expected.items()):
            raise NativeUnknown("Native provider/model/parent/correlation mismatch; possible child execution")

    def _entry(self, binding):
        entry = self._active.get(binding.correlation)
        if entry is None or entry[0] != binding:
            raise NativeUnknown("Native handle unavailable after restart or completion; no relaunch")
        return entry

    def wait(self, binding):
        """No outer deadline; native lifecycle/user settings own timing."""
        with self._lock:
            _, handle, _, _ = self._entry(binding)
        try:
            return self.service.wait(handle)
        except BaseException as exc:
            with self._lock:
                # A concurrent result() may already have finalized safely.
                if binding.correlation in self._active:
                    self._update(binding.correlation, "UNKNOWN")
            raise NativeUnknown("Native wait visibility unavailable; reconcile without replay") from exc

    def result(self, binding):
        with self._lock:
            _, handle, scope, guard = self._entry(binding)
            try:
                result = self.service.result(handle)
                result_handle = _field(result, "handle")
                wire = result_handle.to_dict() if hasattr(result_handle, "to_dict") else dict(result_handle or {})
            except BaseException as exc:
                self._update(binding.correlation, "UNKNOWN")
                raise NativeUnknown("Native result visibility unavailable; reconcile without replay") from exc
            if wire != self._identities[binding.correlation]:
                self._update(binding.correlation, "UNKNOWN")
                raise NativeUnknown("Native result handle identity mismatch")
            state = _state(_field(result, "terminal_state"))
            if _field(result, "ready") is not True:
                return NativeOutcome(result)
            native_state = state if state in {"SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"} else "UNKNOWN"
            failure = _state(_field(result, "error_classification"))
            failure = failure if isinstance(failure, str) and failure and len(failure) <= 80 and all(
                c.isalnum() or c in "_-.:" for c in failure) else None
            self._update(binding.correlation, "RUNNING", native_state=native_state,
                         failure_classification=failure)
            try:
                settled = state in {"SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"} and (
                    guard.settlement_complete(result) is True)
                eligible = settled and state == "FAILED" and guard.exhausted(result) is True
            except BaseException as exc:
                self._update(binding.correlation, "UNKNOWN")
                raise NativeUnknown("Native settlement/exhaustion evidence unavailable") from exc
            if not settled:
                # Child termination does not establish wire/effect settlement.
                self._update(binding.correlation, "UNKNOWN")
                return NativeOutcome(result)
            # Fence teardown before invoking application code. Never repeat exit.
            self._update(binding.correlation, "FINALIZING", settlement_status="COMPLETE",
                         exhaustion_status="CONFIRMED" if eligible else "UNCONFIRMED")
            del self._active[binding.correlation]
            try:
                scope.__exit__(None, None, None)
                self._update(binding.correlation, state, acceptance_ready=state == "SUCCEEDED",
                             fallback_review_eligible=eligible, finished_at=time())
            except BaseException as exc:
                self._quarantined.append(scope)
                self._update(binding.correlation, "UNKNOWN", settlement_status="UNKNOWN",
                             acceptance_ready=False, fallback_review_eligible=False)
                raise NativeUnknown("Native finalization uncertain; reconcile without replay") from exc
            return NativeOutcome(result, eligible, "COMPLETE", state == "SUCCEEDED")

    def cancel(self, binding, *, reason):
        """Cooperative cancellation is not settlement or replay permission."""
        with self._lock:
            _, handle, _, _ = self._entry(binding)
        return self.service.cancel(handle, reason=reason)

    def run(self, binding, goal, *, context=None):
        self.launch(binding, goal, context=context)
        self.wait(binding)
        return self.result(binding)