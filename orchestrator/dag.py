"""Deterministic DAG validation and task readiness.

Validates task dependency graphs and determines ready tasks.
"""

from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional
from .contracts import TaskContract, ParentRequest


class DAGValidationError(Exception):
    """Raised when DAG validation fails."""
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_dag(parent_request: ParentRequest) -> List[str]:
    """Validate the task dependency graph.

    Returns list of errors. Empty list means valid.
    """
    errors = []
    tasks = parent_request.tasks
    task_ids = [t.task_id for t in tasks]
    task_id_set = set(task_ids)

    # Check duplicate task IDs
    seen = set()
    for tid in task_ids:
        if tid in seen:
            errors.append(f"duplicate task_id: {tid}")
        seen.add(tid)

    # Check missing dependencies and self-dependencies
    for task in tasks:
        for dep in task.dependencies:
            if dep == task.task_id:
                errors.append(f"self-dependency in task: {task.task_id}")
            elif dep not in task_id_set:
                errors.append(f"missing dependency: {task.task_id} -> {dep}")

    # Check for cycles (only if no other errors)
    if not errors:
        cycle = _detect_cycle(tasks)
        if cycle:
            errors.append(f"circular dependency: {' -> '.join(cycle)}")

    # Check for artifact ownership conflicts
    artifact_conflicts = _detect_artifact_conflicts(tasks)
    errors.extend(artifact_conflicts)

    return errors


