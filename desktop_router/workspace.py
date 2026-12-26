"""Exclusive scratch directories only. No general-purpose Python or shell tool."""

import ast
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from orchestrator.agentic import unique

FIXED = {
    "command": "python-cases",
    "prohibited": "all other paths",
    "constraints": "pure integer function",
    "evidence": "changes and tests",
}


def require(ok):
    if not ok:
        raise ValueError("Unsupported workspace contract or source")


def integer(value):
    return type(value) is int and abs(value) <= 10000


def validate(cases):
    require(type(cases) is list and 1 <= len(cases) <= 32)
    seen = set()
    for pair in cases:
        require(type(pair) is list and len(pair) == 2)
        x, y = pair
        require(integer(x) and x not in seen)
        seen.add(x)
        require(
            integer(y) or (type(y) is list and len(y) <= 1024 and all(map(integer, y)))
        )


def pure(source, name):
    # Construct the executable from a closed expression grammar, never raw source.
    require(type(source) is str and len(source) <= 4096 and source.isascii())
    tree = ast.parse(source)
    (fn,) = tree.body
    require(
        type(fn) is ast.FunctionDef
        and fn.name == name
        and not fn.decorator_list
        and not fn.returns
        and not getattr(fn, "type_params", [])
    )
    (arg,) = fn.args.args
    require(
        not arg.annotation
        and arg.arg not in ("range", "list")
        and not any(
            (
                fn.args.posonlyargs,
                fn.args.defaults,
                fn.args.kwonlyargs,
                fn.args.vararg,
                fn.args.kwarg,
            )
        )
    )
    (ret,) = fn.body
    require(type(ret) is ast.Return and len(list(ast.walk(tree))) <= 128)

    def scalar(node):
        if type(node) is ast.Name:
            require(node.id == arg.arg)
        elif type(node) is ast.Constant:
            require(integer(node.value))
        elif type(node) is ast.UnaryOp and type(node.op) is ast.USub:
            scalar(node.operand)
        elif type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub):
            scalar(node.left)
            scalar(node.right)
        else:
            raise ValueError("Not scalar")

    def expression(node):
        if type(node) is ast.IfExp:
            cond = node.test
            require(
                type(cond) is ast.Compare
                and len(cond.ops) == 1
                and type(cond.ops[0])
                in (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq)
            )
            scalar(cond.left)
            scalar(cond.comparators[0])
            expression(node.body)
            expression(node.orelse)
        elif type(node) is ast.List:
            for item in node.elts:
                scalar(item)
        elif type(node) is ast.Call:
            require(
                type(node.func) is ast.Name
                and node.func.id == "list"
                and not node.keywords
            )
            (call,) = node.args
            require(
                type(call) is ast.Call
                and type(call.func) is ast.Name
                and call.func.id == "range"
                and not call.keywords
                and 1 <= len(call.args) <= 3
            )
            for item in call.args:
                scalar(item)
        else:
            scalar(node)

    expression(ret.value)
    return ast.unparse(fn)


def check_path(path, directory=False):
    info = path.lstat()
    require(
        not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )
    require(path.resolve(strict=True) == path)
    require(
        stat.S_ISDIR(info.st_mode)
        if directory
        else (
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 65536
        )
    )


