"""Both distributions must carry the exact trusted, self-contained console."""

import importlib.util
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(params=["file", "cli"])
def installed_home(request, tmp_path, monkeypatch):
    home = tmp_path / "home"
    if request.param == "file":
        result = subprocess.run(
            [sys.executable, "-IB", str(ROOT / "desktop_router/install.py")],
            env=dict(os.environ, HERMES_HOME=str(home)),
            capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stderr
    else:
        spec = importlib.util.spec_from_file_location(
            "operator_cli_install", ROOT / "scripts/cli_acceptance.py"
        )
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with monkeypatch.context() as patch:
            patch.setattr(cli, "HOME", home)
            # Only the external Host config CLI is replaced; packaging is real.
            patch.setattr(
                cli.subprocess, "run",
                lambda *args, **kwargs: SimpleNamespace(returncode=0),
            )
            cli.provision("hermes", {})
    return home


def test_installed_native_modules_are_exact_source(installed_home):
    plugin = installed_home / "plugins/advanced-router-orc"
    for name in ('native.py', 'native_bridge.py', 'native_runtime.py', 'native_entry.py', 'native_inventory.py'):
        assert (plugin / name).read_bytes() == (ROOT / 'desktop_router' / name).read_bytes()


def test_installed_console_is_exact_source(installed_home):
    operator = installed_home / "plugins/advanced-router-orc/runtime/scripts/router_operator.py"
    assert operator.is_file(), "Installer omitted the trusted operator console"
    assert operator.read_bytes() == (ROOT / "scripts/router_operator.py").read_bytes()
    assert (operator.parents[1] / "router/intelligence.py").read_bytes() == (
        ROOT / "router/intelligence.py"
    ).read_bytes()


def test_installed_native_handler_bootstraps_packaged_runtime(installed_home):
    driver = textwrap.dedent('''
        import importlib.util
        import json
        import sys
        from pathlib import Path
        from types import SimpleNamespace

        home = Path(sys.argv[1])
        catalog = home / 'skills/model-routing-policy/registry.json'
        catalog.parent.mkdir(parents=True, exist_ok=True)
        catalog.write_text('{"models": []}', encoding='utf-8')
        sys.modules['hermes_constants'] = SimpleNamespace(get_hermes_home=lambda: home)
        sys.modules['approval.context'] = SimpleNamespace(current_tool_call_id=lambda: 'call')
        plugin = home / 'plugins/advanced-router-orc/__init__.py'
        spec = importlib.util.spec_from_file_location('installed_router', plugin,
            submodule_search_locations=[str(plugin.parent)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        hooks, tools = {}, {}
        module.register(SimpleNamespace(register_hook=lambda n, f: hooks.update({n:f}),
            register_tool=lambda **kw: tools.update(kw)))
        ids = dict(session_id='parent', turn_id='turn', tool_call_id='call')
        args = dict(task='work', contract={'native':True})
        hooks['pre_llm_call'](user_message='/advanced-router-orc --native work', **ids)
        assert hooks['pre_tool_call']('advanced_router_run', args, **ids) is None
        result = json.loads(tools['handler'](args, session_id='parent'))
        assert result['status'] == 'BLOCKED', result
        import router
        assert Path(router.__file__).resolve().is_relative_to(plugin.parent / 'runtime')
    ''')
    result = _isolated(installed_home, '-c', driver, installed_home)
    assert result.returncode == 0, result.stderr or result.stdout


def _isolated(home, *args, input=None):
    return subprocess.run(
        [sys.executable, "-IB", *map(str, args)],
        cwd=home,
        env=dict(os.environ, HERMES_HOME=str(home), PYTHONPATH=str(ROOT)),
        input=input, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("operation", ["approve_version", "activate_version", "rollback_to"])
def test_installed_console_refuses_piped_confirmation(installed_home, operation):
    operator = installed_home / "plugins/advanced-router-orc/runtime/scripts/router_operator.py"
    result = _isolated(
        installed_home, operator, operation, "initial",
        input=f"{operation} initial\n",
    )
    assert result.returncode != 0
    assert "Interactive operator required" in result.stderr
    assert "ModuleNotFoundError" not in result.stderr
    assert not (installed_home / "advanced-router-runtime").exists()


def test_installed_console_uses_installed_engine_for_policy_lifecycle(installed_home):
    operator = installed_home / "plugins/advanced-router-orc/runtime/scripts/router_operator.py"
    driver = textwrap.dedent('''
        import builtins
        import json
        import os
        import runpy
        import sys
        from pathlib import Path

        operator = Path(sys.argv[1])
        runtime = operator.parents[1]
        # Load the console without invoking its interactive entrypoint.
        console = runpy.run_path(str(operator), run_name="installed_console_probe")
        import router.intelligence as intelligence
        assert Path(intelligence.__file__).resolve() == runtime / "router/intelligence.py"
        assert console["query"] is intelligence.query
        query = intelligence.query
        db = Path(os.environ["HERMES_HOME"]) / "advanced-router-runtime/router.db"
        db.parent.mkdir(parents=True)
        version = query(db, {"propose_change": {"tasks": {"coding": ["model:fixture"]}}})["version"]

        class InteractiveInput:
            def isatty(self):
                return True

        sys.stdin = InteractiveInput()

        def invoke(operation, target, confirmation=None):
            sys.argv = [str(operator), operation, target]
            expected = f"{operation} {target}"
            def confirm(prompt):
                assert prompt == f"Type {expected} to confirm: "
                return expected if confirmation is None else confirmation
            builtins.input = confirm
            runpy.run_path(str(operator), run_name="__main__")

        before = db.read_bytes()
        try:
            invoke("approve_version", version, "yes")
        except SystemExit as exc:
            assert str(exc) == "Cancelled"
        else:
            raise AssertionError("Inexact confirmation was accepted")
        assert db.read_bytes() == before
        assert not query(db, {"validate_version": version})["approved"]
        try:
            invoke("activate_version", version)
        except ValueError as exc:
            assert "Operator approval or fresh proposal required" in str(exc)
        else:
            raise AssertionError("Unapproved proposal was activated")
        assert query(db, {"preferences": True})["version"] == "initial"
        invoke("approve_version", version)
        validation = query(db, {"validate_version": version})
        assert validation["approved"] and validation["activatable"]
        assert query(db, {"preferences": True})["version"] == "initial"
        invoke("activate_version", version)
        active = query(db, {"preferences": True})
        assert active["version"] == version
        assert active["preferences"]["task_priority"]["coding"] == ["model:fixture"]
        invoke("rollback_to", "initial")
        rolled_back = query(db, {"preferences": True})
        assert rolled_back["version"] == "initial"
        assert rolled_back["preferences"]["task_priority"] == {}
        print(json.dumps({"installed_engine": str(intelligence.__file__), "lifecycle": "verified"}))
    ''')
    result = _isolated(installed_home, "-c", driver, operator)
    assert result.returncode == 0, result.stdout + result.stderr
    assert '"lifecycle": "verified"' in result.stdout