def _detect_cycle(tasks: List[TaskContract]) -> List[str]:
    """Detect cycle in dependency graph. Returns complete cycle path or empty list.

    The cycle path has first and last node identical.
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {}
    task_map = {t.task_id: t for t in tasks}

    def dfs(node: str, path: List[str]) -> List[str]:
        color[node] = GRAY
        path.append(node)
        for dep in task_map[node].dependencies:
            if dep not in task_map:
                continue
            if color.get(dep, WHITE) == GRAY:
                # Found cycle - extract from path
                cycle_start = path.index(dep)
                cycle = path[cycle_start:] + [dep]
                return cycle
            if color.get(dep, WHITE) == WHITE:
                cycle = dfs(dep, path)
                if cycle:
                    return cycle
        path.pop()
        color[node] = BLACK
        return []

    for task in tasks:
        if color.get(task.task_id, WHITE) == WHITE:
            cycle = dfs(task.task_id, [])
            if cycle:
                return cycle
    return []


# Artifact root for canonical identity
ARTIFACT_ROOT = str(Path(__file__).resolve().parent.parent)


def _is_within_root(path_segments: List[str], root_segments: List[str]) -> bool:
    """Check if path_segments is within root_segments using path-component containment.

    Returns True if path_segments starts with root_segments (component by component).
    """
    if len(path_segments) < len(root_segments):
        return False
    for i, root_seg in enumerate(root_segments):
        if path_segments[i] != root_seg:
            return False
    return True


def normalize_artifact_path(path: str) -> Optional[str]:
    """Normalize an artifact path to canonical form against ARTIFACT_ROOT.

    Returns canonical path or None if path escapes root.
    """
    if not path:
        return None

    # Reject UNC paths
    if path.startswith("\\\\") or path.startswith("//"):
        return None

    # Convert to forward slashes
    normalized = path.replace("\\", "/")

    # Extract drive letter (if any)
    drive = ""
    if len(normalized) >= 2 and normalized[1] == ":" and normalized[0].isalpha():
        drive = normalized[0].lower()
        normalized = normalized[2:]

    # Convert to lowercase for case-insensitive comparison
    normalized = normalized.lower()

    # Split into segments and resolve '.' and '..'
    segments = normalized.split("/")
    resolved = []
    for seg in segments:
        if seg == "" or seg == ".":
            continue
        elif seg == "..":
            if resolved:
                resolved.pop()
            else:
                # Path escapes root
                return None
        else:
            resolved.append(seg)

    canonical_segments = resolved

    # Root segments
    root_normalized = ARTIFACT_ROOT.lower().replace("\\", "/")
    root_drive = ""
    if len(root_normalized) >= 2 and root_normalized[1] == ":" and root_normalized[0].isalpha():
        root_drive = root_normalized[0].lower()
        root_segments = [s for s in root_normalized[2:].split("/") if s]
    else:
        root_segments = [s for s in root_normalized.split("/") if s]

    if not drive:
        # Relative path - resolve against ARTIFACT_ROOT
        if not canonical_segments:
            return None
        if root_drive:
            return root_drive + ":/" + "/".join(root_segments + canonical_segments)
        return "/".join(root_segments + canonical_segments)
    else:
        # Absolute path with drive - check if it's inside ARTIFACT_ROOT
        if root_drive and drive != root_drive:
            return None
        # Check path-component containment
        if not _is_within_root(canonical_segments, root_segments):
            return None
        if len(canonical_segments) > len(root_segments):
            suffix = canonical_segments[len(root_segments):]
            if root_drive:
                return root_drive + ":/" + "/".join(root_segments + suffix)
            return "/".join(root_segments + suffix)
        else:
            if root_drive:
                return root_drive + ":/" + "/".join(root_segments)
            return "/".join(root_segments)


def _detect_artifact_conflicts(tasks: List[TaskContract]) -> List[str]:
    """Detect conflicting artifact ownership.

    Two tasks claiming the same canonical artifact path within the same
    parent request is a conflict.
    """
    conflicts = []
    artifact_producers = {}

    for task in tasks:
        for artifact in task.expected_artifacts:
            raw_key = artifact.path or artifact.artifact_id
            if raw_key:
                canonical = normalize_artifact_path(raw_key)
                if canonical:
                    if canonical not in artifact_producers:
                        artifact_producers[canonical] = []
                    artifact_producers[canonical].append(task.task_id)

    for artifact_key, producers in artifact_producers.items():
        if len(producers) > 1:
            conflicts.append(
                f"artifact ownership conflict: {artifact_key} claimed by {producers}"
            )

    return conflicts


def get_ready_tasks(parent_request: ParentRequest,
                    completed: Set[str],
                    failed: Set[str],
                    running: Set[str],
                    cancelled: Set[str] = None,
                    parent_cancelled: bool = False) -> List[TaskContract]:
    """Get tasks that are ready to execute.

    A task is ready when:
    - Its contract is valid
    - All required dependencies have succeeded
    - It is not cancelled, blocked, or already running/terminal
    - Parent is not cancelled
    """
    if cancelled is None:
        cancelled = set()
    if parent_cancelled:
        return []

    ready = []
    task_ids = set(t.task_id for t in parent_request.tasks)

    for task in parent_request.tasks:
        if task.task_id in completed:
            continue
        if task.task_id in running:
            continue
        if task.task_id in failed:
            continue
        if task.task_id in cancelled:
            continue

        # Check dependencies
        all_deps_succeeded = True
        for dep in task.dependencies:
            if dep not in completed:
                all_deps_succeeded = False
                break

        if all_deps_succeeded:
            ready.append(task)

    # Sort by priority (higher first), then by task_id for deterministic ordering
    ready.sort(key=lambda t: (-t.priority, t.task_id))
    return ready


def topological_order(parent_request: ParentRequest) -> List[str]:
    """Return deterministic topological order of tasks.

    Uses Kahn's algorithm with priority-based ordering.
    """
    tasks = parent_request.tasks
    task_map = {t.task_id: t for t in tasks}
    in_degree = {t.task_id: 0 for t in tasks}
    dependents = {t.task_id: [] for t in tasks}

    for task in tasks:
        for dep in task.dependencies:
            if dep in task_map:
                in_degree[task.task_id] += 1
                dependents[dep].append(task.task_id)

    # Start with tasks that have no dependencies, sorted by priority
    ready = [tid for tid, deg in in_degree.items() if deg == 0]
    ready.sort(key=lambda tid: (-task_map[tid].priority, tid))

    order = []
    while ready:
        # Process highest priority first
        tid = ready.pop(0)
        order.append(tid)
        for dependent in dependents[tid]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                ready.append(dependent)
                ready.sort(key=lambda t: (-task_map[t].priority, t))

    if len(order) != len(tasks):
        raise DAGValidationError(["cycle detected in topological order"])

    return order
