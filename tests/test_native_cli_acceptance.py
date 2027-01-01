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


def test_fixture_scenarios_preserve_provider_identity_and_pool_policy():
    from router.capacity import allocations

    default = cli.inventory()['models']
    review = cli.inventory(review=True)['models']
    for rows, pool in ((default, 'contained-pool'), (review, 'contained-review-pool')):
        assert rows[0]['provider'] == rows[0]['native_binding']['provider'] == 'custom'
        assert set(allocations(rows)) == {pool}
    # The harness replaces the catalog between scenarios. Distinct aliases
    # must not disguise conflicting pools for the same actual provider.
    assert allocations(default + review) == {}


def test_requirements_inventory_binds_exact_synthetic_fit_proof():
    row = cli.inventory(requirements=True)['models'][0]
    assert row['model_id'] == row['native_binding']['model'] == 'requirements-worker'
    assert row['provider'] == row['native_binding']['provider'] == 'custom'
    assert row['shared_quota_group'] == 'contained-requirements-pool'
    proof = row['requirement_evidence']
    assert proof['state'] == 'VERIFIED'
    assert proof['context_tokens'] == 65536
    assert proof['output_tokens'] == 8192
    assert proof['valid_until'] > cli.time.time()
    assert 'contained synthetic' in proof['source']
    args = cli.tool_arguments(requirements=True)
    assert args['contract'] == {'native': True, 'profile': {
        'capability': 'ROUTINE_CODING', 'task_class': 'coding',
        'required_context_tokens': 65536, 'required_output_tokens': 8192}}
    from desktop_router.native_entry import native_contract
    assert native_contract(args['contract'])
    assert 'requirement_evidence' not in json.dumps(args)
    assert 'route' not in json.dumps(args)
    missing = cli.inventory(requirements=True, proof=False)['models'][0]
    assert missing['model_id'] == missing['native_binding']['model'] == 'missing-proof-worker'
    assert 'requirement_evidence' not in missing
    assert 'requirement_evidence' not in cli.inventory()['models'][0]
    assert 'requirement_evidence' not in cli.inventory(review=True)['models'][0]


def test_requirements_evaluator_checks_profile_proof_and_no_substitution():
    ledger, events = fixture()
    events[0]['model'] = 'requirements-worker'
    ledger['route_requirement_evidence'] = {'rows': [{
        'model_id': 'requirements-worker', 'provider': 'custom',
        'upstream_model_id': 'requirements-worker', 'route': 'fixture',
        'adapter': 'AGENTIC', 'capability_group': 'ROUTINE_CODING', 'task_class': 'coding',
        'evidence': json.dumps(cli.inventory(requirements=True)['models'][0]['requirement_evidence'])}]}
    events.insert(0, {'model': 'planner', 'messages': [{'tool_calls': [{'function': {
        'name': 'advanced_router_run', 'arguments': json.dumps(cli.tool_arguments(requirements=True))}}]}]})
    assert all(cli.requirements_checks({'exit_code': 0}, cli.EXPECTED, events,
                                       ledger, [{'equal': True}]).values())
    ledger['route_requirement_evidence']['rows'][0]['route'] = 'wrong'
    assert not cli.requirements_checks({'exit_code': 0}, cli.EXPECTED, events,
        ledger, [{'equal': True}])['exact_trusted_fit_proof_projected']
    events[0]['messages'][0]['tool_calls'][0]['function']['arguments'] = '{}'
    assert not cli.requirements_checks({'exit_code': 0}, cli.EXPECTED, events,
        ledger, [{'equal': True}])['explicit_fit_profile_reached_handler']


def test_missing_fit_proof_requires_blocked_report_and_zero_effects():
    report = {'status': 'BLOCKED', 'managed_ready': False, 'acceptance': 'NOT_EVALUATED'}
    events = [{'model': 'planner', 'messages': [
        {'tool_calls': [{'function': {'name': 'advanced_router_run',
                                     'arguments': json.dumps(cli.tool_arguments(requirements=True))}}]},
        {'role': 'tool', 'content': json.dumps(report)}]}]
    assert all(cli.requirements_checks({'exit_code': 0}, json.dumps(report), events,
        {}, [{'equal': True}], missing=True).values())
    events.append({'model': None, 'path': '/api/show'})  # Native metadata, not inference.
    assert all(cli.requirements_checks({'exit_code': 0}, json.dumps(report), events,
        {}, [{'equal': True}], missing=True).values())
    events.append({'model': 'missing-proof-worker'})
    ledger = {'quota_reservations': {'rows': [{'status': 'RESERVED'}]}}
    result = cli.requirements_checks({'exit_code': 0}, cli.EXPECTED, events,
        ledger, [{'equal': True}], missing=True)
    assert not result['zero_child_sends']
    assert not result['zero_new_reservations']
    assert not result['no_success_output']


def test_blocked_objective_echo_is_not_success_delivery():
    report = {'status': 'BLOCKED', 'managed_ready': False, 'acceptance': 'NOT_EVALUATED',
              'main_handback': {'objective': 'Return ' + cli.EXPECTED}}
    events = [{'model': 'planner', 'messages': [
        {'tool_calls': [{'function': {'name': 'advanced_router_run',
            'arguments': json.dumps(cli.constraint_tool_arguments())}}]},
        {'role': 'tool', 'content': json.dumps(report)}]}]
    assert all(cli.requirements_checks({'exit_code': 0}, json.dumps(report), events,
        {}, [{'equal': True}], missing=True, constraints=True).values())
    report['summary'] = cli.EXPECTED
    events[0]['messages'][1]['content'] = json.dumps(report)
    assert not cli.requirements_checks({'exit_code': 0}, json.dumps(report), events,
        {}, [{'equal': True}], missing=True, constraints=True)['no_success_output']


