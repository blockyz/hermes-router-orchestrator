"""Host retry policy mapping, without importing or calling a provider."""
import sys
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from desktop_router import native_retry_schedule


@pytest.mark.parametrize("count", [2, 3, 5])
def test_native_retry_mapping(monkeypatch, count):
    backoff = Mock(side_effect=lambda attempt: float(attempt))
    monkeypatch.setitem(sys.modules, "agent.auxiliary_error_policy", NS(same_provider_retry=lambda verdict: True))
    monkeypatch.setitem(sys.modules, "agent.error_classifier", NS(classify_api_error=lambda *args, **kwargs: "server"))
    monkeypatch.setitem(sys.modules, "agent.retry_utils", NS(jittered_backoff=backoff))
    schedule = native_retry_schedule({"agent": {"api_max_retries": count}})
    assert schedule == {str(status): list(map(float, range(1, count))) for status in (500, 503)}
    assert [call.args[0] for call in backoff.call_args_list] == list(range(1, count)) * 2
