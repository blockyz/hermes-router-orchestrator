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


def test_nested_string_calls():
    assert delivery.nested_names({"calls": json.dumps([{"name": "advanced_router_run", "arguments": {}}])}) == ["advanced_router_run"]
    assert delivery.nested_names({"calls": [{"name": "terminal"}]}) == ["terminal"]
    assert delivery.nested_names({"calls": [], "extra": True}) == []


def test_malformed_discovery():
    message = NS(tool_calls=[NS(function=NS(name="tool_describe", arguments="{"))])
    assert delivery.schema_discovery(message) is False
