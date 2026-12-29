"""Acceptance provisioning must bound Host retry layers without storing secrets."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace


def test_provision_bounds_host_recovery(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / 'scripts/cli_acceptance.py'
    spec = importlib.util.spec_from_file_location('cli_provision_test', path)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    monkeypatch.setattr(cli, 'HOME', tmp_path / 'home')
    calls = []

    def command(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(cli.subprocess, 'run', command)
    cli.provision('hermes', {})
    settings = {argv[3]: argv[4] for argv in calls}
    assert settings['agent.api_max_retries'] == '1'
    assert settings['agent.auto_recovery_cycles'] == '0'
    assert settings['fallback_models'] == '[]'
    assert (cli.HOME / 'skills/model-intelligence/worker.py').read_bytes() == (
        cli.ROOT / 'skills/model-intelligence/worker.py').read_bytes()
    assert (cli.HOME / 'plugins/advanced-router-orc/project.py').is_file()
    assert (cli.HOME / 'skills/advanced-router-orc/SKILL.md').read_bytes() == (
        cli.ROOT / 'skills/advanced-router-orc/SKILL.md').read_bytes()
