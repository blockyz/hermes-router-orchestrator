"""Property-based tests for Phase 3 acceptance JSON validation.

These tests use the project's existing hypothesis setup (already used by
``router/tests/test_property_based.py`` — no new dependency) to verify the
type-aware JSON comparator and the JSON-compatibility validation of the
entire actual argument payload through the real acceptance path
(``_evaluate_criteria`` -> ``_compare_structured`` -> ``_compare_tool_call``).

No live provider is touched. The objective is systematic boundary coverage,
not maximizing example count.
"""
import json
import sys
from pathlib import Path as _ProjectPath

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

_PROJECT = _ProjectPath(__file__).resolve().parents[2].as_posix()
sys.path.insert(0, _PROJECT)

from orchestrator.contracts import (
    AcceptanceCriterion,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from orchestrator.lifecycle import InvocationOutcome, InvocationResult
from orchestrator.operational_slice import OperationalMultiProviderSlice


def _slice() -> OperationalMultiProviderSlice:
    # Bare instance: the acceptance path does not require __init__ state.
    return OperationalMultiProviderSlice.__new__(OperationalMultiProviderSlice)


def _task(criterion: AcceptanceCriterion) -> TaskContract:
    return TaskContract(
        task_id="t", parent_request_id="req", objective="o",
        required_capability="ROUTINE_CODING", task_class="coding",
        acceptance_criteria=[criterion],
    )


def _result(tool_calls) -> InvocationResult:
    return InvocationResult(
        outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
        tool_calls=tool_calls,
    )


def _outcome(args_expected, actual_arguments) -> VerificationOutcome:
    crit = AcceptanceCriterion(
        "c1", "d", VerificationType.AUTO,
        expected_result={"tool_calls": [
            {"name": "search", "arguments": args_expected}]},
        mandatory=True)
    actual = _result(tool_calls=[
        {"function": {"name": "search", "arguments": actual_arguments}}])
    return _slice()._evaluate_criteria(_task(crit), actual)[0].verification_outcome


# JSON-compatible value strategies. Bounded so that json.dumps produces
# manageable strings and the full acceptance path stays fast.
_json_primitives = st.one_of(
    st.booleans(),
    st.integers(min_value=-10**12, max_value=10**12),
    st.floats(allow_nan=False, allow_infinity=False),
    st.text(max_size=8),
)
_json_values = st.recursive(
    _json_primitives,
    lambda children: st.one_of(
        st.lists(children, max_size=4),
        st.dictionaries(st.text(max_size=8), children, max_size=4),
    ),
    max_leaves=8,
)
_json_objects = st.dictionaries(st.text(max_size=8), _json_values, max_size=5)


@settings(max_examples=100, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(args=_json_objects)
def test_matching_valid_json_arguments_always_pass(args):
    # For any valid JSON object, expected=actual passes the real
    # acceptance path. The json.dumps/loads round-trip exercises both the
    # JSON-string parse path and the type-aware comparator.
    assert _outcome(args, json.dumps(args)) == VerificationOutcome.PASSED


@settings(max_examples=100, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(n=st.one_of(
    st.integers(min_value=-(2**31), max_value=2**31),
    st.floats(allow_nan=False, allow_infinity=False),
))
def test_boolean_never_matches_number(n):
    # A boolean expected argument never matches a numeric actual, and a
    # numeric expected argument never matches a boolean actual — for any
    # finite number.
    assert _outcome({"flag": True}, json.dumps({"flag": n})) \
        == VerificationOutcome.FAILED
    assert _outcome({"flag": n}, json.dumps({"flag": True})) \
        == VerificationOutcome.FAILED


@settings(max_examples=50, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(x=st.sampled_from([float("nan"), float("inf"), float("-inf")]),
       q=st.text(max_size=8))
def test_nonfinite_surplus_never_passes(x, q):
    # A surplus key with a non-finite float must fail, even though the
    # expected subset does not inspect that key.
    assert _outcome({"q": q},
                    {"q": q, "unused": x}) == VerificationOutcome.FAILED
