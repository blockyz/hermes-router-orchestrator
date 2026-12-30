"""Materialize accepted UTF-8 outputs in memory, optionally in a fresh host directory."""
import json
import ntpath
from dataclasses import asdict
from pathlib import Path, PureWindowsPath

from .agentic import unique
from .contracts import TaskContract


def relative(name: str) -> Path:
    path = PureWindowsPath(name)
    if (path.anchor or not path.parts or any(
            p == ".." or ":" in p or p.endswith((".", " ")) or ntpath.isreserved(p)
            for p in path.parts)):
        raise ValueError("Unsafe artifact path")
    return Path(*path.parts)


def materialize(task: TaskContract, response: dict, root: Path | None, *, recover=False) -> dict:
    payload = response["content"]
    multi = len(task.expected_artifacts) > 1
    outputs = json.loads(payload, object_pairs_hook=unique) if multi else {}
    staged = {}
    for item in task.expected_artifacts:
        key = item.artifact_id or item.path
        text = outputs[key] if multi else payload
        if not isinstance(text, str):
            raise TypeError("Text artifact required")
        text.encode("utf-8")
        staged[key] = {**asdict(item), "producer": task.task_id, "content": text,
                       "reservation_id": response["reservation_id"]}
    if root is not None:
        created = []
        try:
            for key, output in staged.items():
                target = root / relative(output["path"] or key)
                if not target.resolve().is_relative_to(root):
                    raise ValueError("Artifact outside request root")
                if recover and target.exists():
                    if target.is_symlink() or not target.is_file() or target.read_bytes() != output["content"].encode("utf-8"):
                        raise ValueError("Persisted artifact changed")
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as stream:
                    created.append(target)
                    stream.write(output["content"].encode("utf-8"))
        except (OSError, ValueError):
            for target in created:
                target.unlink(missing_ok=True)
            raise
    return staged
