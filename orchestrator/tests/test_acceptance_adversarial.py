"""Adversarial regression tests for acceptance correctness.

These tests are designed to expose FALSE-POSITIVE acceptance: a criterion
must never be marked PASSED when the evidence is missing, the comparison is
unsupported, the verification type has an unverified non-automated component
(HYBRID / MANUAL), or the tool-call arguments do not match. Happy-path tests
cannot catch these; adversarial tests can.

No live provider is touched. No LLM judge is introduced.
"""
import sys

sys.path.insert(0, "X:/hermes-router-orchestrator")

from orchestrator.contracts import (
    AcceptanceCriterion,
    TaskContract,
    VerificationOutcome,
    VerificationType,
)
from orchestrator.lifecycle import InvocationOutcome, InvocationResult
from orchestrator.operational_slice import OperationalMultiProviderSlice


def _slice() -> OperationalMultiProviderSlice:
    # Bare instance: _evaluate_criteria / _compare_structured /
    # _compare_tool_call do not require the __init__ (DB/adapter) state.
    return OperationalMultiProviderSlice.__new__(OperationalMultiProviderSlice)


def _task(criterion: AcceptanceCriterion) -> TaskContract:
    return TaskContract(
        task_id="t", parent_request_id="req", objective="o",
        required_capability="ROUTINE_CODING", task_class="coding",
        acceptance_criteria=[criterion],
    )


def _result(content=None, finish_reason=None, tool_calls=None) -> InvocationResult:
    return InvocationResult(
        outcome=InvocationOutcome.COMPLETED_SUCCESSFULLY,
        content=content, finish_reason=finish_reason, tool_calls=tool_calls,
    )


def _outcome(criterion: AcceptanceCriterion, result) -> VerificationOutcome:
    return _slice()._evaluate_criteria(_task(criterion), result)[0].verification_outcome


# ---------------------------------------------------------------------------
# HYBRID criteria must never become PASSED while the non-automated component
# remains unverified.
# ---------------------------------------------------------------------------
class TestHybridNeverPasses:
    def test_hybrid_matching_auto_still_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.HYBRID,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.PENDING

    def test_hybrid_failing_auto_is_failed(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.HYBRID,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="wrong")) == VerificationOutcome.FAILED

    def test_hybrid_no_expected_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.HYBRID,
                                   expected_result=None, mandatory=True)
        assert _outcome(crit, _result(content="anything")) == VerificationOutcome.PENDING

    def test_hybrid_structured_matching_auto_still_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.HYBRID,
                                   expected_result={"content": "mock-ok"},
                                   mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.PENDING


# ---------------------------------------------------------------------------
# MANUAL criteria can never be verified deterministically.
# ---------------------------------------------------------------------------
class TestManualNeverPasses:
    def test_manual_with_matching_content_still_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.MANUAL,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.PENDING


# ---------------------------------------------------------------------------
# Unknown or unsupported structured-comparison keys must never silently pass.
# ---------------------------------------------------------------------------
class TestUnknownKeysNeverPass:
    def test_unknown_key_fails_even_if_known_keys_match(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"content": "mock-ok", "unknown_field": "x"},
            mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.FAILED

    def test_content_non_string_expected_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"content": 123}, mandatory=True)
        assert _outcome(crit, _result(content="123")) == VerificationOutcome.FAILED

    def test_finish_reason_non_string_expected_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"finish_reason": 7}, mandatory=True)
        assert _outcome(crit, _result(finish_reason="7")) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Lists must be rejected as unsupported (no list comparison semantics exist).
# ---------------------------------------------------------------------------
class TestListsRejected:
    def test_list_expected_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result=["mock-ok"], mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Tool-call acceptance must compare required arguments, not just names.
# ---------------------------------------------------------------------------
class TestToolCallComparison:
    def test_name_only_match(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"q": "x"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_name_and_args_match(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": {"q": "hello", "extra": "ignored"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_wrong_arg_value_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"q": "world"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_missing_required_arg_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_args_not_dict_when_expected_dict_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": "not-a-dict"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_args_present_list_requires_keys(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": ["q", "limit"]}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"q": "x"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_wrong_tool_name_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "other", "arguments": {"q": "hello"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Missing evidence must never produce PASS.
# ---------------------------------------------------------------------------
class TestMissingEvidence:
    def test_no_invocation_result_all_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result="mock-ok", mandatory=True)
        res = _slice()._evaluate_criteria(_task(crit), None)
        assert res[0].verification_outcome == VerificationOutcome.PENDING
        assert res[0].actual_result is None

    def test_none_content_string_expected_fails(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content=None)) == VerificationOutcome.FAILED

    def test_structured_content_missing_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"content": "mock-ok"}, mandatory=True)
        assert _outcome(crit, _result(content=None)) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Invalid / incomplete / unsupported verification stays PENDING or fails
# explicitly according to existing domain semantics.
# ---------------------------------------------------------------------------
class TestUnsupportedVerification:
    def test_unknown_verification_type_pending(self):
        crit = AcceptanceCriterion("c1", "d", "UNSUPPORTED",
                                   expected_result="x", mandatory=True)
        assert _outcome(crit, _result(content="x")) == VerificationOutcome.PENDING

    def test_auto_with_no_expected_pending(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result=None, mandatory=True)
        assert _outcome(crit, _result(content="x")) == VerificationOutcome.PENDING
