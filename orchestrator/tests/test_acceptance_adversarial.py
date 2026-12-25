"""Adversarial regression tests for acceptance correctness.

These tests are designed to expose FALSE-POSITIVE acceptance: a criterion
must never be marked PASSED when the evidence is missing, the comparison is
unsupported, the verification type has an unverified non-automated component
(HYBRID / MANUAL), or the tool-call arguments do not match. Happy-path tests
cannot catch these; adversarial tests can.

No live provider is touched. No LLM judge is introduced.
"""
import sys
from pathlib import Path as _ProjectPath

import pytest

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


# ---------------------------------------------------------------------------
# P0: Empty expected_result dict ({}) must never produce PASS.
# ---------------------------------------------------------------------------
class TestEmptyExpectedDictNeverPasses:
    def test_empty_dict_expected_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={}, mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.FAILED

    def test_empty_dict_expected_with_content_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={}, mandatory=True)
        assert _outcome(crit, _result(content=None)) == VerificationOutcome.FAILED

    def test_empty_dict_expected_hybrid_still_pending(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.HYBRID,
            expected_result={}, mandatory=True)
        # HYBRID with empty expected: auto portion fails -> FAILED.
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# P0: Missing finish_reason must not be normalized to empty string.
# ---------------------------------------------------------------------------
class TestMissingFinishReasonNeverPasses:
    def test_missing_finish_reason_expected_empty_fails(self):
        # Expected finish_reason="" with actual None: must not pass.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"finish_reason": ""}, mandatory=True)
        assert _outcome(crit, _result(finish_reason=None)) == VerificationOutcome.FAILED

    def test_missing_finish_reason_expected_stop_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"finish_reason": "stop"}, mandatory=True)
        assert _outcome(crit, _result(finish_reason=None)) == VerificationOutcome.FAILED

    def test_finish_reason_empty_string_actual_passes(self):
        # Both empty string: valid pass.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"finish_reason": ""}, mandatory=True)
        assert _outcome(crit, _result(finish_reason="")) == VerificationOutcome.PASSED


# ---------------------------------------------------------------------------
# P0: Empty expected tool-call list vs missing/null actual tool-call evidence.
# ---------------------------------------------------------------------------
class TestEmptyToolCallListSemantics:
    def test_empty_expected_list_missing_actual_fails(self):
        # Expected [] with actual None: must not pass (missing evidence).
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": []}, mandatory=True)
        assert _outcome(crit, _result(tool_calls=None)) == VerificationOutcome.FAILED

    def test_empty_expected_list_empty_actual_passes(self):
        # Expected [] with actual []: valid pass.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": []}, mandatory=True)
        assert _outcome(crit, _result(tool_calls=[])) == VerificationOutcome.PASSED

    def test_nonempty_expected_list_missing_actual_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        assert _outcome(crit, _result(tool_calls=None)) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Tool-call arguments: JSON-string parsing (OpenAI-compatible format).
# ---------------------------------------------------------------------------
class TestJsonStringToolArgs:
    def test_correct_json_string_args(self):
        # OpenAI-compatible: arguments is a JSON string.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_json_string_mismatched_args(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "world"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_malformed_json_args_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"'}}])  # Malformed JSON
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_missing_json_string_args_fails(self):
        # Expected args, but actual arguments is None.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": None}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_json_string_non_object_fails(self):
        # JSON string parses to a list, not a dict.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '["not", "an", "object"]'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_dict_args_compatibility(self):
        # Already-normalized dict arguments still work.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": {"q": "hello", "extra": "ignored"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_json_string_missing_required_arg_fails(self):
        # JSON string parses to a dict missing the required key.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello", "limit": 10}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"}'}}])  # Missing "limit"
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_json_string_extra_args_ok(self):
        # JSON string with extra args beyond expected: pass.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello", "extra": "ignored"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_name_only_json_string_args(self):
        # Name-only expectation: JSON string args are ignored.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED


# ---------------------------------------------------------------------------
# Existing valid AUTO string acceptance remains green (no regression).
# ---------------------------------------------------------------------------
class TestAutoStringAcceptanceGreen:
    def test_matching_string_passes(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="mock-ok")) == VerificationOutcome.PASSED

    def test_whitespace_tolerant_match_passes(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="  mock-ok ")) == VerificationOutcome.PASSED

    def test_mismatched_string_fails(self):
        crit = AcceptanceCriterion("c1", "d", VerificationType.AUTO,
                                   expected_result="mock-ok", mandatory=True)
        assert _outcome(crit, _result(content="something-else")) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Malformed actual tool-call structures must fail, never silently match.
