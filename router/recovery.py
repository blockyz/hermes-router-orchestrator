"""Router-owned, opt-in bounded fallback after a definitive rejection only."""

import sqlite3
from contextlib import closing

from .scheduler import Scheduler, classify_failure, get_fallback_policy


def recovery_scheduler(db_path, policy, attempt):
    status = attempt["http_status"]
    if type(status) is not int:
        return None
    rejected_answer = (
        policy == "exhaust" and status == 200 and attempt.get("managed_receipt") is True
        and (attempt.get("execution_mode") == "ONE_SHOT" or (
            attempt.get("execution_mode") == "AGENTIC"
            and attempt.get("pre_effect_rejection") is True
        ))
        and attempt.get("acceptance_outcome") == "rejected"
        and attempt["invocation_outcome"] == "COMPLETED_SUCCESSFULLY"
    )
    if not rejected_answer and attempt["execution_outcome"] != "failed":
        return None
    category = "quality_validation_failure" if rejected_answer else classify_failure("", status)
    attempt["failure_category"] = category
    server = (
        policy == "exhaust" and status in (500, 503)
        and attempt["invocation_outcome"] == "FAILED"
        and attempt.get("managed_receipt") is True
    )
    # Default to exclusion; only an independently settled native retry may pin.
    if (
        (policy != "exhaust" and (policy != "on_rejection" or attempt["number"] != 1))
        or attempt.get("role") == "main_worker"
        or (not server and not rejected_answer and attempt["invocation_outcome"] != "REJECTED_BEFORE_START")
        or not attempt["quota_identity"]
        or not attempt["selected_model"]
    ):
        return None
    if not server and not rejected_answer and status not in (401, 402, 403, 429):
        return None
    if not get_fallback_policy(category)["fallback"]:
        return None
    scheduler = Scheduler(db_path=db_path)
    scheduler.excluded = (attempt["selected_model"], attempt["quota_identity"])
    return scheduler


def next_scheduler(db_path, policy, attempts, schedule):
    last = attempts[-1]
    scheduler = recovery_scheduler(db_path, policy, last)
    if not scheduler or not schedule or last.get("failure_category") != "provider_server_error":
        return scheduler, None
    with closing(sqlite3.connect(db_path)) as db:
        settled = db.execute(
            "SELECT 1 FROM quota_reservations q JOIN managed_sends s ON s.reservation=q.id "
            "JOIN managed_receipts r ON r.reservation=q.id WHERE q.id=? AND q.status='CONSUMED' "
            "AND q.run_id=? AND s.run=q.run_id AND s.task=? AND q.model_id=? "
            "AND q.quota_identity=? AND r.status=? AND q.dispatched_at IS NOT NULL",
            (last["reservation_id"], last["run_id"], last["task_id"], last["selected_model"],
             last["quota_identity"], last["http_status"]),
        ).fetchone()
    if not settled:
        return None, None
    delays = schedule.get(str(last["http_status"]), ())
    used = sum(a["selected_model"] == last["selected_model"] for a in attempts) - 1
    if used >= len(delays) or any("tools" in a or a.get("length_continuation") for a in attempts):
        return scheduler, None
    scheduler.excluded = None
    scheduler.pinned_route = (last["selected_model"], last["provider"], last["quota_identity"],
                              last["execution_mode"])
    return scheduler, delays[used]
