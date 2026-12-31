"""Run the public Hermes CLI against a repository-contained installation."""
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / 'data/runtime/hermes'


def host_environment():
    exe = shutil.which('hermes')
    if not exe:
        raise RuntimeError('Installed hermes CLI not found on PATH')
    payload = Path(exe).resolve().parent.parent
    source = payload / 'hermes-agent'
    deps = payload / 'venv/Lib/site-packages'
    if not source.is_dir() or not deps.is_dir():
        raise RuntimeError('Unsupported installation layout; use installed Hermes Python')
    env = os.environ.copy()
    env.update(HERMES_HOME=str(HOME), PYTHONUTF8='1',
               OPENAI_BASE_URL='http://127.0.0.1:8317/v1',
               PYTHONPATH=os.pathsep.join([str(source), str(deps)]),
               TMPDIR=str(ROOT / 'data/verification/tmp'),
               TEMP=str(ROOT / 'data/verification/tmp'), TMP=str(ROOT / 'data/verification/tmp'))
    Path(env['TMPDIR']).mkdir(parents=True, exist_ok=True)
    return exe, env


def provision(exe, env):
    HOME.mkdir(parents=True, exist_ok=True)
    for key, value in [('model.default','sealion coding'),
                       ('model.provider','custom'),
                       ('model.base_url','http://127.0.0.1:8317/v1'),
                       ('plugins.enabled','["advanced-router-orc"]'),
                       ('tools.tool_search.enabled','false'), ('fallback_models','[]'),
                       ('agent.api_max_retries','1'), ('agent.auto_recovery_cycles','0')]:
        p = subprocess.run([exe,'config','set',key,value], env=env, capture_output=True, text=True, check=False)
        if p.returncode:
            raise RuntimeError(p.stderr or p.stdout)
    plugin = HOME / 'plugins/advanced-router-orc'
    for name in ('plugin.yaml','__init__.py','worker.py','workspace.py','project.py','delivery.py',
                 'native.py','native_bridge.py','native_runtime.py','native_entry.py','native_inventory.py'):
        dest = plugin / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'desktop_router' / name,dest)
    for path in [ROOT/'wp2a_entry_point.py',ROOT/'wp2a_fixture.py',ROOT/'scripts/router_operator.py',*(ROOT/'router').glob('*.py'),*(ROOT/'orchestrator').glob('*.py')]:
        dest=plugin/'runtime'/path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path,dest)
    skill=HOME/'skills/advanced-router-orc/SKILL.md'
    skill.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'skills/advanced-router-orc/SKILL.md',skill)
    mi = HOME / 'skills/model-intelligence'
    mi.mkdir(parents=True, exist_ok=True)
    for name in ('SKILL.md', 'worker.py'):
        shutil.copyfile(ROOT / 'skills/model-intelligence' / name, mi / name)


if __name__ == '__main__':
    exe,env=host_environment()
    provision(exe,env)
    print('CLI installation ready: '+str(HOME))
