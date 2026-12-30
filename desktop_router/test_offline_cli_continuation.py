"""Regression coverage for the public CLI's test-only transport fixture."""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_guard_preserves_compound_python_statement(tmp_path):
    guard = ROOT/'scripts/offline_cli_guard.py'
    code = ('import runpy,subprocess,sys; runpy.run_path('+repr(str(guard))+')["install"]('
            +repr({'port': 1, 'log': str(tmp_path/'events.jsonl')})+'); '
            'p=subprocess.run([sys.executable,"-ISB","-c","def result():\\n    return 17\\nprint(result())"],capture_output=True,text=True); '
            'print(p.stdout,end=""); sys.exit(p.returncode)')
    result = subprocess.run([sys.executable, '-IB', '-c', code], capture_output=True, text=True, timeout=20, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout == '17\n'


def test_low_rpm_fixture_has_independent_pools():
    spec = importlib.util.spec_from_file_location('offline_scenarios_test', ROOT/'scripts/offline_cli_scenarios.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    def route(name, provider):
        return {'model_id': name, 'shared_quota_group': provider, 'capacity': {'rpm': 10}}
    low = module.rows('low-rpm-oneshot', route)
    high = module.rows('agentic', route)
    assert low[0]['capacity']['rpm'] == 1
    assert low[0]['shared_quota_group'] != high[0]['shared_quota_group']


def test_metadata_is_not_a_worker_invocation(tmp_path):
    spec = importlib.util.spec_from_file_location('offline_scenarios_metadata', ROOT/'scripts/offline_cli_scenarios.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checks = module.check('low-rpm-agentic', {'exit_code': 1}, 'MANAGED_EXECUTION_UNAVAILABLE\n',
                          [{'planner': False, 'path': '/api/show'}], {}, tmp_path)
    assert all(checks.values())

def test_explicit_skill_declares_tool_and_names_unavailable_plugin():
    skill = (ROOT/'skills/advanced-router-orc/SKILL.md').read_text(encoding='utf-8')
    _, metadata, body = skill.split('---', 2)
    assert 'metadata:\n  hermes:\n    requires_tools: [advanced_router_run]' in metadata
    assert 'Required Hermes plugin advanced-router-orc is unavailable' in body
    assert 'tool_search' in body and 'stop' in body
