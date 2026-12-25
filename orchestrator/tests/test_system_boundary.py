from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from hypothesis import given
from hypothesis import strategies as st

from orchestrator.accounting import (
    AccountableTotal,
    AccountingStatus,
    AccountingValidationError,
    TokenUsage,
)


@pytest.mark.parametrize("value", [True, False, 2.5, float("nan"), "3"])
def test_non_integer_is_not_usage(value):
    with pytest.raises(AccountingValidationError):
        TokenUsage(value, AccountingStatus.ACTUAL)


def test_invalid_provenance_state():
    with pytest.raises(AccountingValidationError):
        TokenUsage(4, "invented")


@given(st.lists(st.tuples(st.sampled_from(list(AccountingStatus)), st.integers(0, 10**15))))
def test_accounting_partition(rows):
    total = AccountableTotal()
    for status, amount in rows:
        total.add(TokenUsage(amount, status))
    for status in AccountingStatus:
        items = [n for state, n in rows if state == status]
        prefix = status.value.lower()
        assert total.to_dict()[prefix + "_count"] == len(items)
        if status == AccountingStatus.UNKNOWN:
            assert total.has_unknown == bool(items)
        else:
            assert total.to_dict()[prefix + "_total"] == sum(items)


def test_approval_scope_expiry_replay_and_race(tmp_path):
    from orchestrator.approvals import ApprovalInbox

    db = tmp_path / "approvals.db"
    a = ApprovalInbox(db, "alice", "session", clock=lambda: 10)
    a.issue("r", "run", 20)
    assert ApprovalInbox(db, "alice", "other", clock=lambda: 10).redeem("r") is None
    assert ApprovalInbox(db, "bob", "session", clock=lambda: 10).redeem("r") is None
    a.issue("late", "old", 10)
    assert a.redeem("late") is None
    gate = Barrier(6)

    def redeem(_):
        client = ApprovalInbox(db, "alice", "session", clock=lambda: 11)
        gate.wait(timeout=10)
        return client.redeem("r")

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(redeem, range(6)))
    assert results.count("run") == 1 and results.count(None) == 5
    assert a.redeem("r") is None
    with pytest.raises(ValueError):
        a.issue("r", "new", 40)
