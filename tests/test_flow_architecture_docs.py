"""Documentation contracts for native ownership, not runtime acceptance."""

from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[1] / "docs"


@pytest.mark.parametrize("name", [
    "01-target-architecture.md",
    "02-execution-policies-and-ownership.md",
    "09-open-decisions-and-state-policy.md",
])
def test_architecture_references_preserve_native_ownership(name):
    text = (DOCS / name).read_text(encoding="utf-8")
    assert "Hermes alone owns execution timeouts" in text
    assert "native retries do not depend on Router fallback consent" in text
    assert "no independent retry engine" in text
    assert "settlement" in text
    assert "shadow mode is not a prerequisite" in text
    assert "current session Main completes simple requests directly" in text
    assert "Scheduler applies task-qualified eligibility" in text
    assert "ACTUAL/ESTIMATED/UNKNOWN" in text


@pytest.mark.parametrize(("name", "obsolete"), [
    ("01-target-architecture.md", "A retry creates a new internal Attempt."),
    ("01-target-architecture.md", "dedicated workspace/worktree/staging/transaction"),
    ("02-execution-policies-and-ownership.md", "Numerical limits (max attempts"),
    ("02-execution-policies-and-ownership.md", "Router owns recovery."),
    ("09-open-decisions-and-state-policy.md", "All numeric production values remain open"),
    ("09-open-decisions-and-state-policy.md", "| Context/iteration budget | Bound Agentic loops"),
])
def test_superseded_controls_are_not_presented_as_open_router_policy(name, obsolete):
    assert obsolete not in (DOCS / name).read_text(encoding="utf-8")
