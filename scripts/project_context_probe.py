"""Provider-free fresh-process evidence for installed Hermes project-context loading.

Run from the canonical checkout: python scripts/project_context_probe.py
Uses the installed public build_context_files_prompt/list_context_file_sources APIs,
not AIAgent, CLI chat, plugins, or a model. This is startup-context evidence only;
it does NOT prove a live model reads linked files, resumes work, or accepts delivery.
Official contract: https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_MARKERS = (
    'autonomous technical lead', 'Product Owner',
    'docs/PRODUCT_DEFINITION.md', 'note.md', 'docs/PRODUCT_COMPLETION_BACKLOG.md',
    'Scheduler', 'ONE_SHOT', 'AGENTIC', 'HYBRID', 'UNKNOWN', '/advanced-router-orc',
)
REQUIRED_LINKS = (
    'docs/PRODUCT_DEFINITION.md', 'note.md', 'docs/PRODUCT_COMPLETION_BACKLOG.md',
)


def scratch_directory() -> str:
    """Use the designated Hermes scratch, not Windows' system temp directory."""
    designated = Path('E:/hermes/cache/scratch') if os.name == 'nt' else None
    if designated is not None and designated.is_dir():
        return str(designated)
    directory = os.environ.get('TMPDIR')
    if not directory:
        raise RuntimeError('Set TMPDIR to the designated OS scratch directory')
    return directory


def discover_installation(hermes_exe: str | None = None) -> dict[str, str]:
    """Resolve runtime/dependencies/Python from the selected installed CLI, never a checkout."""
    selected = hermes_exe or shutil.which('hermes.exe')
    if not selected:
        raise FileNotFoundError('Installed hermes.exe not found on PATH; supply --hermes-exe')
    executable = Path(selected).resolve(strict=True)
    # Bundled bin/hermes.exe, or the package's venv/Scripts/hermes.exe.
    payloads = (executable.parent.parent, executable.parent.parent.parent)
    for payload in payloads:
        runtime = payload / 'hermes-agent'
        dependencies = payload / 'venv/Lib/site-packages'
        config = payload / 'venv/pyvenv.cfg'
        if not (runtime / 'agent/prompt_builder.py').is_file() or not config.is_file():
            continue
        cfg = config.read_text(encoding='utf-8-sig')
        match = re.search(r'^version_info\s*=\s*(\S+)', cfg, re.MULTILINE)
        if not match:
            raise RuntimeError(f'No Python version_info in {config}')
        # The relocatable venv launcher can retain an unavailable build-machine home.
        # Use its packaged base interpreter, matched to the declared ABI instead.
        candidates = sorted((payload / 'tools').glob(f'python-{match[1]}*/python.exe'))
        if len(candidates) != 1 or not dependencies.is_dir():
            raise RuntimeError(f'Cannot uniquely resolve bundled Python/dependencies under {payload}')
        return {'hermes_exe': str(executable), 'runtime': str(runtime),
                'dependencies': str(dependencies), 'python': str(candidates[0]),
                'python_version': match[1]}
    raise RuntimeError(f'Unsupported installed Hermes layout beside {executable}')


def _deny_effects(event: str, args: tuple) -> None:
    """Fail closed before runtime import: no networking, subprocesses, or filesystem mutation."""
    if event == 'open':
        mode, flags = args[1], args[2]
        if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
        ):
            raise PermissionError('Context probe forbids filesystem writes')
    if event in {
        'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto',
        'subprocess.Popen', 'os.system', 'os.exec', 'os.spawn',
        'os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.chmod',
        'os.link', 'os.symlink', 'os.truncate', 'os.utime',
    }:
        raise PermissionError(f'Context probe forbids effect: {event}')


