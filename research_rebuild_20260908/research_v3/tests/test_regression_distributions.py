"""Deterministic independent beta/gamma checks; no simulated responses."""
from decimal import Decimal
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3 import regression_distributions as subject
from research_v3.certified_numeric import Interval


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def _contains(interval, value):
    assert mp.mpf(str(interval.lo)) <= value <= mp.mpf(str(interval.hi))


@pytest.mark.parametrize("degrees", [54, 234, 954])
def test_integer_beta_tail_against_independent_regularized_beta(degrees):
    with mp.workdps(180):
        for point in (F(0), F(1, 10), F(1), F(5, 2), F(10)):
            y = 6*_mp(point)/(6*_mp(point)+degrees)
            reference = mp.betainc(3, mp.mpf(degrees)/2, 0, y, regularized=True)
            _contains(subject.f6_cdf_interval(point, degrees), reference)


@pytest.mark.parametrize("degrees", [54, 234, 954, 59, 239, 959])
def test_chi_square_positive_series_against_independent_gamma(degrees):
    with mp.workdps(180):
        for point in (F(0), F(degrees, 4), F(degrees), F(4*degrees)):
            reference = mp.gammainc(mp.mpf(degrees)/2, 0, _mp(point)/2, regularized=True)
            _contains(subject.chi_square_cdf_interval(point, degrees), reference)


@pytest.mark.parametrize("rank,degrees", [(6,54), (6,234), (6,954), (1,59), (1,239), (1,959)])
def test_all_six_critical_values_have_correct_direction(rank, degrees):
    result = subject.critical_values(degrees, regression_rank=rank)
    assert result["verified"]
    assert result["sample_size"] == rank+degrees
    assert result["mean_error"] == result["variance_error"] == "1/40"
    assert F(result["ellipsoid_coverage_interval"][0]) >= F(39, 40)
    assert F(result["chi_square_cdf_interval"][1]) <= F(1, 40)
    with mp.workdps(180):
        chi = _mp(result["chi_square_lower"])
        chi_ref = mp.gammainc(mp.mpf(degrees)/2, 0, chi/2, regularized=True)
        assert chi_ref <= mp.mpf(".025")
        _contains(Interval(*map(Decimal, result["chi_square_cdf_interval"])), chi_ref)
        k = F(result["ellipsoid_coefficient_upper"])
        if rank == 6:
            critical = F(result["f_upper"])
            assert k == 6*critical
            y = 6*_mp(critical)/(6*_mp(critical)+degrees)
            coverage = mp.betainc(3, mp.mpf(degrees)/2, 0, y, regularized=True)
        else:
            critical = F(result["student_two_sided_upper"])
            assert k == critical**2
            x = degrees/(degrees+_mp(critical)**2)
            student_cdf = 1-mp.betainc(mp.mpf(degrees)/2, mp.mpf(".5"), 0, x,
                                      regularized=True)/2
            assert student_cdf >= mp.mpf(".9875")
            coverage = 2*student_cdf-1
        assert coverage >= mp.mpf(".975")
        _contains(Interval(*map(Decimal, result["ellipsoid_coverage_interval"])), coverage)


def test_monotone_interval_extension_and_exact_zero():
    for degrees in (54, 234, 954):
        assert subject.f6_cdf_interval(0, degrees) == Interval.point(0)
        assert subject.chi_square_cdf_interval(0, degrees) == Interval.point(0)
        for function in (subject.f6_cdf_interval, subject.chi_square_cdf_interval):
            result = function(Interval(Decimal("1"), Decimal("3")), degrees)
            assert result.lo == function(1, degrees).lo
            assert result.hi == function(3, degrees).hi


@pytest.mark.parametrize("call", [
    lambda: subject.critical_values(59, 6),
    lambda: subject.critical_values(54, 1),
    lambda: subject.critical_values(54, True),
    lambda: subject.critical_values(54.0, 6),
    lambda: subject.f6_cdf_interval(-1, 54),
    lambda: subject.chi_square_cdf_interval(-1, 954),
    lambda: subject.f6_cdf_interval(2.5, 54),
    lambda: subject.chi_square_cdf_interval(2.5, 959),
])
def test_unsupported_or_ambiguous_inputs_fail(call):
    with pytest.raises((ValueError, TypeError)):
        call()


def test_returned_record_does_not_mutate_cached_certification():
    first = subject.critical_values(54)
    first["ellipsoid_coverage_interval"][0] = "0"
    first["verified"] = False
    second = subject.critical_values(54)
    assert second["verified"] and F(second["ellipsoid_coverage_interval"][0]) >= F(39,40)


def test_wrong_scipy_proposal_is_rejected(monkeypatch):
    from scipy.stats import f
    subject._critical_values_cached.cache_clear()
    monkeypatch.setattr(f, "ppf", lambda *args: 0.0)
    with pytest.raises(ArithmeticError, match="outward probability"):
        subject.critical_values(54)
    subject._critical_values_cached.cache_clear()
