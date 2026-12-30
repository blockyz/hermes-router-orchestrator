"""Router-owned, opt-in bounded fallback after a definitive rejection only."""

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
    # No same-route retries, implicit opt-in, or guessing from error text.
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