# ---------------------------------------------------------------------------
class TestMalformedActualToolCall:
    def test_non_dict_actual_element_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=["search"])  # Not a tool-call dict.
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_non_dict_actual_element_dict_expected_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=["not-a-dict"])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_missing_function_key_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[{}])  # No "function" key at all.
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_missing_function_name_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[{"function": {"arguments": "{}"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_missing_arguments_key_fails(self):
        # Expected dict has an "arguments" key; actual call has no
        # arguments key at all. Must fail, not be treated as {}.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_json_null_arguments_fails(self):
        # JSON string parsing to null is not a valid argument object.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": "null"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_empty_expected_args_missing_actual_args_fails(self):
        # Conservative policy: if the expected contract contains an
        # "arguments" key, the actual call must carry a valid argument
        # payload, even when no specific arguments are required.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": None}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Malformed actual function structures: must fail deterministically,
# never raise, never PASS.
# ---------------------------------------------------------------------------
class TestMalformedFunctionStructure:
    @pytest.mark.parametrize("function_value", [
        pytest.param("malformed", id="function-is-string"),
        pytest.param(["unexpected"], id="function-is-list"),
        pytest.param(None, id="function-is-null"),
    ])
    def test_malformed_function_never_passes_or_raises(self,
                                                       function_value):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[{"function": function_value}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    @pytest.mark.parametrize("name_value", [
        pytest.param("", id="name-empty"),
        pytest.param("   ", id="name-whitespace-only"),
    ])
    def test_invalid_actual_name_fails(self, name_value):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": ["search"]}, mandatory=True)
        actual = _result(tool_calls=[{"function": {"name": name_value}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# Expected-side validation: invalid names, missing/unsupported keys,
# unsupported argument types, and invalid list entries all fail closed.
# ---------------------------------------------------------------------------
class TestExpectedNameAndShapeValidation:
    @pytest.mark.parametrize("expected_name", [
        pytest.param("", id="expected-empty"),
        pytest.param("   ", id="expected-whitespace-only"),
    ])
    def test_invalid_expected_name_only_fails(self, expected_name):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [expected_name]}, mandatory=True)
        actual = _result(tool_calls=[{"function": {"name": "search"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_expected_dict_without_arguments_fails(self):
        # The documented contract requires explicit name AND arguments on
        # dictionary expectations; there is no implicit name-only dict.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [{"name": "search"}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": "{}"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_expected_dict_unsupported_key_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"},
                 "extra": 1}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    @pytest.mark.parametrize("bad_args", [
        pytest.param(None, id="args-none"),
        pytest.param("q", id="args-string"),
        pytest.param(7, id="args-integer"),
        pytest.param(True, id="args-boolean"),
    ])
    def test_expected_dict_unsupported_argument_type_fails(self, bad_args):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": bad_args}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": "{}"}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    @pytest.mark.parametrize("bad_entry", [
        pytest.param("", id="entry-empty"),
        pytest.param("  ", id="entry-whitespace"),
        pytest.param(None, id="entry-none"),
        pytest.param(123, id="entry-integer"),
    ])
    def test_expected_arg_list_invalid_entry_fails(self, bad_entry):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": [bad_entry, "q"]}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello"}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# P0: Type-aware JSON argument comparison.
#
# Python equality treats booleans as integers (True == 1, False == 0), so
# the acceptance path must never let a JSON boolean match a JSON number
# (or vice versa). These tests drive the real acceptance path through
# _evaluate_criteria -> _compare_structured -> _compare_tool_call, using
# OpenAI-compatible JSON-string arguments so the parsing path is exercised.
# ---------------------------------------------------------------------------
class TestTypeAwareJsonArgumentComparison:
    def test_expected_number_actual_boolean_true_fails(self):
        # Expected numeric 1, actual JSON boolean true -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": 1}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": true}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_expected_boolean_true_actual_number_fails(self):
        # Expected boolean true, actual numeric 1 -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": True}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": 1}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_expected_number_zero_actual_boolean_false_fails(self):
        # Expected numeric 0, actual JSON boolean false -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": 0}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": false}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_expected_boolean_false_actual_number_zero_fails(self):
        # Expected boolean false, actual numeric 0 -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": False}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": 0}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_nested_dict_boolean_vs_number_fails(self):
        # Nested dict with a boolean-vs-number mismatch -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"meta": {"ok": 1}}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"meta": {"ok": true}}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_nested_array_boolean_vs_number_fails(self):
        # Nested array with a boolean-vs-number mismatch -> FAILED.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"ids": [1, 2]}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"ids": [true, 2]}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_same_type_nested_json_passes(self):
        # Correct same-type nested JSON values -> PASS. Expected count=2
        # (int) vs actual count=2.0 (float) is a valid numeric match;
        # nested array and boolean match by exact type.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {
                    "meta": {"ok": True, "count": 2, "ids": [1, 2]}}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"meta": {"ok": true, "count": 2.0,'
                                        ' "ids": [1, 2], "extra": "x"}}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_same_number_int_float_passes(self):
        # 1 and 1.0 are equivalent JSON numbers -> PASS.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"n": 1}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": '{"n": 1.0}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_same_boolean_passes(self):
        # true vs true (same type) -> PASS.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": True}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": true}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    @pytest.mark.parametrize("function_value", [
        pytest.param("search", id="function-is-string"),
        pytest.param(["search"], id="function-is-list"),
        pytest.param(None, id="function-is-null"),
    ])
    def test_malformed_function_dict_expected_fails_no_exception(
            self, function_value):
        # Malformed actual function structure with a dict-shaped
        # expectation -> FAILED without raising.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[{"function": function_value}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED


# ---------------------------------------------------------------------------
# P0: JSON validity of the entire actual argument payload.
#
# Actual tool arguments must be valid JSON-compatible data before subset
# comparison, including surplus keys not present in the expected subset.
# Non-standard numeric constants (NaN, Infinity, -Infinity), non-string
# keys, and unsupported nested values (tuples, sets, non-finite floats)
# must never pass. These tests drive the real acceptance path through
# _evaluate_criteria -> _compare_structured -> _compare_tool_call.
# ---------------------------------------------------------------------------
class TestJsonArgumentValidation:
    def test_surplus_key_nan_fails(self):
        # expected_args={} with actual '{"unused": NaN}' must fail: a
        # surplus key cannot bypass JSON validation.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"unused": NaN}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_surplus_key_infinity_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"unused": Infinity}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_surplus_key_neg_infinity_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"unused": -Infinity}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_nested_nonstandard_constant_fails(self):
        # NaN nested inside a matched key must fail.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"meta": {"x": 1}}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"meta": {"x": NaN}}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_surplus_key_valid_passes(self):
        # A valid JSON surplus key is allowed (subset policy).
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"q": "hello"}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"q": "hello", "unused": 1}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_normalized_dict_non_string_key_fails(self):
        # Already-normalized dict with a non-string key must fail.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {1: "x"}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_normalized_dict_tuple_value_fails(self):
        # Already-normalized dict with an unsupported tuple value.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"a": (1, 2)}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_normalized_dict_set_value_fails(self):
        # Already-normalized dict with an unsupported set value.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"a": {1, 2}}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    @pytest.mark.parametrize("bad_float", [
        pytest.param(float("nan"), id="nan"),
        pytest.param(float("inf"), id="positive-infinity"),
        pytest.param(float("-inf"), id="negative-infinity"),
    ])
    def test_normalized_dict_nonfinite_float_fails(self, bad_float):
        # Already-normalized dict with a non-finite float value.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": {"a": bad_float}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_large_integer_passes_without_overflow(self):
        # Very large integer (exceeds 10**400) must not raise OverflowError.
        big = 10**400 + 7
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"n": big}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"n": big}}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_large_negative_integer_passes(self):
        big = -(10**400)
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"n": big}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"n": big}}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_large_integer_mismatch_fails_without_overflow(self):
        # Large-integer comparison must not raise and must fail on mismatch.
        big = 10**400
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"n": big}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search", "arguments": {"n": big + 1}}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_nested_boolean_vs_integer_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"meta": {"ok": True}}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"meta": {"ok": 1}}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_top_level_boolean_vs_integer_fails(self):
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"flag": False}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"flag": 0}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED

    def test_valid_json_nested_structure_passes(self):
        # Valid nested JSON with mixed types passes (subset, extra keys).
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {
                    "meta": {"ok": True, "count": 2, "ids": [1, 2],
                             "name": "x", "none": None}}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"meta": {"ok": true, "count": 2,'
                                        ' "ids": [1, 2], "name": "x",'
                                        ' "none": null, "extra": 3}}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.PASSED

    def test_existing_array_ordering_still_enforced(self):
        # Nested arrays require matching order; swapped order fails.
        crit = AcceptanceCriterion(
            "c1", "d", VerificationType.AUTO,
            expected_result={"tool_calls": [
                {"name": "search", "arguments": {"ids": [1, 2]}}]},
            mandatory=True)
        actual = _result(tool_calls=[
            {"function": {"name": "search",
                          "arguments": '{"ids": [2, 1]}'}}])
        assert _outcome(crit, actual) == VerificationOutcome.FAILED
