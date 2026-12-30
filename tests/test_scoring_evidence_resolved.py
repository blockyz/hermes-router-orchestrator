"""Reviewed SYNTHETIC evidence cannot resolve missing identity or scope."""

import pytest
from test_scoring_evidence import bundle
from test_scoring_evidence_more import reviewed

from router.scoring_evidence import assess_evidence


@pytest.mark.parametrize("field", ["route", "model_revision", "acceptance_method", "subtype"])
@pytest.mark.parametrize("value", [None, "", "   ", "UNKNOWN", " unknown ", 17])
def test_review_does_not_resolve_missing_identity_fingerprint_or_scope(field, value):
    data = bundle(1000)
    snapshot = data["snapshots"][0]
    candidate = snapshot["candidates"][0]
    if field == "route":
        candidate[field] = data["inventory"][0][field] = value
    elif field == "model_revision":
        candidate["fingerprint"][field] = data["inventory"][0][field] = value
    elif field == "subtype":
        snapshot["profile"][field] = candidate["profile"][field] = value
    else:
        candidate["fingerprint"][field] = value
    try:
        result = assess_evidence(data, trusted_review=reviewed(data))
    except ValueError:
        return  # Invalid input may be rejected before a matrix is published.
    assert result["reports"][0]["assessments"][0]["qualification"] == "INDETERMINATE"
    assert result["validation"][0]["reasons"]
