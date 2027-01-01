"""Prepared alternate modes must not borrow another mode's tool qualification."""

import pytest

from router.registry import managed_evidence


def _one_shot_route():
    return {
        "model_id": "mode-scoped-route",
        "provider": "sealion",
        "usage_mode": "active",
        "enabled": True,
        "managed_worker": True,
        "verification_status": "verified",
        "shared_quota_group": "mode-scoped-pool",
        "verified_method": "ONE_SHOT",
        "verified_capability": "ONE_SHOT_TEXT",
        "evidence_source": "fixture:bounded",
        "tool_calling": True,
        "method_evidence": {
            "AGENTIC": {
                "capability": "ROUTINE_CODING",
                "source": "fixture:agentic",
            }
        },
    }


def test_alternate_agentic_mode_cannot_inherit_primary_tool_qualification():
    evidence = managed_evidence(_one_shot_route(), mode="AGENTIC")

    assert evidence is not None
    assert (evidence.capability_group, evidence.task_class, evidence.adapter) == (
        "ROUTINE_CODING", "coding", "AGENTIC"
    )
    assert evidence.evidence_source == "fixture:agentic"
    assert evidence.tool_calling == "UNVERIFIED"


@pytest.mark.parametrize("primary_tools", [True, False, None])
@pytest.mark.parametrize("mode_tools", [True, False, None, "VERIFIED", 1])
def test_alternate_agentic_tools_require_explicit_mode_local_boolean(
    primary_tools, mode_tools
):
    row = _one_shot_route()
    row["tool_calling"] = primary_tools
    row["method_evidence"]["AGENTIC"]["tool_calling"] = mode_tools

    evidence = managed_evidence(row, mode="AGENTIC")

    assert evidence.tool_calling == ("VERIFIED" if mode_tools is True else "UNVERIFIED")


def test_primary_agentic_retains_its_own_tool_qualification():
    row = _one_shot_route()
    row.update(verified_method="AGENTIC", verified_capability="ROUTINE_CODING")

    evidence = managed_evidence(row, mode="AGENTIC")

    assert evidence.tool_calling == "VERIFIED"
    assert evidence.evidence_source == "fixture:bounded"


def test_alternate_one_shot_does_not_gain_agentic_tools():
    row = _one_shot_route()
    row.update(verified_method="AGENTIC", verified_capability="ROUTINE_CODING")
    row["method_evidence"] = {
        "ONE_SHOT": {
            "capability": "ONE_SHOT_TEXT",
            "source": "fixture:one-shot",
            "tool_calling": True,
        }
    }

    evidence = managed_evidence(row, mode="ONE_SHOT")

    assert (evidence.capability_group, evidence.task_class, evidence.adapter) == (
        "ONE_SHOT_TEXT", "consultation", "ONE_SHOT"
    )
    assert evidence.tool_calling == "UNVERIFIED"
