"""Minimal native lifecycle bridge; no per-wire enforcement attestation.

Inject ctx.subagent_lifecycle and a Scheduler-selected NativeBinding from trusted
application code, never model-supplied route arguments. The caller still owns
qualification/admission (including known RPM) and Scheduler fallback decisions.
Native Hermes owns tools, permissions, retries and lifecycle. Telemetry coverage
remains UNKNOWN; settlement requires independent application evidence. FAILED is not proof of native
retry exhaustion. This module never dispatches fallback or replays an Attempt.

Only minimal attributable lifecycle evidence is stored, not conversations,
request/output payloads or native capability-bearing handles. Unfinished intent
is exposed as UNKNOWN on restart without modifying another live owner's record.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path
from time import time
from types import MappingProxyType

from .native import NativeBinding, NativeUnknown

_IDENTITY = ("subagent_id", "provider", "model", "parent_session_id", "correlation_id",
             "version", "contract_version")


def _field(value, name):
    return value.get(name) if isinstance(value, Mapping) else getattr(value, name, None)


def _identity(handle):
    wire = handle.to_dict() if callable(getattr(handle, "to_dict", None)) else handle
    if not isinstance(wire, Mapping):
        raise NativeUnknown("Malformed native handle")
    # The public lifecycle handle has contract_version; some facades also
    # supply version. Validate the optional field when present, never require
    # a synthetic field absent from the actual native dataclass.
    result = {key: wire.get(key) for key in _IDENTITY if key != "version" or key in wire}
    for key, value in result.items():
        if key in {"version", "contract_version"}:
            valid = (type(value) is int and value >= 1) or (
                isinstance(value, str) and value.strip() and value.strip().upper() != "UNKNOWN")
        else:
            valid = isinstance(value, str) and value.strip() and value.strip().upper() != "UNKNOWN"
        if not valid:
            raise NativeUnknown("Incomplete native handle identity")
    return result


@dataclass(frozen=True)
class NativeEvidence:
    """Independent application evidence, never an attestation from model output.

    The trusted callback must consult authoritative send/effect or native retry
    records for this exact binding. source/reference identify that evidence; only
    their digest is retained. This container itself proves no public API coverage.
    """
    binding: NativeBinding
    confirmed: bool
    source: str
    reference: str


def _evidence_hash(callback, binding, result):
    if callback is None:
        return None
    try:
        evidence = callback(binding, result)
        if type(evidence) is not NativeEvidence or evidence.binding != binding or evidence.confirmed is not True:
            return None
        if any(not isinstance(v, str) or not v.strip() or v.strip().upper() == "UNKNOWN"
               for v in (evidence.source, evidence.reference)):
            return None
        return hashlib.sha256(json.dumps(
            [asdict(binding), evidence.source, evidence.reference], sort_keys=True).encode()).hexdigest()
    except Exception:  # noqa: BLE001 -- evidence failures never establish settlement/exhaustion
        return None


# Installed SubagentResult projects api_calls only (subagent_lifecycle._run).
# Bounded plugin LLM wrappers default absent token usage to zero. Neither is an
# authoritative per-direction, whole-Attempt token receipt. Do not ingest token
# claims from arbitrary result metadata, derive them from calls, or infer billing.
_USAGE_COLUMNS = {
    "input_tokens_status": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
    "output_tokens_status": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
    "input_tokens_source": "TEXT NOT NULL DEFAULT 'LEGACY_USAGE_PROVENANCE_UNAVAILABLE'",
    "output_tokens_source": "TEXT NOT NULL DEFAULT 'LEGACY_USAGE_PROVENANCE_UNAVAILABLE'",
}


_EVIDENCE_COLUMNS = {
    "settlement_status": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
    "exhaustion_status": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
    "settlement_evidence_hash": "TEXT",
    "exhaustion_evidence_hash": "TEXT",
    "task_contract_hash": "TEXT",
    "predecessor_correlation": "TEXT",
    "attempt_reason": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
}


@dataclass(frozen=True)
class BridgeOutcome:
    execution_status: str
    summary: str | None = None
    acceptance_status: str = "UNVERIFIED"
    result_hash: str | None = None
    api_calls: int | None = None
    fallback_eligible: bool = False
    telemetry_coverage: str = "UNKNOWN"
    settlement_status: str = "UNKNOWN"
    exhaustion_status: str = "UNKNOWN"
    settlement_evidence_hash: str | None = None
    exhaustion_evidence_hash: str | None = None


def read_native_history(db_path):
    """Read retained attempts without a service, initialization or write access.

    Unfinished intent is projected as UNKNOWN, not rewritten or authorized for
    replay. Missing databases/tables fail explicitly rather than creating history.
    Directional token status/source are independent of legacy usage_status:
    legacy counts and aggregate labels are preserved, but absent directional
    provenance is UNKNOWN/LEGACY_USAGE_PROVENANCE_UNAVAILABLE, never inferred.
    New attempts use NATIVE_PUBLIC_USAGE_UNAVAILABLE because the inspected public
    lifecycle projection supplies no authoritative input/output token receipt.
    """
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        records = [dict(row) for row in db.execute(
            "SELECT * FROM native_bridge_attempts ORDER BY created_at,correlation")]
    for row in records:
        row["binding"] = json.loads(row["binding"])
        row["recorded_state"] = row["state"]
        if row["state"] == "LAUNCH_INTENT":
            row["state"] = "UNKNOWN"
        row["telemetry_coverage"] = "UNKNOWN"
        # Observational wall-clock interval, not native execution/settlement proof.
        start, end = row.get("created_at"), row.get("finished_at")
        duration = None
        if all(type(v) in (int, float) and math.isfinite(v) for v in (start, end)):
            elapsed = end - start
            if math.isfinite(elapsed) and elapsed >= 0:
                duration = elapsed
        row["duration_seconds"] = duration
        for key in ("created_at", "updated_at", "finished_at"):
            value = row.get(key)
            if type(value) not in (int, float) or not math.isfinite(value):
                row[key] = None
        row["duration_status"] = "ESTIMATED" if duration is not None else "UNKNOWN"
        row["duration_source"] = ("RECORDED_WALL_CLOCK_DIFFERENCE" if duration is not None
                                  else "DURATION_UNAVAILABLE")
        for key in _EVIDENCE_COLUMNS:
            row.setdefault(key, "UNKNOWN" if key.endswith("status") or key == "attempt_reason" else None)
        for key in _USAGE_COLUMNS:
            row.setdefault(key, "UNKNOWN" if key.endswith("status")
                           else "LEGACY_USAGE_PROVENANCE_UNAVAILABLE")
    return tuple(records)


class NativeExecutionBridge:
    """One launch/wait/result via injected public service, with durable dedupe.

    run(binding, goal, context=None) returns BridgeOutcome. Exceptions or lost
    visibility after intent become UNKNOWN; storage failure before intent raises
    and performs zero launch. A duplicate Attempt raises NativeUnknown, including
    after success: payloads are deliberately not retained for response replay.

    provider_normalization is an optional trusted exact requested->returned
    provider mapping; no implicit aliases/case folding are accepted. verifier,
    if supplied by trusted application code, is called as (binding, native_result)
    only on success. Exactly True means VERIFIED, exactly False means REJECTED;
    exceptions/other values remain UNVERIFIED. Native success alone never accepts.

    Optional settlement_verifier/exhaustion_verifier are trusted application
    callbacks (binding, native_result) returning NativeEvidence. They must consult
    independently supplied authoritative records, not infer evidence from terminal
    state. Settlement covers ALL sends/effects; exhaustion covers native retry
    exhaustion separately. Missing, malformed or failed callbacks remain UNKNOWN.
    Only settled FAILED with confirmed exhaustion is fallback-review eligible;
    Scheduler still owns qualification, consent and fresh admission. Neither the
    outcome nor retained history authorizes dispatch or replay. Telemetry coverage
    is unchanged; no actual public native receipt integration is established here.
    """

    def __init__(self, service, db_path, *, provider_normalization=None, verifier=None,
                 settlement_verifier=None, exhaustion_verifier=None):
        self.service = service
        self.db_path = str(db_path)
        aliases = dict(provider_normalization or {})
        if any(not isinstance(v, str) or not v.strip() or v.strip().upper() == "UNKNOWN"
               for pair in aliases.items() for v in pair):
            raise ValueError("Normalization requires explicit provider identities")
        if verifier is not None and not callable(verifier):
            raise TypeError("Verifier must be trusted callable")
        for callback in (settlement_verifier, exhaustion_verifier):
            if callback is not None and not callable(callback):
                raise TypeError("Evidence verifier must be trusted callable")
        self.settlement_verifier = settlement_verifier
        self.exhaustion_verifier = exhaustion_verifier
        self.provider_normalization = MappingProxyType(aliases)
        self.verifier = verifier
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS native_bridge_attempts ("
                       "correlation TEXT PRIMARY KEY, binding TEXT NOT NULL, state TEXT NOT NULL, "
                       "created_at REAL NOT NULL, updated_at REAL NOT NULL, finished_at REAL, "
                       "native_state TEXT, result_hash TEXT, api_calls INTEGER, "
                       "input_tokens INTEGER, output_tokens INTEGER, "
                       "usage_status TEXT NOT NULL DEFAULT 'UNKNOWN', "
                       "acceptance_status TEXT NOT NULL DEFAULT 'UNVERIFIED')")
            # Additive migration under one write lock: concurrent constructors
            # cannot both observe and add the same absent legacy column.
            db.execute("BEGIN IMMEDIATE")
            columns = {row[1] for row in db.execute("PRAGMA table_info(native_bridge_attempts)")}
            for name, declaration in (_EVIDENCE_COLUMNS | _USAGE_COLUMNS).items():
                if name not in columns:
                    db.execute(f"ALTER TABLE native_bridge_attempts ADD COLUMN {name} {declaration}")

    def _claim(self, binding, task_contract_hash=None, predecessor_correlation=None,
               attempt_reason="INITIAL"):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            try:
                db.execute("BEGIN IMMEDIATE")
                if predecessor_correlation is not None:
                    previous = db.execute(
                        "SELECT binding,task_contract_hash,state,acceptance_status,"
                        "settlement_status,exhaustion_status FROM native_bridge_attempts "
                        "WHERE correlation=?", (predecessor_correlation,)).fetchone()
                    if previous is None:
                        raise NativeUnknown("Fallback predecessor unavailable")
                    identity = json.loads(previous[0])
                    if (any(identity.get(key) != getattr(binding, key)
                            for key in ("job", "task", "parent", "mode"))
                            or task_contract_hash is None or previous[1] != task_contract_hash
                            or previous[4] != "SETTLED"
                            or not ((attempt_reason == "CONTENT_REJECTED"
                                     and previous[2:4] == ("SUCCEEDED", "REJECTED"))
                                    or (attempt_reason == "NATIVE_EXHAUSTED"
                                        and previous[2] == "FAILED" and previous[5] == "CONFIRMED"))):
                        raise NativeUnknown("Fallback predecessor evidence mismatch")
                now = time()
                db.execute("INSERT INTO native_bridge_attempts "
                           "(correlation,binding,state,created_at,updated_at,task_contract_hash, "
                           "input_tokens_source,output_tokens_source,predecessor_correlation,attempt_reason) "
                           "VALUES(?,?,?,?,?,?,?,?,?,?)",
                           (binding.correlation, json.dumps(asdict(binding)), "LAUNCH_INTENT", now, now,
                            task_contract_hash, "NATIVE_PUBLIC_USAGE_UNAVAILABLE",
                            "NATIVE_PUBLIC_USAGE_UNAVAILABLE", predecessor_correlation, attempt_reason))
            except sqlite3.IntegrityError as exc:
                raise NativeUnknown("Attempt already retained; reconcile without replay") from exc

    def _finish(self, binding, outcome, native_state=None):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            now = time()
            cursor = db.execute("UPDATE native_bridge_attempts SET state=?, updated_at=?, "
                                "finished_at=?, native_state=?, result_hash=?, api_calls=?, "
                                "acceptance_status=?, settlement_status=?, exhaustion_status=?, "
                                "settlement_evidence_hash=?, exhaustion_evidence_hash=? "
                                "WHERE correlation=? AND state='LAUNCH_INTENT'",
                                (outcome.execution_status, now, now, native_state,
                                 outcome.result_hash, outcome.api_calls, outcome.acceptance_status,
                                 outcome.settlement_status, outcome.exhaustion_status,
                                 outcome.settlement_evidence_hash, outcome.exhaustion_evidence_hash,
                                 binding.correlation))
            if cursor.rowcount != 1:
                raise NativeUnknown("Durable intent missing or already finalized")

    def history(self):
        """Read-only evidence, not execution/admission/fallback permission."""
        return read_native_history(self.db_path)

    def run(self, binding: NativeBinding, goal: str, *, context=None, task_contract_hash=None,
            predecessor_correlation=None, attempt_reason="INITIAL"):
        if not isinstance(binding, NativeBinding):
            raise TypeError("Trusted selected NativeBinding required")
        if task_contract_hash is not None and (
                not isinstance(task_contract_hash, str) or len(task_contract_hash) != 64
                or any(c not in '0123456789abcdef' for c in task_contract_hash)):
            raise ValueError("Task contract fingerprint must be SHA256")
        # Commit and close before the first possible native effect. This unique
        # intent also arbitrates separate bridge instances/processes atomically.
        if ((predecessor_correlation is None and attempt_reason != "INITIAL")
                or (predecessor_correlation is not None and (
                    not isinstance(predecessor_correlation, str) or not predecessor_correlation
                    or attempt_reason not in {"CONTENT_REJECTED", "NATIVE_EXHAUSTED"}))):
            raise ValueError("Explicit fallback predecessor and reason required")
        self._claim(binding, task_contract_hash, predecessor_correlation, attempt_reason)
        native_state = None
        try:
            request = {"goal": goal, "context": context, "role": "leaf",
                       "provider": binding.provider, "model": binding.model,
                       "parent_session_id": binding.parent, "correlation_id": binding.correlation,
                       "metadata": {"router": asdict(binding)}}
            handle = self.service.launch(request)
            identity = _identity(handle)
            expected = {"provider": self.provider_normalization.get(binding.provider, binding.provider),
                        "model": binding.model, "parent_session_id": binding.parent,
                        "correlation_id": binding.correlation}
            if any(identity[key] != value for key, value in expected.items()):
                raise NativeUnknown("Native selected identity mismatch")
            self.service.wait(handle)
            if _identity(handle) != identity:
                raise NativeUnknown("Native launch handle mutated")
            result = self.service.result(handle)
            if _identity(_field(result, "handle")) != identity:
                raise NativeUnknown("Native result identity mismatch")
            state = _field(result, "terminal_state")
            state = getattr(state, "value", state)
            native_state = state if state in {"SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"} else None
            status = state if _field(result, "ready") is True and state in {"SUCCEEDED", "FAILED"} else "UNKNOWN"
            summary = _field(result, "summary") if status != "UNKNOWN" else None
            if summary is not None and not isinstance(summary, str):
                raise NativeUnknown("Malformed native summary")
            # Hash only; never retain output or arbitrary result metadata in DB.
            digest = hashlib.sha256(summary.encode()).hexdigest() if summary is not None else None
            usage = _field(result, "usage_metadata")
            calls = _field(usage, "api_calls")
            calls = calls if type(calls) is int and 0 <= calls <= 2**63 - 1 else None
            acceptance = "UNVERIFIED"
            if status == "SUCCEEDED" and self.verifier is not None:
                try:
                    verified = self.verifier(binding, result)
                    if verified is True:
                        acceptance = "VERIFIED"
                    elif verified is False:
                        acceptance = "REJECTED"
                except Exception:  # noqa: BLE001 -- verifier failure cannot imply acceptance
                    acceptance = "UNVERIFIED"
            settlement_hash = exhaustion_hash = None
            if native_state is not None and _field(result, "ready") is True:
                settlement_hash = _evidence_hash(self.settlement_verifier, binding, result)
                if settlement_hash is not None and status == "FAILED":
                    exhaustion_hash = _evidence_hash(self.exhaustion_verifier, binding, result)
            outcome = BridgeOutcome(
                status, summary, acceptance, digest, calls,
                fallback_eligible=exhaustion_hash is not None,
                settlement_status="SETTLED" if settlement_hash else "UNKNOWN",
                exhaustion_status="CONFIRMED" if exhaustion_hash else "UNKNOWN",
                settlement_evidence_hash=settlement_hash, exhaustion_evidence_hash=exhaustion_hash)
            self._finish(binding, outcome, native_state)
            return outcome
        except BaseException:  # noqa: BLE001 -- interruption after launch is UNKNOWN, never replay
            # Launch may have created a child before raising; never retry. If
            # persistence itself failed, original committed intent still fences
            # restart. Do not persist exception text (may contain user secrets).
            unknown = BridgeOutcome("UNKNOWN")
            try:
                self._finish(binding, unknown, native_state)
            except (sqlite3.Error, NativeUnknown):
                return unknown  # committed intent remains the durable no-replay fence
            return unknown


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Read-only native attempt history; never dispatches")
    parser.add_argument("--history", required=True, metavar="DATABASE")
    arguments = parser.parse_args()
    attempts = read_native_history(arguments.history)
    print(json.dumps({"attempt_count": len(attempts), "attempts": attempts}, ensure_ascii=True))
