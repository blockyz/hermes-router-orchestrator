"""Trusted project manifest; staged checks are explicitly authorized local code.

Staging is not an OS sandbox. Never approve untrusted tests or generated code
without an external sandbox. The model cannot supply roots or command lines.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, TemporaryFile

from orchestrator.agentic import unique

if __package__:
    from . import workspace as _workspace
else:
    import workspace as _standalone_workspace

    _workspace = _standalone_workspace

check_path = _workspace.check_path
require = _workspace.require


class Project:
    iterative = True
    checked = None

    def __init__(self, spec, run):
        require(isinstance(spec, dict) and set(spec) == {'project'})
        home = Path(os.environ['HERMES_HOME']).resolve()
        self.manifest = home / 'router-projects.json'
        self.policy_bytes = self.manifest.read_bytes()
        policy = json.loads(self.policy_bytes, object_pairs_hook=unique)[spec['project']]
        require(policy.get('execute_generated_code') is True)
        self.max_output_tokens = policy.get('max_output_tokens', 1024)
        require(type(self.max_output_tokens) is int and 1 <= self.max_output_tokens <= 8192)
        self.root = Path(policy['root'])
        require(self.root.is_absolute())
        check_path(self.root, True)
        self.spec, self.run = spec, run
        self.allowed = policy['allowed']
        self.inputs = policy.get('inputs', [])
        require(isinstance(self.allowed, list) and 1 <= len(self.allowed) <= 32)
        require(isinstance(self.inputs, list) and len(self.inputs) <= 128)
        names = self.allowed + self.inputs
        require(len(names) == len(set(names)))
        for name in names:
            require(isinstance(name, str) and '\\' not in name and ':' not in name)
            p = PurePosixPath(name)
            require(not p.is_absolute() and '..' not in p.parts and '.' not in p.parts)
            require(p.as_posix() == name and all(not x.startswith('.') for x in p.parts))
        self.checks = policy['checks']
        require(isinstance(self.checks, list) and 1 <= len(self.checks) <= 8)
        for command in self.checks:
            require(isinstance(command, list) and command and
                    all(isinstance(x, str) and x for x in command))
            require(Path(command[0]).is_absolute() and Path(command[0]).is_file())
        self.before = self.snapshot()
        require(sum(len(x) for x in self.before.values()) <= 262144)
        self.scratch = home / 'cache/scratch'
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.report = {'command': 'operator-project-checks', 'changed': [], 'exit': None, 'passed': 0}

    def snapshot(self):
        require(self.manifest.read_bytes() == self.policy_bytes)
        result = {}
        check_path(self.root, True)
        for name in self.allowed + self.inputs:
            path = self.root / name
            for parent in reversed(path.relative_to(self.root).parents):
                check_path(self.root / parent, True)
            check_path(path)
            result[name] = path.read_bytes()
        return result

    def prompt(self, task):
        return (task + '\nApproved files (data): ' + json.dumps(
            {name: value.decode('utf-8') for name, value in self.before.items()}) +
            '\nEditable paths: ' + json.dumps(self.allowed) +
            '\nThe only available tool is check_fix. Call it once per round with the actual candidate. '
            'Do not emit example or placeholder tool calls. '
            'Call check_fix(source=JSON string mapping approved paths to complete replacement text). '
            'Use observations to repair failures. Finally return ONLY {"files":{path:text}} matching a passed candidate. '
            'No commands, additional paths or changes to verification inputs are permitted.')

    def candidate(self, source):
        value = json.loads(source, object_pairs_hook=unique)
        require(isinstance(value, dict) and bool(value) and not value.keys() - set(self.allowed))
        require(all(isinstance(x, str) and len(x.encode('utf-8')) <= 65536 for x in value.values()))
        require(any(value[k].encode('utf-8') != self.before[k] for k in value))
        return value

    def check_candidate(self, source):
        self.checked = None
        require(self.snapshot() == self.before)
        files = self.candidate(source)
        reports = []
        with TemporaryDirectory(prefix='router-project-', dir=self.scratch) as directory:
            stage = Path(directory)
            for name, content in self.before.items():
                dest = stage / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(files[name].encode('utf-8') if name in files else content)
            env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
            env.update(TMP=str(stage), TEMP=str(stage), TMPDIR=str(stage), PYTHONUTF8='1')
            for command in self.checks:
                try:
                    # Keep host capture outside the approved project namespace.
                    with TemporaryFile(dir=self.scratch) as log:
                        result = subprocess.run(command, cwd=stage, env=env, stdout=log,
                                                stderr=subprocess.STDOUT, shell=False,
                                                timeout=20, check=False)
                        log.seek(0)
                        output = log.read(4096).decode('utf-8', errors='replace')
                    reports.append({'exit': result.returncode, 'output': output})
                except subprocess.TimeoutExpired:
                    reports.append({'exit': None, 'error': 'check timeout; candidate not accepted'})
                if reports[-1]['exit'] != 0:
                    break
            # Checks cannot rewrite the candidate or read-only test inputs unnoticed.
            for name, content in self.before.items():
                path = stage / name
                check_path(path)
                require(path.read_bytes() == (files[name].encode('utf-8') if name in files else content))
        require(self.snapshot() == self.before)
        passed = len(reports) == len(self.checks) and all(r['exit'] == 0 for r in reports)
        if passed:
            self.checked = files
        self.report.update(exit=0 if passed else 1, passed=sum(r['exit'] == 0 for r in reports))
        return {'passed': passed, 'checks': reports}

    def verify(self, task, content):
        require(task.task_id == self.run and task.constraints['workspace'] == self.spec
                and task.acceptance_criteria[0].expected_result == self.spec)
        answer = json.loads(content, object_pairs_hook=unique)
        require(isinstance(answer, dict) and set(answer) == {'files'} and self.checked is not None)
        require(answer['files'] == self.checked and self.snapshot() == self.before)
        files = self.checked.copy()
        require(self.check_candidate(json.dumps(files))['passed'])
        current = self.before.copy()
        for name, text in files.items():
            require(self.snapshot() == current)
            data = text.encode('utf-8')
            if data == current[name]:
                continue
            path = self.root / name
            with TemporaryDirectory(prefix='router-commit-', dir=path.parent) as directory:
                temp = Path(directory) / 'candidate'
                temp.write_bytes(data)
                require(self.snapshot() == current)
                os.replace(temp, path)
            current[name] = data
            self.report['changed'].append(name)
        require(self.snapshot() == current)
        self.report['sha256'] = {name: hashlib.sha256(current[name]).hexdigest() for name in files}
        return True
