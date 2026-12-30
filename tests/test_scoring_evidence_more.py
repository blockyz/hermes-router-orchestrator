"""SYNTHETIC external adjudication fixtures only."""

from test_scoring_evidence import bundle

from router.intelligence import query


def reviewed(data):
    from router.scoring_evidence import assess_evidence

    result = assess_evidence(data)
    return {
        "bundle_sha256": result["bundle_sha256"],
        "reviewer": "synthetic-test-reviewer",
        "source": "synthetic-adjudication-fixture",
        "reviewed_at": "2026-12-30",
        "assessments": {
            v["assessment_id"]: {
                "evidence_references": ["synthetic-fixture"],
                "independent": True,
                "valid": True,
                "representative": True,
                "role_evidence": True,
                "mode_evidence": True,
                "capabilities": {"contract": "VERIFIED"},
            }
            for v in result["validation"]
        },
    }


def test_external_review_is_digest_bound_and_not_json_authority():
    import pytest

    from router.scoring_evidence import assess_evidence

    data = bundle(1000)
    review = reviewed(data)
    result = assess_evidence(data, trusted_review=review)
    assert result["reports"][0]["assessments"][0]["qualification"] == "QUALIFIED"
    assert result["matrices"]["D"][0]["qualified_risk"] == ["LOW"]
    data["snapshots"][0]["candidates"][0]["observations"][0]["e2e"] = None
    with pytest.raises(ValueError, match="exact digest"):
        assess_evidence(data, trusted_review=review)
    data["trusted_review"] = reviewed(data)
    with pytest.raises(ValueError, match="bundle"):
        query("unused", {"assess_evidence": data})


def test_unknown_fingerprints_and_conflicts_block_even_external_review():
    from router.scoring_evidence import assess_evidence

    for mutation in ("missing", "conflict", "identity", "fact_conflict"):
        data = bundle(1000)
        c = data["snapshots"][0]["candidates"][0]
        if mutation == "missing":
            del c["fingerprint"]["acceptance_method"]
        elif mutation == "conflict":
            c["conflicts"] = [
                {"source": "synthetic-A", "value": 1},
                {"source": "synthetic-B", "value": 0},
            ]
        elif mutation == "identity":
            c["fingerprint"]["serving_configuration"] = "different-serving"
        else:
            data["inventory"][0]["facts"] = {
                "tool_call_support": [
                    {
                        "value": v,
                        "provenance": "OBSERVED",
                        "source": f"synthetic-{v}",
                        "observed_at": "2026-12-30",
                    }
                    for v in (True, False)
                ]
            }
        result = assess_evidence(data, trusted_review=reviewed(data))
        assert (
            result["reports"][0]["assessments"][0]["qualification"] == "INDETERMINATE"
        ), mutation
        if mutation == "fact_conflict":
            fact = result["matrices"]["C"][0]["facts"]["tool_call_support"]
            assert fact["status"] == "CONFLICTING" and len(fact["records"]) == 2


def test_matrix_d_retains_reviewed_capability_states():
    from router.scoring_evidence import assess_evidence

    data = bundle()
    result = assess_evidence(data, trusted_review=reviewed(data))
    assert result["matrices"]["D"][0]["capability_states"] == {"contract": "VERIFIED"}


def test_invalid_adjudication_cannot_turn_unsupported_assertion_into_failure():
    from router.scoring_evidence import assess_evidence

    data = bundle()
    data["snapshots"][0]["candidates"][0]["capabilities"]["contract"] = "UNSUPPORTED"
    review = reviewed(data)
    attestation = next(iter(review["assessments"].values()))
    attestation["capabilities"]["contract"] = "UNSUPPORTED"
    attestation["valid"] = False
    result = assess_evidence(data, trusted_review=review)
    assert result["reports"][0]["assessments"][0]["qualification"] == "INDETERMINATE"