def test_requirements_is_opt_in_public_harness_option():
    import subprocess
    import sys
    proc = subprocess.run([sys.executable, str(cli.ROOT / 'scripts/native_cli_acceptance.py'), '--help'],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0
    assert '--requirements' in proc.stdout


def test_natural_public_prompt_does_not_require_internal_adapter_or_contract():
    prompt = cli.public_prompt(multi=True, natural=True)
    assert prompt.startswith('/advanced-router-orc ')
    assert '--native' not in prompt
    assert 'contract' not in prompt and 'JSON' not in prompt
    assert 'two independent' in prompt
    assert '--native' in cli.public_prompt(multi=True, natural=False)


def test_simple_main_evaluator_rejects_hidden_worker_or_tool_use():
    events = [{'model': 'planner', 'messages': []}]
    before = {'native_bridge_attempts': {'rows': []}}
    assert all(cli.simple_checks({'exit_code': 0}, cli.EXPECTED, events, before, before).values())
    assert not cli.simple_checks({'exit_code': 0}, cli.EXPECTED,
        events + [{'model': 'worker'}], before, before)['main_only_inference']
    events[0]['messages'] = [{'role': 'tool', 'content': 'hidden'}]
    assert not cli.simple_checks({'exit_code': 0}, cli.EXPECTED,
        events, before, before)['no_tool_results']
    after = {'native_bridge_attempts': {'rows': [{'state': 'LAUNCH_INTENT'}]}}
    assert not cli.simple_checks({'exit_code': 0}, cli.EXPECTED,
        [], before, after)['no_new_execution_rows']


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


def test_history_controls_use_installed_package_and_exact_attempt(tmp_path):
    import subprocess
    import sys

    from desktop_router.native import NativeBinding
    from desktop_router.native_bridge import NativeExecutionBridge

    db = tmp_path / 'history.db'
    binding = NativeBinding('job', 'task', 'attempt', 'route', 'provider', 'model', 'parent')
    NativeExecutionBridge(None, db)._claim(binding)
    proc = subprocess.run([sys.executable, '-B', '-c', cli.control_script(
        Path(__file__).resolve().parents[1] / 'desktop_router', db)],
        capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result['attempt_count'] == 1
    assert all(result['checks'].values())
    assert result['history'][0]['state'] == 'UNKNOWN'
    assert result['history'][0]['recorded_state'] == 'LAUNCH_INTENT'


def test_review_inventory_is_explicit_and_separate_from_coding():
    row = cli.inventory(review=True)['models'][0]
    assert row['verified_capability'] == 'REVIEW'
    assert row['verified_task_class'] == 'review'
    assert row['model_id'] == row['native_binding']['model'] == 'review-worker'
    assert row['shared_quota_group'] != cli.inventory()['models'][0]['shared_quota_group']


def test_review_arguments_are_descriptive_not_route_authority():
    args = cli.tool_arguments(review=True)
    assert args['contract'] == {'native': True, 'profile': {
        'capability': 'REVIEW', 'task_class': 'review'}}
    assert cli.tool_arguments()['contract'] == {'native': True}
    assert 'route' not in json.dumps(args['contract'])


def test_review_evaluator_requires_profile_and_selected_child():
    ledger, events = fixture()
    events[0]['model'] = 'review-worker'
    events.insert(0, {'model': 'planner', 'messages': [{'role': 'assistant',
        'tool_calls': [{'function': {'name': 'advanced_router_run',
                                    'arguments': json.dumps(cli.tool_arguments(review=True))}}]}]})
    result = cli.review_checks({'exit_code': 0}, cli.EXPECTED, events,
                               ledger, [{'equal': True}])
    assert all(result.values())
    events[0]['messages'][0]['tool_calls'][0]['function']['arguments'] = '{}'
    assert not cli.review_checks({'exit_code': 0}, cli.EXPECTED, events,
                                 ledger, [{'equal': True}])['explicit_review_profile_reached_handler']


def test_child_must_see_committed_launch_intent():
    ledger, events = fixture()
    events[0]['dispatch_snapshot'] = {}
    assert not cli.checks({'exit_code': 0}, cli.EXPECTED, events,
                          ledger, [{'equal': True}])['committed_launch_before_child_send']

def test_gateway_readiness_waits_for_matching_home_and_running_state(tmp_path, monkeypatch):
    states = iter([{'gateway_state': 'starting'},
                   {'gateway_state': 'running', 'hermes_home': str(tmp_path / 'other')},
                   {'gateway_state': 'running', 'hermes_home': str(tmp_path)}])
    sleeps = []
    monkeypatch.setattr(cli, 'gateway_state', lambda home: next(states))
    monkeypatch.setattr(cli.time, 'sleep', sleeps.append)
    record = cli.wait_gateway(tmp_path, type('Process', (), {'poll': lambda self: None})(), timeout=5)
    assert record['gateway_state'] == 'running'
    assert len(sleeps) == 2


def test_gateway_readiness_refuses_dead_process(tmp_path):
    import pytest
    with pytest.raises(RuntimeError, match='exited'):
        cli.wait_gateway(tmp_path, type('Process', (), {'poll': lambda self: 1})(), timeout=5)


def test_gateway_readiness_timeout_never_starts_chat(tmp_path, monkeypatch):
    import pytest
    ticks = iter([0, 0, 2])
    monkeypatch.setattr(cli.time, 'monotonic', lambda: next(ticks))
    monkeypatch.setattr(cli.time, 'sleep', lambda _: None)
    with pytest.raises(RuntimeError, match='readiness'):
        cli.wait_gateway(tmp_path, type('Process', (), {'poll': lambda self: None})(), timeout=1)
