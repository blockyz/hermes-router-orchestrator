"""Recovery keeps Run-owned artifact files, not arbitrary existing roots."""
import json

import pytest

from orchestrator.contracts import Artifact
from orchestrator.tests.test_product import make
from orchestrator.tests.test_runtime import _task, request

pytest_plugins = ["orchestrator.tests.test_runtime"]


class Crash(BaseException):
    pass


def test_restore_materialized_artifact_without_reinvoke(isolated_db, mock_server, tmp_path, monkeypatch):
    from orchestrator import operational_slice
    real = operational_slice.materialize
    root = tmp_path / "out"
    a, b = _task("producer"), _task("consumer")
    a.expected_artifacts = [Artifact("source", "a.txt")]
    b.dependencies = [a.task_id]
    parent = request(a, b)

    def crash(*args, **kwargs):
        real(*args, **kwargs)
        raise Crash()

    monkeypatch.setattr(operational_slice, "materialize", crash)
    with pytest.raises(Crash):
        make(isolated_db, mock_server, artifact_root=root, durable_recovery=True).execute(parent)
    identity = (root.stat().st_ino, (root / "a.txt").stat().st_ino)
    monkeypatch.setattr(operational_slice, "materialize", real)
    result = make(isolated_db, mock_server, artifact_root=root, durable_recovery=True).execute(parent)
    assert result["parent_accepted"], result
    assert len(mock_server.request_log) == 2
    assert identity == (root.stat().st_ino, (root / "a.txt").stat().st_ino)
    assert (root / "a.txt").read_text() == "mock-ok"
    inputs = json.loads(mock_server.request_log[-1]["body"]["messages"][1]["content"])["inputs"]
    assert inputs == [result["artifacts"]["source"]]


@pytest.mark.parametrize("defect", ["preexisting", "modified", "replaced", "different-root"])
def test_artifact_root_recovery_fails_closed(isolated_db, mock_server, tmp_path, defect):
    root = tmp_path / "out"
    task = _task("producer")
    task.expected_artifacts = [Artifact("source", "a.txt")]
    parent = request(task)
    if defect == "preexisting":
        root.mkdir()
    else:
        assert make(isolated_db, mock_server, artifact_root=root, durable_recovery=True).execute(parent)["parent_accepted"]
        if defect == "modified":
            (root / "a.txt").write_text("unrelated")
        elif defect == "replaced":
            root.rename(tmp_path / "original")
            root.mkdir()
        else:
            root = tmp_path / "other"
    count = len(mock_server.request_log)
    with pytest.raises((ValueError, FileExistsError)):
        make(isolated_db, mock_server, artifact_root=root, durable_recovery=True).execute(parent)
    assert len(mock_server.request_log) == count
    if defect == "modified":
        assert (root / "a.txt").read_text() == "unrelated"


@pytest.mark.parametrize('field', ['st_dev', 'st_ino'])
def test_wide_filesystem_identity_preserves_high_bits(tmp_path, monkeypatch, field):
    from pathlib import Path
    from types import SimpleNamespace

    from orchestrator.checkpoints import RuntimeCheckpoints
    root = tmp_path / 'wide'
    store = RuntimeCheckpoints(tmp_path / 'wide.db', 'run')
    original = Path.stat
    wide = (1 << 110) + 61

    def stat(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path != root or not kwargs.get('follow_symlinks', True):
            return result
        values = {"st_mode": result.st_mode, "st_dev": result.st_dev, "st_ino": result.st_ino}
        values[field] = wide
        return SimpleNamespace(**values)

    monkeypatch.setattr(Path, 'stat', stat)
    assert store.artifact_root(root, []) == root
    assert store.artifact_root(root, []) == root
    wide += 1 << 100
    with pytest.raises(ValueError, match='changed'):
        store.artifact_root(root, [])
