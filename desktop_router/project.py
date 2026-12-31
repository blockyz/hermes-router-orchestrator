"""Trusted project manifest; staged checks are explicitly authorized local code.

Staging is not an OS sandbox. Never approve untrusted tests or generated code
without an external sandbox. The model cannot supply roots or command lines.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath, PureWindowsPath
from tempfile import TemporaryDirectory, TemporaryFile

from orchestrator.agentic import unique

if __package__:
    from . import workspace as _workspace
else:
    import workspace as _standalone_workspace

    _workspace = _standalone_workspace

check_path = _workspace.check_path
require = _workspace.require


class AnchorMismatch(ValueError):
    """An approved file was addressed, but no unique edit was possible."""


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
        self.explicit_output_limit = 'max_output_tokens' in policy
        self.max_output_tokens = policy.get('max_output_tokens', 1024)
        require(type(self.max_output_tokens) is int and 0 < self.max_output_tokens < 2**63)
        self.root = Path(policy['root'])
        require(self.root.is_absolute())
        self.spec, self.run = spec, run
        self.create_tree = policy.get('create_tree', False)
        require(type(self.create_tree) is bool)
        if self.create_tree:
            # Windows rename fails rather than replacing a concurrent destination.
            require(os.name == 'nt' and not {'allowed', 'inputs'}.intersection(policy))
            check_path(self.root.parent, True)
            self.parent_stat = self.root.parent.stat()
            self.allowed, self.inputs = [], []
        else:
            check_path(self.root, True)
            self.allowed = policy['allowed']
            self.inputs = policy.get('inputs', [])
            require(isinstance(self.allowed, list) and self.allowed)
            require(isinstance(self.inputs, list))
            self.validate_names(self.allowed + self.inputs)
        self.checks = policy['checks']
        require(isinstance(self.checks, list) and self.checks)
        for command in self.checks:
            require(isinstance(command, list) and command and
                    all(isinstance(x, str) and x for x in command))
            require(Path(command[0]).is_absolute() and Path(command[0]).is_file())
        self.before = self.snapshot()
        require(sum(len(x) for x in self.before.values()) <= 262144)
        self.scratch = home / 'cache/scratch'
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.report = {'command': 'operator-project-checks', 'changed': [], 'exit': None, 'passed': 0}

    @staticmethod
    def validate_names(names):
        seen = set()
        for name in names:
            require(isinstance(name, str) and name and '\\' not in name and ':' not in name)
            path = PurePosixPath(name)
            require(not path.is_absolute() and path.as_posix() == name and path.parts)
            for part in path.parts:
                require(not part.startswith('.') and not part.endswith((' ', '.')))
                require(not PureWindowsPath(part).is_reserved() if not hasattr(os.path, 'isreserved')
                        else not os.path.isreserved(part))
                require('~' not in part and not any(ord(c) < 32 or c in '<>"|?*' for c in part))
            require(name.casefold() not in seen)
            seen.add(name.casefold())
        require(not any(str(parent).casefold() in seen for name in names
                        for parent in PurePosixPath(name).parents))

    def snapshot(self):
        require(self.manifest.read_bytes() == self.policy_bytes)
        if self.create_tree:
            check_path(self.root.parent, True)
            require(os.path.samestat(self.parent_stat, self.root.parent.stat()))
            require(not os.path.lexists(self.root))
            return {}
        result = {}
        check_path(self.root, True)
        for name in self.allowed + self.inputs:
            path = self.root / name
            for parent in reversed(path.relative_to(self.root).parents):
                check_path(self.root / parent, True)
            check_path(path)
            result[name] = path.read_bytes()
        return result

    def prompt(self, task, tool_name='check_fix'):
        if self.create_tree:
            return (task + '\nCreate a complete new tree of UTF-8 files. Use relative slash paths; '
                    f'no hidden paths, secrets or commands. The only available tool is {tool_name}. '
                    'Call it once per round with source a JSON string mapping paths to complete text. '
                    'Repair failed checks. Finally return ONLY {"checked_sha256":"<digest from latest passed check>"}.')
        return (task + '\nApproved files (data): ' + json.dumps(
            {name: value.decode('utf-8') for name, value in self.before.items()}, ensure_ascii=False) +
            '\nEditable paths: ' + json.dumps(self.allowed) +
            f'\nThe only available tool is {tool_name}. Call it once per round with the actual candidate. '
            'Do not emit example or placeholder tool calls. '
            f'Call {tool_name}(source=JSON string mapping edited paths only to full text or [[old,new], ...]). '
            'Prefer short exact edits: each old must occur once in that file after earlier edits. '
            'Use observations to repair failures. Finally return ONLY {"checked_sha256":"<digest from latest passed check>"}. '
            'No commands, additional paths or changes to verification inputs are permitted.')

    def candidate(self, source):
        value = json.loads(source, object_pairs_hook=unique)
        require(isinstance(value, dict) and bool(value))
        if self.create_tree:
            self.validate_names(value)
            require(sum(len(x.encode('utf-8')) for x in value.values() if isinstance(x, str)) <= 262144)
        else:
            require(not value.keys() - set(self.allowed))
            for name, edits in value.items():
                if not isinstance(edits, list):
                    continue
                require(0 < len(edits) <= 128)
                text = self.before[name].decode('utf-8')
                for pair in edits:
                    require(isinstance(pair, list) and len(pair) == 2
                            and all(isinstance(part, str) for part in pair))
                    old, new = pair
                    require(bool(old))
                    if text.find(old) < 0 or text.find(old) != text.rfind(old):
                        raise AnchorMismatch
                    text = text.replace(old, new, 1)
                    require(len(text.encode('utf-8')) <= 65536)
                value[name] = text
        require(all(isinstance(x, str) and len(x.encode('utf-8')) <= 65536 for x in value.values()))
        require(self.create_tree or any(value[k].encode('utf-8') != self.before[k] for k in value))
        return value

    def checked_digest(self):
        require(self.checked is not None)
        return hashlib.sha256(json.dumps(self.checked, sort_keys=True).encode()).hexdigest()

    def tool_check(self, source):
        try:
            return self.check_candidate(source)
        except AnchorMismatch:
            # No staging or commands yet. Do not soften policy or snapshot failures.
            return {'passed': False, 'error': 'exact_edit_anchor_not_unique_or_missing'}

    def check_candidate(self, source):
        self.checked = None
        require(self.snapshot() == self.before)
        files = self.candidate(source)
        expected = {**self.before, **{k: v.encode('utf-8') for k, v in files.items()}}
        reports = []
        with TemporaryDirectory(prefix='router-project-', dir=self.scratch) as directory:
            stage = Path(directory)
            for name, content in expected.items():
                dest = stage / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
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
            for name, content in expected.items():
                path = stage / name
                check_path(path)
                require(path.read_bytes() == content)
        require(self.snapshot() == self.before)
        passed = len(reports) == len(self.checks) and all(r['exit'] == 0 for r in reports)
        if passed:
            self.checked = files
        self.report.update(exit=0 if passed else 1, passed=sum(r['exit'] == 0 for r in reports))
        if passed:
            return {'checked_sha256': self.checked_digest(), 'passed': True, 'checks': reports}
        return {'passed': False, 'checks': reports}

    def verify(self, task, content):
        require(task.task_id == self.run and task.constraints['workspace'] == self.spec
                and task.acceptance_criteria[0].expected_result == self.spec)
        answer = json.loads(content, object_pairs_hook=unique)
        require(self.checked is not None and self.snapshot() == self.before)
        require(answer == {'checked_sha256': self.checked_digest()} or answer == {'files': self.checked})
        files = self.checked.copy()
        require(self.check_candidate(json.dumps(files))['passed'])
        if self.create_tree:
            with TemporaryDirectory(prefix='router-delivery-', dir=self.root.parent) as directory:
                # Never deliver check side effects or unrequested build outputs.
                tree = Path(directory) / 'tree'
                tree.mkdir()
                for name, text in files.items():
                    path = tree / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('xb') as stream:
                        stream.write(text.encode('utf-8'))
                require(self.snapshot() == self.before)
                tree.rename(self.root)
            self.report['changed'] = list(files)
            self.report['sha256'] = {k: hashlib.sha256(v.encode('utf-8')).hexdigest()
                                     for k, v in files.items()}
            return True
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