"""Deterministic reference checks; fixtures are not actual model assessments."""

import math

import pytest

from router import scoring_math as sm


def test_exact_binomial_reference_and_boundaries():
    assert sm.binomial_bounds(7, 7, 0.05) == pytest.approx((0.6518363448688391, 1))
    # R qbeta(.05,3,8), qbeta(.95,4,7), independently tabulated CP references.
    assert sm.binomial_bounds(3, 10, 0.05) == pytest.approx(
        (0.08726443391415, 0.60662421610541)
    )
    assert sm.binomial_bounds(0, 10, 0.05) == pytest.approx((0, 1 - 0.05**0.1))
    assert sm.binomial_bounds(0, 0, 0.05) is None
    assert sm.all_success_sample(0.95, 0.05) == 59
    with pytest.raises(ValueError):
        sm.binomial_bounds(2, 1, 0.05)


def test_hoeffding_sidedness_missing_and_sensitivity():
    one = sm.hoeffding([50] * 100, 0, 100, 0.05, sides=1)
    two = sm.hoeffding([50] * 100, 0, 100, 0.05, sides=2)
    assert one == pytest.approx(
        (
            50 - 100 * math.sqrt(math.log(20) / 200),
            50 + 100 * math.sqrt(math.log(20) / 200),
        )
    )
    assert two[0] < one[0] < one[1] < two[1]
    assert sm.hoeffding([], 0, 100, 0.05) is None
    assert sm.sensitivity(3, 1, 1) == (0.6, 0.8)
    assert sm.sensitivity(0, 0, 0) is None
    assert sm.bonferroni(0.05, 10) == 0.005


def test_normalization_quantile_resource_uncertainty():
    assert sm.normalize(10, 1, 100) == pytest.approx(50)
    assert sm.normalize(-1, 1, 100) is None
    assert sm.normalize(0, None, 100) is None
    assert sm.normalize(math.inf, 1, 100) == 0
    assert sm.nearest_rank([1, 2, 3, 4], 0.5) == 2
    assert sm.quantile_interval([1, 2, 3], 0.95, 0.05) == (2, math.inf)
    assert sm.resource_ratio([10, 20, 30], 2) == 30
    assert sm.resource_ratio([10], 0) is None
    assert sm.ratio_interval((2, 4), (0, 0.8)) == (2.5, math.inf)
    assert sm.ratio_interval((2, 4), (0, 0)) is None


@pytest.mark.parametrize("n", [1, 2, 7, 25, 100, 1000])
def test_cp_tail_equations(n):
    for x in {0, n // 2, n}:
        lo, hi = sm.binomial_bounds(x, n, 0.01)
        assert 0 <= lo <= x / n <= hi <= 1
        if x:
            assert sm.regularized_beta(lo, x, n - x + 1) == pytest.approx(
                0.01, abs=2e-10
            )
        if x < n:
            assert sm.regularized_beta(hi, x + 1, n - x) == pytest.approx(
                0.99, abs=2e-10
            )
