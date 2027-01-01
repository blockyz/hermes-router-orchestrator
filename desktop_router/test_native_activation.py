"""Native lane must remain reachable with the installed Host bridge active."""
import sys
from types import SimpleNamespace

from desktop_router import delivery


def test_native_activation_unwraps_skill_before_lane_selection(monkeypatch):
    monkeypatch.setitem(sys.modules, 'session_rules.turns', SimpleNamespace(
        describe_skill_invocation=lambda text, separator: '/advanced-router-orc --native repair'))
    wrapped = '[IMPORTANT: The user has invoked the "advanced-router-orc" skill, ...]'
    assert delivery.native_requested(wrapped)
    assert delivery.native_requested(' /advanced-router-orc --native repair ')
    assert delivery.native_requested('/advanced-router-orc repair --native')
    assert not delivery.native_requested('/advanced-router-orc --auto repair --native')


def test_host_native_activation_creates_checked_claim(monkeypatch):
    import desktop_router as plugin

    monkeypatch.setitem(sys.modules, 'agent', SimpleNamespace(conversation_loop=object()))
    monkeypatch.setattr(delivery, 'install', lambda _: {})
    hooks = {}
    plugin.register(SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                                    register_tool=lambda **kw: None))
    ids = {'session_id': 'parent', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message='/advanced-router-orc --native repair', **ids)
    args = {'task': 'repair', 'contract': {'native': True}}
    assert hooks['pre_tool_call']('advanced_router_run', args, **ids) is None


def test_native_contract_cannot_launch_inside_legacy_delivery_gate(monkeypatch):
    import desktop_router as plugin

    monkeypatch.setitem(sys.modules, 'agent', SimpleNamespace(conversation_loop=object()))
    turn = SimpleNamespace(bare=False, deadline=float('inf'), allow_main=False)
    monkeypatch.setattr(delivery, 'install', lambda _: {('parent', 'turn'): turn})
    hooks = {}
    plugin.register(SimpleNamespace(register_hook=lambda n, f: hooks.update({n: f}),
                                    register_tool=lambda **kw: None))
    ids = {'session_id': 'parent', 'turn_id': 'turn', 'tool_call_id': 'call'}
    hooks['pre_llm_call'](user_message='/advanced-router-orc --auto repair', **ids)
    args = {'task': 'repair', 'contract': {'native': True}}
    verdict = hooks['pre_tool_call']('advanced_router_run', args, **ids)
    assert verdict['action'] == 'block'
    assert '--native' in verdict['message']
