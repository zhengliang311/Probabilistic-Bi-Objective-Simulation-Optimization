from decimal import Decimal
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.budget_distributions import (critical_values, student_cdf_interval,
    chi_square_cdf_interval, noncentral_t_cdf_enclosure, nct_upper_critical)


def as_mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def contains(interval, value):
    assert mp.mpf(str(interval.lo)) <= value <= mp.mpf(str(interval.hi))


@pytest.mark.parametrize('degrees', [59, 239, 959])
def test_classical_critical_directions_against_independent_beta_gamma(degrees):
    with mp.workdps(120):
        record = critical_values(degrees)
        student, chi = F(record['student_upper']), F(record['chi_square_lower'])
        x = as_mp(student)
        tcdf = 1-mp.betainc(mp.mpf(degrees)/2, mp.mpf('.5'), 0,
                           degrees/(degrees+x*x), regularized=True)/2
        ccdf = mp.gammainc(mp.mpf(degrees)/2, 0, as_mp(chi)/2, regularized=True)
        contains(student_cdf_interval(student, degrees), tcdf)
        contains(chi_square_cdf_interval(chi, degrees), ccdf)
        assert tcdf > mp.mpf('.975') and ccdf < mp.mpf('.025')


@pytest.mark.parametrize('degrees', [59, 239, 959])
def test_chi_cdf_support_and_large_argument(degrees):
    assert chi_square_cdf_interval(F(0), degrees).lo == 0
    with mp.workdps(120):
        for x in (F(degrees, 4), F(degrees), F(4*degrees)):
            expected = mp.gammainc(mp.mpf(degrees)/2, 0, as_mp(x)/2, regularized=True)
            contains(chi_square_cdf_interval(x, degrees), expected)
    assert student_cdf_interval(F(0), degrees).lo == Decimal('.5')


@pytest.mark.parametrize('degrees,a_squared', [(59, F(100)), (239, F(400)),
                                               (959, F(1600)), (959, F(6500))])
def test_nct_release_and_independent_quadrature_and_complete_partition(degrees, a_squared):
    # A numerical primitive test, not a simulation or a performance run.
    record = nct_upper_critical(degrees, a_squared)
    assert record['verified'] and F(record['cdf_lower']) >= F(39, 40)
    leaves = record['leaves']
    assert len(leaves) == record['bins'] <= record['max_bins']
    assert len(record['split_trace']) == len(leaves)-1
    assert F(leaves[0]['left']) == F(degrees, 4)
    assert F(leaves[-1]['right']) == 4*degrees
    assert all(F(a['right']) == F(b['left']) for a, b in zip(leaves, leaves[1:]))
    assert sum((F(item['contribution_lower_exact']) for item in leaves), F(0)) == F(record['cdf_lower'])
    total_upper = sum((F(item['contribution_upper_exact']) for item in leaves), F(0)) + F(record['omitted_tail_upper_exact'])
    assert min(F(1), total_upper) == F(record['cdf_upper'])
    with mp.workdps(70):
        k = as_mp(record['critical_upper'])
        a = mp.sqrt(as_mp(a_squared))
        shape = mp.mpf(degrees)/2
        coefficient = 1/(2**shape*mp.gamma(shape))
        def integrand(q):
            if q == 0:
                return mp.mpf(0)
            normal = mp.erfc(-(k*mp.sqrt(q/degrees)-a)/mp.sqrt(2))/2
            return normal*coefficient*q**(shape-1)*mp.exp(-q/2)
        expected = mp.quad(integrand, [0, degrees/2, degrees, 2*degrees, 4*degrees, mp.inf])
        assert as_mp(record['cdf_lower']) <= expected <= as_mp(record['cdf_upper'])


def test_nct_incomplete_is_not_released_and_zero_noncentrality():
    record = noncentral_t_cdf_enclosure(59, F(0), F(0), max_bins=1)
    assert not record['verified']
    assert F(record['cdf_lower']) <= F(1, 2) <= F(record['cdf_upper'])
    assert record['proved_below_target']
    with pytest.raises(ArithmeticError):
        nct_upper_critical(59, F(100), max_bins=1, paddings=(F(1, 100),))


@pytest.mark.parametrize('operation', [
    lambda: critical_values(58),
    lambda: chi_square_cdf_interval(F(-1), 59),
    lambda: student_cdf_interval(1.5, 59),
    lambda: noncentral_t_cdf_enclosure(59, F(-1), F(1)),
    lambda: noncentral_t_cdf_enclosure(59, F(1), F(-1)),
    lambda: noncentral_t_cdf_enclosure(59, F(1), F(1), max_bins=0),
])
def test_invalid_inputs_cannot_produce_a_certificate(operation):
    with pytest.raises((ValueError, TypeError)):
        operation()
