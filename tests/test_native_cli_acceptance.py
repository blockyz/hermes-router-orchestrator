"""Regression checks for the contained native public CLI evidence evaluator."""
import hashlib
import importlib.util
import json
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('native_cli_acceptance',
    Path(__file__).resolve().parents[1] / 'scripts/native_cli_acceptance.py')
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)


def fixture():
    ledger = {
        'native_bridge_attempts': {'rows': [{'state': 'SUCCEEDED', 'native_state': 'SUCCEEDED',
            'acceptance_status': 'UNVERIFIED',
            'result_hash': hashlib.sha256(cli.EXPECTED.encode()).hexdigest()}]},
        'quota_reservations': {'rows': [{'status': 'UNKNOWN_OUTCOME', 'dispatched_at': 1}]},
    }
    events = [{'model': 'worker', 'dispatch_snapshot': {
        'native_bridge_attempts': {'rows': [{'state': 'LAUNCH_INTENT'}]}}},
        {'model': 'planner', 'messages': [{'role': 'tool', 'content': json.dumps({
            'summary': cli.EXPECTED, 'acceptance_status': 'UNVERIFIED',
            'settlement_status': 'UNKNOWN'})}]}]
    return ledger, events


def test_explicit_synthetic_native_inventory():
    row = cli.inventory()['models'][0]
    assert row['verified_capability'] == 'ROUTINE_CODING'
    assert row['verified_task_class'] == 'coding'
    assert row['verified_method'] == 'AGENTIC'
    assert row['capacity']['rpm'] == 5
    assert row['native_binding']['provider'] == 'custom'
    assert row['native_binding']['model'] == 'worker'
    assert row['native_binding']['route'] == 'fixture'
    assert 'contained' in row['native_binding']['rate_evidence']


def test_success_means_delivery_not_settlement_or_acceptance():
    ledger, events = fixture()
    assert all(cli.checks({'exit_code': 0}, cli.EXPECTED + '\n', events,
                          ledger, [{'equal': True}]).values())


def test_consumed_reservation_cannot_pass_unknown_hold_assertion():
    ledger, events = fixture()
    ledger['quota_reservations']['rows'][0]['status'] = 'CONSUMED'
    assert not cli.checks({'exit_code': 0}, cli.EXPECTED, events,
                          ledger, [{'equal': True}])['unknown_reservation_held']


def test_output_alone_cannot_fake_native_delivery():
    result = cli.checks({'exit_code': 0}, cli.EXPECTED, [], {}, [{'equal': True}])
    assert result['caller_output_parity']
    assert not result['one_native_child_send']
    assert not result['one_successful_native_attempt']
    assert not result['planner_tool_and_relay']


def test_child_must_see_committed_launch_intent():
    ledger, events = fixture()
    events[0]['dispatch_snapshot'] = {}
    assert not cli.checks({'exit_code': 0}, cli.EXPECTED, events,
                          ledger, [{'equal': True}])['committed_launch_before_child_send']
