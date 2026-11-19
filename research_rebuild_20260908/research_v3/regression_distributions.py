"""Outward critical values for matched fixed-design Gaussian WLS ellipsoids.

Rank six uses an integer-parameter beta tail; its even residual degrees use
the Erlang tail. Rank one uses the existing outward Student and odd chi-square
CDFs. SciPy proposes rational candidates only. No response or simulator is
read, and unverified candidates are never returned.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
from math import ceil, floor

from .certified_numeric import Interval, normal_cdf_interval
from .budget_distributions import (
    student_cdf_interval,
    chi_square_cdf_interval as _odd_chi_square_cdf_interval,
)

SUPPORTED_DEGREES = {6: (54, 234, 954), 1: (59, 239, 959)}
Z_PLUS = F(1281551565545, 10**12)
ELLIPSOID_TARGET = F(39, 40)
STUDENT_TARGET = F(79, 80)
TAIL_ERROR = F(1, 40)


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) is int or isinstance(value, (str, Decimal)):
        return F(value)
    raise TypeError("Use Fraction, integer, decimal string or Decimal, not float")


def _validate(degrees, regression_rank):
    if type(regression_rank) is not int or regression_rank not in SUPPORTED_DEGREES:
        raise ValueError("Only predeclared regression ranks one and six are supported")
    if type(degrees) is not int or degrees not in SUPPORTED_DEGREES[regression_rank]:
        raise ValueError("Residual degrees must match the predeclared rank and budget")
    return degrees, regression_rank


def _probability(value):
    return Interval(max(Decimal(0), value.lo), min(Decimal(1), value.hi))


def _serial(value):
    return [str(value.lo), str(value.hi)]


def _power(value, exponent):
    """Positive integer power by outward multiplication, without logarithms."""
    result = Interval.point(1)
    while exponent:
        if exponent & 1:
            result = result * value
        exponent //= 2
        if exponent:
            value = value * value
    return result


@lru_cache(maxsize=256)
def _f6_point(value, degrees):
    if value == 0:
        return Interval.point(0)
    b = degrees // 2
    y = 6*value/(6*value+degrees)
    r = 1-y
    polynomial = 1+b*y+F(b*(b+1), 2)*y*y
    # For Y~Beta(3,b), P(Y>y)=(1-y)^b(1+b*y+b(b+1)y^2/2).
    tail = _power(Interval.point(r), b)*Interval.point(polynomial)
    return _probability(1-tail)


def f6_cdf_interval(value, degrees):
    """Enclose the F(6,degrees) CDF for every supplied argument."""
    degrees, _ = _validate(degrees, 6)
    value = value if isinstance(value, Interval) else Interval.point(_exact(value))
    if value.lo < 0:
        raise ValueError("F arguments must be nonnegative")
    return Interval(_f6_point(F(value.lo), degrees).lo,
                    _f6_point(F(value.hi), degrees).hi)


@lru_cache(maxsize=256)
def _even_chi_square_point(value, degrees):
    if value == 0:
        return Interval.point(0)
    half = Interval.point(value)/2
    term = (-half).exp()
    tail = term
    # Scaled positive Erlang terms avoid a huge polynomial followed by exp.
    for j in range(1, degrees//2):
        term = term*half/j
        tail = tail+term
    return _probability(1-tail)


def chi_square_cdf_interval(value, degrees):
    """Outward chi-square CDF for the six predeclared residual degrees."""
    if type(degrees) is not int:
        raise ValueError("Residual degrees must be an integer")
    if degrees in SUPPORTED_DEGREES[1]:
        return _odd_chi_square_cdf_interval(value, degrees)
    _validate(degrees, 6)
    value = value if isinstance(value, Interval) else Interval.point(_exact(value))
    if value.lo < 0:
        raise ValueError("Chi-square arguments must be nonnegative")
    return Interval(_even_chi_square_point(F(value.lo), degrees).lo,
                    _even_chi_square_point(F(value.hi), degrees).hi)


@lru_cache(maxsize=6)
def _critical_values_cached(degrees, regression_rank):
    from scipy.stats import chi2, f, t

    scale = 10**8
    chi = F(floor(float(chi2.ppf(.025, degrees))*scale)-1, scale)
    if regression_rank == 6:
        critical = F(ceil(float(f.ppf(.975, 6, degrees))*scale)+1, scale)
        k = 6*critical
        reference_cdf = f6_cdf_interval(critical, degrees)
        coverage = reference_cdf
    else:
        critical = F(ceil(float(t.ppf(.9875, degrees))*scale)+1, scale)
        k = critical*critical
        reference_cdf = student_cdf_interval(critical, degrees)
        coverage = _probability(2*reference_cdf-1)
    chi_cdf = chi_square_cdf_interval(chi, degrees)
    z_cdf = normal_cdf_interval(Interval.point(Z_PLUS))
    if (F(coverage.lo) < ELLIPSOID_TARGET or F(chi_cdf.hi) > TAIL_ERROR
            or F(z_cdf.lo) < F(9, 10)):
        raise ArithmeticError("Candidate critical values failed outward probability checks")
    return critical, k, chi, reference_cdf, coverage, chi_cdf, z_cdf


def critical_values(degrees, regression_rank=6):
    """Fresh JSON-ready .975 WLS ellipsoid and .025 variance criticals.

    Let W be the weighted residual sum of squares and nu=degrees. The
    ellipsoid is (b-bhat)'M(b-bhat)<=k*W/nu. Rank one has k=t(.9875)^2;
    rank six has k=6*F(6,nu)(.975). This is a single fixed-look assertion.
    """
    degrees, regression_rank = _validate(degrees, regression_rank)
    critical, k, chi, cdf, coverage, ccdf, zcdf = _critical_values_cached(
        degrees, regression_rank)
    result = {
        "degrees": degrees, "sample_size": degrees+regression_rank,
        "regression_rank": regression_rank,
        "ellipsoid_coefficient_upper": str(k),
        "ellipsoid_coverage_interval": _serial(coverage),
        "chi_square_lower": str(chi), "chi_square_cdf_interval": _serial(ccdf),
        "z_plus": str(Z_PLUS), "z_plus_cdf_interval": _serial(zcdf),
        "mean_error": str(TAIL_ERROR), "variance_error": str(TAIL_ERROR),
        "total_error": "1/20", "fixed_look_total_error": "1/20",
        "candidate_rule": "SciPy candidate only: outward 1e-8 grid plus one extra grid step",
        "scope": "fixed response-independent full-rank design; one prescribed sample size",
        "verified": True,
    }
    if regression_rank == 6:
        result.update(f_upper=str(critical), f_cdf_interval=_serial(cdf))
    else:
        result.update(student_two_sided_upper=str(critical), student_cdf_interval=_serial(cdf))
    return result