class Workspace:
    def __init__(self, spec, run):
        require(set(spec) == set(FIXED) | {"root", "allowed", "function", "cases"})
        require(all(spec[k] == v for k, v in FIXED.items()))
        validate(spec["cases"])
        self.spec, self.run = spec, run
        self.name = spec["function"]
        require(
            re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,63}", self.name)
            and self.name not in ("range", "list", "enumerate")
        )
        base = Path(os.environ["HERMES_HOME"]).resolve() / "cache/scratch"
        self.root = Path(spec["root"])
        require(
            self.root.parent == base
            and re.fullmatch("router-[A-Za-z0-9_-]+", self.root.name)
        )
        allowed = spec["allowed"]
        require(
            type(allowed) is list
            and len(allowed) in (1, 2)
            and allowed[1:] in ([], ["tests.json"])
        )
        file = allowed[0]
        require(
            re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,60}\\.py", file)
            and file.split(".")[0].upper() not in {"CON", "AUX", "PRN", "NUL"}
            and not re.fullmatch("(?i)(com|lpt)[0-9]", file.split(".")[0])
        )
        self.paths = [self.root / p for p in allowed]
        self.report = {
            "command": "python-cases",
            "changed": [],
            "exit": None,
            "passed": 0,
        }
        self.before = self.snapshot()
        self.source = self.before[0].decode("ascii").replace("\r\n", "\n")
        self.original = pure(self.source, self.name)
        if self.before[1:]:
            previous = json.loads(self.before[1]) if self.before[1] is not None else []
            if previous:
                validate(previous)
            require(
                type(previous) is list
                and all(pair in spec["cases"] for pair in previous)
            )

    def snapshot(self):
        for folder in (self.root.parent.parent, self.root.parent, self.root):
            check_path(folder, True)
        data = []
        for path in self.paths:
            try:
                check_path(path)
            except FileNotFoundError:
                require(path.name == "tests.json" and not os.path.lexists(path))
                data.append(None)
            else:
                data.append(path.read_bytes())
        return data

    def prompt(self, task):
        return (
            task
            + "\nExisting Python (data):\n"
            + self.source
            + "\nCases [input, expected]: "
            + json.dumps(self.spec["cases"])
            + "\nReturn ONLY a JSON object with one key source, "
            "a string containing the complete corrected Python function. No markdown. "
            "Keep name, one argument and one return expression. Only integer +/-, "
            "conditional expressions with simple comparisons, integer lists or list(range(...)). "
            "No annotations, imports, docstrings or other statements."
        )

    checked = None
    iterative = False

    def check_candidate(self, source):
        self.checked = None
        code = pure(source, self.name)
        require(code != self.original and self.snapshot() == self.before)
        result = self.run_cases(code)
        if result.returncode == 0:
            self.checked = code
            return {"passed": True}
        return {"passed": False, "failed_case_index": result.returncode - 1}

    def run_cases(self, code):
        # Use only the validated function; runner names cannot be shadowed by it.
        runner = code + "\nimport json as _j, sys as _s\n"
        runner += f"for _i, (_x, _y) in enumerate(_j.load(_s.stdin)):\n    if {self.name}(_x) != _y: _s.exit(_i + 1)\n"
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
        result = subprocess.run(
            [sys.executable, "-ISB", "-c", runner],
            cwd=self.root,
            env=env,
            input=json.dumps(self.spec["cases"]),
            text=True,
            capture_output=True,
            timeout=5,
            shell=False,
            check=False,
        )
        return result

    def verify(self, task, content):
        require(
            task.task_id == self.run
            and task.constraints["workspace"] == self.spec
            and task.acceptance_criteria[0].expected_result == self.spec
        )
        raw = content.strip()
        if raw.startswith("```json") and raw.endswith("```"):
            raw = raw[7:-3].strip()
        answer = json.loads(raw, object_pairs_hook=unique)
        require(type(answer) is dict and set(answer) == {"source"})
        code = pure(answer["source"], self.name)
        require(code != self.original and self.snapshot() == self.before)
        require(not self.iterative or self.checked == code)
        result = self.run_cases(code)
        self.report["exit"] = result.returncode
        if result.returncode:
            self.report["failed_case_index"] = result.returncode - 1
            return False
        self.report["passed"] = len(self.spec["cases"])
        data = [(code + "\n").encode("ascii")]
        if len(self.paths) == 2:
            data.append((json.dumps(self.spec["cases"]) + "\n").encode())
        current = self.before.copy()
        for i, path in enumerate(self.paths):
            if data[i] == current[i]:
                continue
            require(self.snapshot() == current)
            with NamedTemporaryFile(dir=self.root, delete=False) as tmp:
                tmp.write(data[i])
            try:
                require(self.snapshot() == current)
                os.replace(tmp.name, path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
            self.report["changed"].append(path.name)
            current[i] = data[i]
        require(self.snapshot() == data)
        self.report["sha256"] = hashlib.sha256(data[0]).hexdigest()
        return True
