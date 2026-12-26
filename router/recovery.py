"""Router-owned, opt-in bounded fallback after a definitive rejection only."""

from .scheduler import Scheduler, classify_failure, get_fallback_policy


def recovery_scheduler(db_path, policy, attempt):
    status = attempt["http_status"]
    if type(status) is not int:
        return None
    if attempt["execution_outcome"] != "failed":
        return None
    category = classify_failure("", status)
    attempt["failure_category"] = category
    # No same-route retries, implicit opt-in, or guessing from error text.
    if (
        (policy != "exhaust" and (policy != "on_rejection" or attempt["number"] != 1))
        or attempt.get("role") == "main_worker"
        or attempt["invocation_outcome"] != "REJECTED_BEFORE_START"
        or not attempt["quota_identity"]
        or not attempt["selected_model"]
    ):
        return None
    if status not in (401, 402, 403, 429):
        return None
    if not get_fallback_policy(category)["fallback"]:
        return None
    scheduler = Scheduler(db_path=db_path)
    scheduler.excluded = (attempt["selected_model"], attempt["quota_identity"])
    return scheduler
