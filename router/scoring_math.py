"""Dependency-free arithmetic for frozen MI v1.0 §§7/9; no execution authority.

None means UNKNOWN. Statistical functions assume independent comparable valid
observations; the assessment layer must separately establish those assumptions.
CP uses beta-CDF inversion (continued fraction + bisection), not a normal/Wilson
approximation. Floating point evaluation is not symbolic exact arithmetic.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

Interval = tuple[float, float] | None


def _alpha(alpha: float) -> None:
    if not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between zero and one")


def _count(n: int) -> None:
    if type(n) is not int or n < 0:
        raise ValueError("count must be a nonnegative integer")


def _fraction(a: float, b: float, x: float) -> float:
    # Modified Lentz continued fraction for the incomplete beta function.
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1 / d
    h = d
    for m in range(1, 10001):
        aa = m * (b - m) * x / ((qam + 2 * m) * (a + 2 * m))
        d = 1 + aa * d
        c = 1 + aa / c
        if abs(d) < tiny:
            d = tiny
        if abs(c) < tiny:
            c = tiny
        d = 1 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + 2 * m) * (qap + 2 * m))
        d = 1 + aa * d
        c = 1 + aa / c
        if abs(d) < tiny:
            d = tiny
        if abs(c) < tiny:
            c = tiny
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 3e-14:
            return h
    raise ArithmeticError("incomplete beta did not converge")


def regularized_beta(x: float, a: float, b: float) -> float:
    if (
        not all(math.isfinite(v) for v in (x, a, b))
        or a <= 0
        or b <= 0
        or not 0 <= x <= 1
    ):
        raise ValueError("invalid beta arguments")
    if x in (0, 1):
        return x
    front = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log1p(-x)
    )
    if x < (a + 1) / (a + b + 2):
        return min(1.0, max(0.0, front * _fraction(a, b, x) / a))
    return min(1.0, max(0.0, 1 - front * _fraction(b, a, 1 - x) / b))


def beta_quantile(q: float, a: float, b: float) -> float:
    _alpha(q)
    lo, hi = 0.0, 1.0
    for _ in range(160):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        if regularized_beta(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def binomial_bounds(x: int, n: int, alpha: float) -> Interval:
    """Each endpoint has one-sided tail error alpha; joint error <=2*alpha."""
    _count(x)
    _count(n)
    _alpha(alpha)
    if x > n:
        raise ValueError("successes exceed observations")
    if n == 0:
        return None
    lo = (
        0.0
        if x == 0
        else (alpha ** (1 / n) if x == n else beta_quantile(alpha, x, n - x + 1))
    )
    hi = (
        1.0
        if x == n
        else (
            -math.expm1(math.log(alpha) / n)
            if x == 0
            else beta_quantile(1 - alpha, x + 1, n - x)
        )
    )
    return lo, hi


def all_success_sample(p_min: float, alpha: float) -> int:
    _alpha(alpha)
    _alpha(p_min)
    return math.ceil(math.log(alpha) / math.log(p_min))


def bonferroni(alpha: float, bounds: int) -> float:
    _alpha(alpha)
    _count(bounds)
    if not bounds:
        raise ValueError("family must contain bounds")
    return alpha / bounds


def sensitivity(x: int, f: int, u: int) -> Interval:
    for n in (x, f, u):
        _count(n)
    total = x + f + u
    return (x / total, (x + u) / total) if total else None


def hoeffding(
    values: Sequence[float], a: float, b: float, alpha: float, *, sides: int = 2
) -> Interval:
    _alpha(alpha)
    if not math.isfinite(a) or not math.isfinite(b) or a >= b or sides not in (1, 2):
        raise ValueError("invalid bounds or sidedness")
    if any(not math.isfinite(v) or not a <= v <= b for v in values):
        raise ValueError("observation outside declared bounds")
    if not values:
        return None
    h = (b - a) * math.sqrt(math.log(sides / alpha) / (2 * len(values)))
    mean = math.fsum(values) / len(values)
    return max(a, mean - h), min(b, mean + h)


def normalize(x: float | None, good: float | None, poor: float | None) -> float | None:
    if x is None or good is None or poor is None:
        return None
    if (
        math.isnan(x)
        or x < 0
        or not math.isfinite(good)
        or not math.isfinite(poor)
        or not 0 < good < poor
    ):
        return None
    if x <= good:
        return 100.0
    if x >= poor:
        return 0.0
    return 100 * math.log(poor / x) / math.log(poor / good)


def normalized_interval(
    interval: Interval, good: float | None, poor: float | None
) -> Interval:
    if interval is None:
        return None
    lo = normalize(interval[1], good, poor)
    hi = normalize(interval[0], good, poor)
    return None if lo is None or hi is None else (lo, hi)


def nearest_rank(values: Sequence[float], p: float) -> float | None:
    _alpha(p)
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("latencies must be finite nonnegative measurements")
    return sorted(values)[math.ceil(p * len(values)) - 1] if values else None


def _binomial_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return regularized_beta(1 - p, n - k, k + 1)


def quantile_interval(values: Sequence[float], p: float, alpha: float) -> Interval:
    """Equal-tail order-statistic CI; rank 0/n+1 maps to 0/+infinity.

    Select largest l with Pr[K<l]<=alpha/2 and smallest u with
    Pr[K>=u]<=alpha/2, K~Binomial(n,p). Conservative for ties.
    """
    _alpha(alpha)
    nearest_rank(values, p)  # validate domain even for empty evidence
    if not values:
        return None
    data = sorted(values)
    n = len(data)

    def first_cdf_at_least(target: float) -> int:
        low, high = 0, n
        while low < high:
            mid = (low + high) // 2
            if _binomial_cdf(mid, n, p) >= target:
                high = mid
            else:
                low = mid + 1
        return low

    # l-1 must be the largest k with CDF(k)<=tail.
    l = first_cdf_at_least(alpha / 2)
    if _binomial_cdf(l, n, p) <= alpha / 2:
        l += 1
    u = first_cdf_at_least(1 - alpha / 2) + 1
    return (0.0 if l == 0 else data[l - 1], math.inf if u > n else data[u - 1])


def resource_ratio(costs: Sequence[float | None], accepted: int) -> float | None:
    _count(accepted)
    if accepted > len(costs):
        raise ValueError("accepted count exceeds submitted count")
    if any(v is not None and (not math.isfinite(v) or v < 0) for v in costs):
        raise ValueError("invalid resource measurement")
    if not accepted or any(v is None for v in costs):
        return None
    return math.fsum(v for v in costs if v is not None) / accepted


def ratio_interval(cost: Interval, acceptance: Interval) -> Interval:
    if cost is None or acceptance is None:
        return None
    cl, cu = cost
    pl, pu = acceptance
    if not 0 <= cl <= cu or not 0 <= pl <= pu <= 1:
        raise ValueError("invalid ratio intervals")
    if pu == 0:
        return None
    return cl / pu, math.inf if pl == 0 else cu / pl
