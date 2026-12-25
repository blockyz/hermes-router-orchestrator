"""Opt-in product tree test using the installed Python registry, not a running Desktop."""
import json

from tools.registry import ToolRegistry

from orchestrator.approvals import ApprovalInbox
from orchestrator.host import register
from orchestrator.tests.test_product import make
from orchestrator.tests.test_runtime import _task, request, reservations
from wp2a_fixture import WP2A_MODEL_ID, WP2A_RUN_ID

pytest_plugins = ["orchestrator.tests.test_runtime"]


def test_registry_dispatch(tmp_path, isolated_db, mock_server):
    inbox = ApprovalInbox(tmp_path / "inbox.db", "principal", "session", clock=lambda: 5)
    inbox.issue("ticket", WP2A_RUN_ID, 10)
    registry = ToolRegistry()

    def resolve(key):
        if inbox.redeem(key) == WP2A_RUN_ID:
            return make(isolated_db, mock_server), request(_task("local"))
        return None

    cancel = register(registry, resolve)

    def dispatch(key):
        return json.loads(registry.dispatch("run_approved_request", {"request_id": key}))

    assert "error" in dispatch("absent") and not mock_server.request_log
    assert dispatch("ticket")["status"] == "SUCCEEDED"
    assert not cancel("ticket") and "error" in dispatch("ticket")
    assert len(mock_server.request_log) == 1
    assert reservations(isolated_db) == [(WP2A_MODEL_ID, "CONSUMED")]
