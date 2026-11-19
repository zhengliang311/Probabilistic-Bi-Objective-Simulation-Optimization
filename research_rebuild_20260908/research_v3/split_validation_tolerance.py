"""Reliable pointwise tolerance constants shared across public lambda intervals.

The fixed validation design has 2343 observations and six coefficients.  Each
constant covers a point selected independently of those observations; at most
three such points use Bonferroni error 1/60 each.  Sharing a constant across
lambda values does not assert simultaneous coverage of all design points.
No response, simulator, or random draw is accessed.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
import heapq
from math import ceil, isqrt

from .budget_distributions import _chi_square_point
from .certified_numeric import Interval, normal_cdf_interval

DEGREES = 2337
TARGET = F(59, 60)
PADDINGS = (F(1, 50), F(1, 20), F(1, 10))


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) is int or isinstance(value, (str, Decimal)):
        return F(value)
    raise TypeError('Use exact rational inputs, not floats')


def _parameters(a, b, critical):
    a, b, critical = map(_exact, (a, b, critical))
    if not 0 <= a <= b or critical < 0:
        raise ValueError('Require 0 <= a <= b and a nonnegative critical value')
    return a, b, critical


def lambda_bin(noncentrality_squared):
    """Return the exact integer bin containing sqrt(noncentrality_squared)."""
    squared = _exact(noncentrality_squared)
    if squared < 0:
        raise ValueError('Noncentrality squared must be nonnegative')
    left = isqrt(squared.numerator // squared.denominator)
    return left, left + 1


def conditional_argument(q, a, b, critical):
    """Enclose the normal cutoff for sup_{lambda in [a,b]} W_lambda.

    W_lambda=(Z+lambda*(1-R))/R.  Its supremum uses b when R<1 and
    a when R>=1.  Both cutoff branches meet at critical when q=degrees.
    """
    a, b, critical = _parameters(a, b, critical)
    q = _exact(q)
    if q < 0:
        raise ValueError('The chi-square argument must be nonnegative')
    if q == DEGREES:
        return Interval.point(critical)
    endpoint = b if q < DEGREES else a
    return (critical + endpoint) * Interval.point(q / DEGREES).sqrt() - endpoint


def centered_cdf_enclosure(a, b, critical, *, max_bins=8192, target=TARGET):
    """Bound P(sup W_lambda <= critical) by monotone positive bin sums.

    The finite interval is [nu/4,4*nu].  Both omitted tails have lower
    contribution zero and explicit chi-square probability upper bounds.
    The existing odd-degree chi-square point cache is shared across calls.
    """
    a, b, critical = _parameters(a, b, critical)
    target = _exact(target)
    if not 0 < target < 1 or type(max_bins) is not int or max_bins < 1:
        raise ValueError('Require a probability target and positive integer bin limit')
    qlo, qhi = F(DEGREES, 4), F(4 * DEGREES)
    lower_tail = F(_chi_square_point(qlo, DEGREES).hi)
    upper_tail = F((1 - _chi_square_point(qhi, DEGREES)).hi)
    tail_upper = lower_tail + upper_tail
    normal_values = {}

    def normal_at(q):
        if q not in normal_values:
            normal_values[q] = normal_cdf_interval(conditional_argument(q, a, b, critical))
        return normal_values[q]

    def cell(left, right):
        raw_mass = _chi_square_point(right, DEGREES) - _chi_square_point(left, DEGREES)
        mass_lo, mass_hi = max(F(0), F(raw_mass.lo)), min(F(1), F(raw_mass.hi))
        if mass_lo > mass_hi:
            raise ArithmeticError('Chi-square mass enclosure contradicts probability range')
        lower = mass_lo * F(normal_at(left).lo)
        upper = mass_hi * F(normal_at(right).hi)
        return left, right, lower, upper

    first = cell(qlo, qhi)
    leaves, heap = {0: first}, [(-(first[3] - first[2]), 0)]
    lower, upper = first[2], first[3] + tail_upper
    serial = 0
    while lower < target <= upper and len(leaves) < max_bins:
        _, chosen = heapq.heappop(heap)
        left, right, old_lower, old_upper = leaves.pop(chosen)
        middle = (left + right) / 2
        children = (cell(left, middle), cell(middle, right))
        lower -= old_lower
        upper -= old_upper
        for child in children:
            serial += 1
            leaves[serial] = child
            heapq.heappush(heap, (-(child[3] - child[2]), serial))
            lower += child[2]
            upper += child[3]
    lower, upper = max(F(0), lower), min(F(1), upper)
    return {
        'degrees': DEGREES, 'a': str(a), 'b': str(b),
        'critical_upper_exact': str(critical), 'target': str(target),
        'cdf_lower': str(lower), 'cdf_upper': str(upper),
        'cdf_interval': [str(lower), str(upper)],
        'verified': lower >= target, 'proved_below_target': upper < target,
        'bins': len(leaves), 'max_bins': max_bins,
        'domain': [str(qlo), str(qhi)],
        'omitted_tail_lower': '0', 'omitted_tail_upper_exact': str(tail_upper),
        'lower_tail_mass_upper_exact': str(lower_tail),
        'upper_tail_mass_upper_exact': str(upper_tail),
        'method': 'monotone centered-lambda normal/chi-square bin sums with explicit tails',
    }


def calibrate_bin(a, b, *, max_bins=8192, paddings=PADDINGS):
    """Return a verified shared upper constant, retaining every attempted pad.

    Endpoint noncentral-t inverses only propose candidates.  They do not
    establish either the interval-supremum quantile or a quantile error bound.
    """
    from scipy.stats import nct

    a, b, _ = _parameters(a, b, 0)
    proposal = max(float(nct.ppf(float(TARGET), DEGREES, float(endpoint))) - float(endpoint)
                   for endpoint in (a, b))
    base = F(ceil(proposal * 10**8), 10**8)
    attempts = []
    for padding in paddings:
        padding = _exact(padding)
        if padding <= 0:
            raise ValueError('Candidate paddings must be positive')
        result = centered_cdf_enclosure(a, b, base + padding, max_bins=max_bins)
        attempts.append({
            'padding_exact': str(padding),
            'critical_upper_exact': result['critical_upper_exact'],
            'cdf_interval': result['cdf_interval'], 'bins': result['bins'],
            'verified': result['verified'],
            'proved_below_target': result['proved_below_target'],
        })
        if result['verified']:
            result.update({
                'candidate_base_exact': str(base), 'padding_exact': str(padding),
                'candidate_rule': 'max endpoint (nct.ppf(59/60)-lambda), upward 1e-8 grid, fixed padding',
                'attempts': attempts,
                'coverage_scope': 'At least 59/60 pointwise coverage, conditional on independent selection; at most three points give at least .95 by Bonferroni.',
                'quantile_scope': 'A reliable upper constant; no exact minimum or quantile-bracket precision is asserted.',
            })
            return result
    error = ArithmeticError('No shared lambda-bin candidate passed the reliable CDF comparison')
    error.attempts = attempts
    raise error
