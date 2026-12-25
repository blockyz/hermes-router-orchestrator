"""Fresh install; enable with hermes plugins enable advanced-router-orc."""
import os
from pathlib import Path
from shutil import copyfile

home = Path(os.environ['HERMES_HOME']).resolve()
source = Path(__file__).resolve().parent
plugin = home / 'plugins/advanced-router-orc'
skill = home / 'skills/advanced-router-orc'
if plugin.exists() or skill.exists():
    raise SystemExit('Refusing to overwrite an existing installation')
plugin.mkdir()
for name in ('plugin.yaml', '__init__.py', 'worker.py'):
    copyfile(source / name, plugin / name)
root = source.parent
for path in [root / 'wp2a_entry_point.py', root / 'wp2a_fixture.py', *(root / 'router').glob('*.py'),
             *(root / 'orchestrator').glob('*.py')]:
    dest = plugin / 'runtime' / path.relative_to(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    copyfile(path, dest)
skill.mkdir()
copyfile(source / 'SKILL.md', skill / 'SKILL.md')
