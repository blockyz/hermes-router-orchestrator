"""Managed host may discover its schema, never other capabilities."""
import json
from types import SimpleNamespace as NS

import pytest

from desktop_router import delivery


@pytest.mark.parametrize("name,args,allowed", [
    ("tool_describe", {"names": ["advanced_router_run"]}, True),
    ("tool_describe", {"names": ["terminal"]}, False),
    ("tool_describe", {"names": ["advanced_router_run", "terminal"]}, False),
    ("tool_search", {"queries": ["advanced_router_run"], "limit": 1}, True),
    ("tool_search", {"queries": ["terminal"]}, False),
    ("tool_call", {"calls": []}, False),
    ("tool_describe", {"names": ["advanced_router_run"], "other": True}, False),
])
def test_managed_schema_discovery(name, args, allowed):
    message = NS(tool_calls=[NS(function=NS(name=name, arguments=json.dumps(args)))])
    assert delivery.schema_discovery(message) is allowed


def test_native_retry_evidence(tmp_path):
    import sqlite3
    from contextlib import closing
    turn = delivery.Turn(NS(model='main'), 's', 't', tmp_path / 'router.db')
    for request, retry, outcome in [('one', 0, 'error'), ('two', 1, 'completed')]:
        event = {'api_request_id': request, 'model': 'main', 'provider': 'custom',
                 'retry_count': retry, 'request_messages': ['private payload']}

        turn.record_api('started', event)
        turn.record_api(outcome, dict(event, status_code=503) if not retry else
                        dict(event, usage={'input_tokens': 30, 'output_tokens': 2}))
    with closing(sqlite3.connect(turn.db)) as db:
        assert db.execute('SELECT outcome,retry_count,status,input_tokens,output_tokens FROM native_api '
                          'WHERE run=? ORDER BY rowid', (turn.run,)).fetchall() == [
            ('error', 0, 503, None, None), ('completed', 1, None, 30, 2)]
        assert 'private payload' not in str(list(db.iterdump()))


def test_native_telemetry_is_append_only_and_redacted(tmp_path):
    import sqlite3
    from contextlib import closing

    turn = delivery.Turn(NS(model='main'), 's', 't', tmp_path / 'router.db')
    base = {'api_request_id': 'same-native-request', 'model': 'main', 'provider': 'custom',
            'request_messages': ['private payload'], 'error_message': 'private failure'}
    for retry, outcome in [(0, 'started'), (0, 'error'), (1, 'started'), (1, 'completed')]:
        turn.record_api(outcome, dict(base, retry_count=retry))
    with closing(sqlite3.connect(turn.db)) as db:
        assert db.execute('SELECT retry_count,outcome FROM native_api_events ORDER BY id').fetchall() == [
            (0, 'started'), (0, 'error'), (1, 'started'), (1, 'completed')]
        assert 'private payload' not in str(list(db.iterdump()))
        assert 'private failure' not in str(list(db.iterdump()))


def test_nested_string_calls():
    assert delivery.nested_names({"calls": json.dumps([{"name": "advanced_router_run", "arguments": {}}])}) == ["advanced_router_run"]
    assert delivery.nested_names({"calls": [{"name": "terminal"}]}) == ["terminal"]
    assert delivery.nested_names({"calls": [], "extra": True}) == []


def test_malformed_discovery():
    message = NS(tool_calls=[NS(function=NS(name="tool_describe", arguments="{"))])
    assert delivery.schema_discovery(message) is False
