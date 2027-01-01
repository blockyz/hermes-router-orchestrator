"""Evidence evaluator must reject tool-less, mismatched and forged delivery."""
import copy
import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('native_tool_experiment',
    Path(__file__).resolve().parents[1] / 'scripts/native_tool_experiment.py')
experiment = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(experiment)


def test_inventory_requires_exact_named_tool_evidence():
    row = experiment.tool_inventory()['models'][0]
    assert row['requirement_evidence']['tools'] == ['read_file']
    assert row['native_binding']['route'] == 'fixture'
    assert 'requirement_evidence' not in experiment.tool_inventory(proof=False)['models'][0]


def evidence():
    token, path = 'harmless-token-123', 'X:/approved.txt'
    summary = 'READ_CONFIRMED:' + token
    call = experiment.call('read_file', {'path': path}, 'approved-read')
    events = [
        {'model': 'planner', 'messages': [], 'tools': ['advanced_router_run']},
        {'model': 'worker', 'messages': [], 'tools': ['read_file'],
         'dispatch_snapshot': {'native_bridge_attempts': {'rows': [{'state': 'LAUNCH_INTENT'}]}}},
        {'model': 'worker', 'tools': ['read_file'], 'messages': [call,
            {'role': 'tool', 'tool_call_id': 'approved-read', 'content': '1|' + token}]},
        {'model': 'planner', 'messages': [{'role': 'assistant', 'tool_calls': [{
            'function': {'name': 'advanced_router_run', 'arguments':
                experiment.json.dumps(experiment.arguments(path))}}]},
            {'role': 'tool', 'content': experiment.json.dumps({'summary': summary,
             'acceptance_status': 'UNVERIFIED', 'settlement_status': 'UNKNOWN'})}]},
    ]
    ledger = {'native_bridge_attempts': {'rows': [{'state': 'SUCCEEDED',
        'native_state': 'SUCCEEDED', 'acceptance_status': 'UNVERIFIED',
        'result_hash': experiment.native.hashlib.sha256(summary.encode()).hexdigest()}]},
        'quota_reservations': {'rows': [{'status': 'UNKNOWN_OUTCOME', 'dispatched_at': 1}]},
        'route_requirement_evidence': {'rows': [{'model_id': 'worker', 'provider': 'custom',
        'upstream_model_id': 'worker', 'route': 'fixture', 'adapter': 'AGENTIC',
        'capability_group': 'ROUTINE_CODING', 'task_class': 'coding',
        'evidence': experiment.json.dumps(experiment.tool_inventory()['models'][0]['requirement_evidence'])}]}}
    return token, path, summary, events, ledger


def evaluate(events=None, stdout=None):
    token, path, summary, original, ledger = evidence()
    return experiment.evaluate({'exit_code': 0}, summary if stdout is None else stdout,
        original if events is None else events, ledger, [{'equal': True}], path, token)


def test_complete_observation_passes():
    assert all(evaluate().values())


def test_tool_less_child_cannot_pass_with_correct_final_output():
    events = evidence()[3]
    events.pop(2)
    assert not all(evaluate(events).values())


def test_wrong_path_does_not_count_as_approved_read():
    events = copy.deepcopy(evidence()[3])
    events[2]['messages'][0] = experiment.call('read_file', {'path': 'X:/wrong'}, 'approved-read')
    assert not evaluate(events)['approved_read_call_and_matching_result']


def test_wrong_tool_call_id_does_not_count_as_actual_result():
    events = evidence()[3]
    events[2]['messages'][1]['tool_call_id'] = 'different-call'
    assert not evaluate(events)['approved_read_call_and_matching_result']


def test_correct_child_report_cannot_mask_wrong_main_output():
    assert not evaluate(stdout='fabricated')['caller_output_parity']


def test_nonce_must_not_be_in_initial_child_prompt():
    events = evidence()[3]
    events[1]['messages'] = [{'role': 'user', 'content': evidence()[0]}]
    assert not evaluate(events)['nonce_absent_before_native_read']
