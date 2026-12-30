"""SQLite checkpoints for the existing managed runtime, not a dispatch authority.

Only completed task evidence is reusable. Missing evidence never authorizes replay
of an already claimed reservation. Permission and capacity are rechecked normally.
"""
import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from .contracts import CriterionResult, VerificationOutcome
from .results import TaskResult
from .states import TaskState


@contextmanager
def run_lock(db_path, run):
    """Kernel-released single executor lease; a crash cannot leave a stale owner."""
    path = Path(db_path).with_name(Path(db_path).name + "." + run + ".lock")
    with path.open("a+b") as stream:
        if path.stat().st_size == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        if __import__("os").name == "nt":
            import msvcrt
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise BlockingIOError("Run executor active") from exc
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            stream.seek(0)
            if __import__("os").name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def _file_id(value: int) -> int | str:
    # Keep old INTEGER rows comparable. Prefix wide IDs so SQLite's numeric
    # affinity cannot round a decimal string through a floating-point value.
    return value if -(1 << 63) <= value < (1 << 63) else f"wide:{value:x}"


class RuntimeCheckpoints:
    def __init__(self, db_path, run):
        self.db_path, self.run = db_path, run

    def bind(self, request):
        fingerprint = hashlib.sha256(json.dumps(asdict(request), sort_keys=True,
                                               allow_nan=False).encode()).hexdigest()
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS runtime_requests(run TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS runtime_tasks(run TEXT, task TEXT, response TEXT NOT NULL, criteria TEXT NOT NULL, PRIMARY KEY(run,task))")
            db.execute("CREATE TABLE IF NOT EXISTS runtime_progress(run TEXT, task TEXT, payload TEXT NOT NULL, PRIMARY KEY(run,task))")
            row = db.execute("SELECT fingerprint FROM runtime_requests WHERE run=?", (self.run,)).fetchone()
            if row and row[0] != fingerprint:
                raise ValueError("Original runtime contract changed")
            db.execute("INSERT OR IGNORE INTO runtime_requests VALUES(?,?)", (self.run, fingerprint))

    def artifact_root(self, root, tasks):
        """Bind the Run-owned directory before any artifact write or dispatch."""
        from .artifacts import materialize, relative

        root = root.absolute()
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS runtime_artifact_roots(run TEXT PRIMARY KEY, path TEXT NOT NULL, device INTEGER NOT NULL, inode INTEGER NOT NULL)")
            row = db.execute("SELECT path,device,inode FROM runtime_artifact_roots WHERE run=?", (self.run,)).fetchone()
            if row is None:
                root.mkdir(exist_ok=False)
                root = root.resolve()
                stat = root.stat()
                db.execute("INSERT INTO runtime_artifact_roots VALUES(?,?,?,?)", (self.run, str(root), _file_id(stat.st_dev), _file_id(stat.st_ino)))
                return root
            if root.is_symlink() or not root.is_dir():
                raise ValueError("Original artifact directory missing or replaced")
            stat = root.stat()
            if (str(root.resolve()), _file_id(stat.st_dev), _file_id(stat.st_ino)) != row:
                raise ValueError("Original artifact directory changed")
        expected = {}
        for task in tasks:
            saved = self.load(task)
            if saved and saved[0]["status"] == "success" and task.expected_artifacts:
                for key, output in materialize(task, saved[0], None).items():
                    expected[relative(output["path"] or key)] = output["content"].encode("utf-8")
        for path in root.rglob("*"):
            if path.is_symlink():
                raise ValueError("Artifact link is not recoverable")
            if path.is_file() and (path.relative_to(root) not in expected or
                                   path.read_bytes() != expected[path.relative_to(root)]):
                raise ValueError("Persisted artifact content changed")
        return root.resolve()

    def save_progress(self, task, response, attempts):
        """Retain a definitive Router-approved boundary, never dispatch permission."""
        payload = json.dumps({"response": response, "attempts": attempts}, allow_nan=False)
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT OR REPLACE INTO runtime_progress VALUES(?,?,?)",
                       (self.run, task.task_id, payload))

    def load_progress(self, task):
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT payload FROM runtime_progress WHERE run=? AND task=?",
                             (self.run, task.task_id)).fetchone()
            if row is None:
                return None
            payload = json.loads(row[0])
            # Every retained invocation must have definitive settlement. A saved
            # decision is not sufficient if accounting is missing/ambiguous.
            previous = None
            for number, attempt in enumerate(payload["attempts"], 1):
                state = db.execute("SELECT status,model_id,quota_identity,run_id,idempotency_key FROM quota_reservations WHERE id=?",
                                   (attempt["reservation_id"],)).fetchone()
                expected_key = f"recovery/{previous}" if previous else f"{self.run}:{task.task_id}"
                if (not state or state[0] not in ("RELEASED", "CONSUMED") or
                        tuple(state[1:]) != (attempt["selected_model"], attempt["quota_identity"], self.run, expected_key)
                        or attempt["run_id"] != self.run or attempt["task_id"] != task.task_id
                        or attempt["number"] != number):
                    raise ValueError("Continuation checkpoint lacks definitive settlement or lineage")
                previous = attempt["reservation_id"]
            if not previous or payload["response"]["reservation_id"] != previous:
                raise ValueError("Continuation checkpoint lacks definitive settlement or lineage")
        return payload

    def save(self, task, response, result):
        criteria = [asdict(c) for c in result.criterion_results] if result else []
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT INTO runtime_tasks VALUES(?,?,?,?)", (self.run, task.task_id,
                       json.dumps(response, allow_nan=False), json.dumps(criteria, allow_nan=False)))

    def load(self, task):
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT response,criteria FROM runtime_tasks WHERE run=? AND task=?",
                             (self.run, task.task_id)).fetchone()
        if row is None:
            return None
        response = json.loads(row[0])
        results = [CriterionResult(**{**c, "verification_outcome": VerificationOutcome(c["verification_outcome"])})
                   for c in json.loads(row[1])]
        result = TaskResult(task_id=task.task_id, parent_request_id=task.parent_request_id,
                            state=TaskState.FAILED, criterion_results=results)
        if response["status"] == "success" and not result.evaluate_and_transition_to_success(task.acceptance_criteria):
            raise ValueError("Persisted acceptance evidence invalid")
        return response, result
