import json
import sqlite3
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

from desktop_router.test_managed import child, reply
from desktop_router.test_managed import job as job  # noqa: PLC0414 - pytest fixture re-export
from desktop_router.worker import execute
from router import registry
from router.scheduler import Scheduler


def test_mixed_cohort(monkeypatch, tmp_path):
    candidates = [
        SimpleNamespace(
            model_id=m,
            execution_mode="ONE_SHOT",
            capability_group="text",
            quality_comparable=False,
            latency_p50_s=None,
        )
        for m in "abcde"
    ]
    scheduler = Scheduler(str(tmp_path / "db"))
    scheduler.inventory_order = tuple("abcde")
    evaluations = {
        m: {
            "method": "ONE_SHOT",
            "capability": "text",
            "source": "controlled",
            "valid_until": int(time.time()) + 90,
            "score": n,
            "cohort": c,
        }
        for m, n, c in [("a", 10, "x"), ("c", 90, "x"), ("d", 20, "y"), ("e", 50, "y")]
    }
    monkeypatch.setattr(
        "router.scheduler.snapshot", lambda: {"evaluations": evaluations}
    )
    assert [c.model_id for c in scheduler._rank_by_quality(candidates, None)] == list(
        "cbaed"
    )
    assert not candidates[1].quality_comparable


def test_s39_final_receipt(job, tmp_path):
    _, rows, wire = job
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))

    def invoke():
        return execute(
            {"task": "bounded", "contract": {"tasks": [child()]}},
            tmp_path,
            catalog,
            tmp_path / "config.yaml",
            {r["model_id"] for r in rows},
            wire,
            origin="session:turn",
        )

    def refuse(*args):
        with closing(sqlite3.connect(registry.ROUTER_DB)) as db, db:
            db.execute(
                "CREATE TRIGGER fail BEFORE UPDATE OF report ON host_runs BEGIN SELECT RAISE(ABORT,'controlled'); END"
            )
        return reply()

    wire.post.side_effect = refuse
    result = invoke()
    assert result["parent_accepted"] and result["persistence"] == "INCOMPLETE"
    assert result["dimensions"]["acceptance"] == "ACCEPTED"
    assert invoke()["status"] == "UNKNOWN" and wire.post.call_count == 1


def test_s42_unknown_usage(job):
    result = job[0](child())
    assert result["dimensions"]["acceptance"] == "ACCEPTED"
    assert result["dimensions"]["accounting"] == "INCOMPLETE"
    assert result["counts"]["model_invocations"] == 1
    assert result["counts"]["upstream_attempts"] is None


@pytest.mark.parametrize(
    "field", ["daily_token_quota", "monthly_token_quota", "tokens_per_minute"]
)
def test_s43_token_ceiling(job, field):
    run, rows, wire = job
    for row in rows:
        row["capacity"][field] = 1
    assert run(child())["status"] == "BLOCKED"
    wire.post.assert_not_called()
