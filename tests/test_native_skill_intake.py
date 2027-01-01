"""Natural-language Skill intake must agree at Host and authorization boundaries."""
import sys
from types import SimpleNamespace

import pytest

import desktop_router as plugin
from desktop_router import delivery


@pytest.mark.parametrize('text', [
    '/advanced-router-orc Review the supplied changes and explain the risks',
    ' /advanced-router-orc Explain this result ',
])
def test_natural_objective_uses_native_host_lane(text):
    assert delivery.native_requested(text)


def test_expanded_natural_objective_uses_native_host_lane(monkeypatch):
    monkeypatch.setitem(sys.modules, 'session_rules.turns', SimpleNamespace(
        describe_skill_invocation=lambda text, separator: '/advanced-router-orc Review changes'))
    assert delivery.native_requested(
        '[IMPORTANT: The user has invoked the "advanced-router-orc" skill, ...]')


@pytest.mark.parametrize('message', [
    '/advanced-router-orc Review changes',
    '/advanced-router-orc --native Review changes',
])
def test_explicit_objective_authorizes_native_contract(monkeypatch, message):
    monkeypatch.setitem(sys.modules, 'agent', SimpleNamespace(conversation_loop=object()))
    monkeypatch.setattr(delivery, 'install', lambda _: {})
    hooks = {}
    plugin.register(SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                                    register_tool=lambda **kw: None))
    ids = {'session_id': 'parent', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message=message, **ids)
    args = {'task': 'Review changes', 'contract': {'native': True}}
    assert hooks['pre_tool_call'](plugin.TOOL, args, **ids) is None
    assert hooks['pre_tool_call'](plugin.TOOL, args, **ids)['action'] == 'block'


@pytest.mark.parametrize('message', [
    'Review changes', '/other Review changes', '/advanced-router-orchestrator Review changes',
    '/advanced-router-orc --auto Review changes',
])
def test_non_native_input_cannot_authorize_native_tool(monkeypatch, message):
    monkeypatch.setitem(sys.modules, 'agent', SimpleNamespace(conversation_loop=object()))
    monkeypatch.setattr(delivery, 'install', lambda _: {})
    hooks = {}
    plugin.register(SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                                    register_tool=lambda **kw: None))
    ids = {'session_id': 'parent', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message=message, **ids)
    args = {'task': 'Review changes', 'contract': {'native': True}}
    assert hooks['pre_tool_call'](plugin.TOOL, args, **ids)['action'] == 'block'


@pytest.mark.parametrize('text', [
    '/advanced-router-orc --auto Return OK',
    '/advanced-router-orc --allow-main --auto Return OK',
    '/advanced-router-orc --allow-main Return OK',
    '/advanced-router-orc',
])
def test_legacy_fixture_activation_is_not_reclassified(text):
    assert not delivery.native_requested(text)