def _child(installation: dict[str, str], markers: list[str]) -> dict:
    # -I ignores PYTHONPATH/user-site; -B prevents installed-runtime pycache writes.
    sys.path[:0] = [installation['runtime'], installation['dependencies']]
    # Avoid tempfile's write-based directory suitability test after the guard.
    tempfile.tempdir = os.environ['HERMES_HOME']
    sys.addaudithook(_deny_effects)
    from agent import prompt_builder
    from agent.context_file_sources import list_context_file_sources

    cwd = str(Path.cwd().resolve())
    prompt = prompt_builder.build_context_files_prompt(cwd=cwd, skip_soul=True, context_length=None)
    warnings = prompt_builder.drain_truncation_warnings()
    sources = list_context_file_sources(cwd=cwd, skip_soul=True, context_length=None)
    import inspect

    trace = {}
    for function in (prompt_builder.build_context_files_prompt,
                     prompt_builder.discover_context_files,
                     prompt_builder.drain_truncation_warnings, list_context_file_sources):
        source_path = Path(inspect.getsourcefile(function))
        lines, start = inspect.getsourcelines(function)
        trace[function.__name__] = {
            'path': str(source_path), 'line_start': start, 'line_end': start + len(lines) - 1,
            'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
        }
    canonical = Path(cwd) / 'AGENTS.md'
    text = canonical.read_text(encoding='utf-8-sig').strip() if canonical.is_file() else ''
    loaded_paths = [s['path'] for s in sources if s['loaded']]
    return {
        'evidence_surface': 'INSTALLED_LOADER_FRESH_PROCESS_NO_MODEL',
        'live_session_continuity': 'NOT_EXERCISED', 'model_calls': 0,
        'pid': os.getpid(), 'parent_pid': os.getppid(), 'cwd': cwd,
        'installation': installation, 'source_trace': trace,
        'context_length': None, 'default_char_floor': prompt_builder.CONTEXT_FILE_MAX_CHARS,
        'configuration': 'empty disposable HERMES_HOME; no user/profile config or SOUL',
        'effects_policy': 'audit-denied filesystem mutations/network/subprocess after bootstrap',
        'sources': sources, 'loaded_paths': loaded_paths,
        'truncation_warnings': warnings, 'truncated': bool(warnings) or '[...truncated ' in prompt,
        'prompt_chars': len(prompt), 'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(),
        'agents_chars': len(text), 'agents_bytes': canonical.stat().st_size if text else 0,
        'agents_loaded': str(canonical) in loaded_paths,
        'agents_full_content_present': bool(text) and text in prompt,
        'markers': {marker: marker in prompt for marker in markers},
        'links': {link: {'present_in_prompt': link in prompt, 'target_exists': (Path(cwd) / link).is_file()}
                  for link in REQUIRED_LINKS},
    }


def run_probe(cwd: Path = ROOT, hermes_exe: str | None = None,
              required_markers: tuple[str, ...] = REQUIRED_MARKERS) -> dict:
    installation = discover_installation(hermes_exe)
    # Do not inherit API keys, profile overrides, hosted flags, plugins or live configuration.
    env = {key: value for key, value in os.environ.items()
           if key.upper() in {'SYSTEMROOT', 'WINDIR', 'PATH', 'PATHEXT', 'COMSPEC', 'TMP', 'TEMP', 'TMPDIR'}}
    with tempfile.TemporaryDirectory(prefix='hermes-context-probe-', dir=scratch_directory()) as scratch:
        env.update(HERMES_HOME=scratch, HOME=scratch, USERPROFILE=scratch,
                   PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
        command = [installation['python'], '-IB', str(Path(__file__).resolve()), '--_child',
                   json.dumps(installation), '--markers', json.dumps(required_markers)]
        try:
            result = subprocess.run(command, cwd=str(cwd), env=env, capture_output=True,
                                    text=True, encoding='utf-8', check=False)
        except OSError as exc:
            raise RuntimeError(f'Cannot launch installed Python {installation["python"]}: {exc}. '
                               'Use a native Windows process with package execution access; '
                               'no fallback loader or simulated context was used.') from exc
        if result.returncode:
            raise RuntimeError(f'Installed loader probe exit {result.returncode}: {result.stderr.strip()}')
        evidence = json.loads(result.stdout)
        evidence['command'] = command
        evidence['stderr'] = result.stderr
        evidence['child_exit_code'] = result.returncode
        return evidence


def continuity_checks(evidence: dict) -> dict[str, bool]:
    """Strict repository gate; missing/overriding/blocked/truncated context must fail."""
    return {
        'canonical_cwd': Path(evidence['cwd']).resolve() == ROOT,
        'agents_loaded': evidence['agents_loaded'],
        'agents_full_content_present': evidence['agents_full_content_present'],
        'not_truncated': not evidence['truncated'],
        'required_markers_present': all(evidence['markers'].values()),
        'required_links_discoverable': all(v['present_in_prompt'] and v['target_exists']
                                          for v in evidence['links'].values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hermes-exe')
    parser.add_argument('--_child', help=argparse.SUPPRESS)
    parser.add_argument('--markers', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args._child:
        evidence = _child(json.loads(args._child), json.loads(args.markers))
    else:
        evidence = run_probe(hermes_exe=args.hermes_exe)
        evidence['checks'] = continuity_checks(evidence)
        evidence['passed'] = all(evidence['checks'].values())
    print(json.dumps(evidence, ensure_ascii=True, indent=2))
    return 0 if evidence.get('passed', True) else 1


if __name__ == '__main__':
    raise SystemExit(main())
