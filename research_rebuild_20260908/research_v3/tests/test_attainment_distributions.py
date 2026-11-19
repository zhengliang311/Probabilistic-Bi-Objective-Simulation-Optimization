from decimal import Decimal
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.attainment_distributions import (
    Z_PLUS, SUPPORTED_DEGREES, verified_single_look_constants,
    student_cdf_interval, chi_square_cdf_interval, chi_square_density_interval,
    chi_square_mass_interval, chi_square_tail_interval, chi_square_tail_upper,
)


def _number(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def _inside(interval, value):
    assert mp.mpf(str(interval.lo)) <= value <= mp.mpf(str(interval.hi))


def _cdf(value, degrees):
    return mp.gammainc(mp.mpf(degrees)/2, 0, _number(value)/2, regularized=True)


def _pdf(value, degrees):
    value = _number(value)
    return value**(mp.mpf(degrees)/2-1)*mp.exp(-value/2)/(2**(mp.mpf(degrees)/2)*mp.gamma(mp.mpf(degrees)/2))


@pytest.mark.parametrize("degrees", SUPPORTED_DEGREES)
def test_fixed_single_look_constants_have_independently_checked_directions(degrees):
    values = verified_single_look_constants(degrees)
    assert values["one_sided_error_allocation"] == "1/40"
    assert values["fixed_look_joint_error_bound"] == "1/20"
    assert F(values["student_cdf_interval"][0]) >= F(39, 40)
    assert F(values["chi_square_cdf_interval"][1]) <= F(1, 40)
    assert F(values["z_plus_cdf_interval"][0]) >= F(9, 10)
    assert F(values["z_plus"]) == Z_PLUS == F(1281551565545, 10**12)
    with mp.workdps(150):
        t_value = _number(values["student_upper_critical"])
        student_reference = 1-mp.betainc(mp.mpf(degrees)/2, mp.mpf('.5'),
            0, degrees/(degrees+t_value**2), regularized=True)/2
        student_bound = student_cdf_interval(F(values["student_upper_critical"]), degrees)
        _inside(student_bound, student_reference)
        _inside(chi_square_cdf_interval(F(values["chi_square_lower_critical"]), degrees),
                _cdf(F(values["chi_square_lower_critical"]), degrees))
        normal_reference = mp.erfc(-_number(Z_PLUS)/mp.sqrt(2))/2
        assert _number(F(values["z_plus_cdf_interval"][0])) <= normal_reference <= _number(F(values["z_plus_cdf_interval"][1]))
    # The returned evidence dictionary must not expose mutable cached state.
    values["student_cdf_interval"][0] = "0"
    assert F(verified_single_look_constants(degrees)["student_cdf_interval"][0]) >= F(39, 40)


@pytest.mark.parametrize("degrees", SUPPORTED_DEGREES)
def test_student_finite_recurrence_and_interval_symmetry(degrees):
    with mp.workdps(150):
        for value in (F(-100), F(-3), F(-1, 100), F(0), F(1, 100), F(3), F(100)):
            x = _number(value)
            positive_tail = mp.betainc(mp.mpf(degrees)/2, mp.mpf('.5'), 0,
                                     degrees/(degrees+x*x), regularized=True)/2
            reference = positive_tail if x < 0 else 1-positive_tail
            _inside(student_cdf_interval(value, degrees), reference)
        result = student_cdf_interval(Interval(Decimal('-3'), Decimal('2')), degrees)
        assert result.lo == student_cdf_interval(F(-3), degrees).lo
        assert result.hi == student_cdf_interval(F(2), degrees).hi


@pytest.mark.parametrize("degrees", SUPPORTED_DEGREES)
def test_chi_square_cdf_at_origin_bulk_and_remote_tail(degrees):
    with mp.workdps(150):
        for value in (F(0), F(1, 10**8), F(1, 10), F(1), F(degrees-2),
                      F(degrees), F(64), F(128), F(256)):
            _inside(chi_square_cdf_interval(value, degrees), _cdf(value, degrees))
        result = chi_square_cdf_interval(Interval(Decimal('1'), Decimal('64')), degrees)
        assert result.lo == chi_square_cdf_interval(F(1), degrees).lo
        assert result.hi == chi_square_cdf_interval(F(64), degrees).hi


@pytest.mark.parametrize("degrees", SUPPORTED_DEGREES)
def test_density_range_contains_endpoints_interior_and_mode(degrees):
    spans = ((F(0), F(1, 1000)), (F(1, 100), F(5)),
             (F(degrees-3), F(degrees-1)), (F(32), F(256)))
    with mp.workdps(150):
        for left, right in spans:
            result = chi_square_density_interval(Interval(Decimal(left.numerator)/Decimal(left.denominator),
                                                         Decimal(right.numerator)/Decimal(right.denominator)), degrees)
            points = [left+(right-left)*F(index, 10) for index in range(11)]
            if left <= degrees-2 <= right:
                points.append(F(degrees-2))
            for point in points:
                _inside(result, _pdf(point, degrees))
            assert result.lo >= 0
        mode = chi_square_density_interval(F(degrees-2), degrees)
        broad = chi_square_density_interval(Interval(Decimal(0), Decimal(256)), degrees)
        assert broad.lo == 0 and broad.hi == mode.hi


@pytest.mark.parametrize("degrees", SUPPORTED_DEGREES)
def test_mass_tail_and_partition_enclose_independent_gamma_probabilities(degrees):
    with mp.workdps(150):
        for left, right in ((F(0), F(1)), (F(1), F(32)), (F(32), F(256)), (F(16), F(16))):
            _inside(chi_square_mass_interval(left, right, degrees), _cdf(right, degrees)-_cdf(left, degrees))
        tail = chi_square_tail_interval(degrees)
        reference = mp.gammainc(mp.mpf(degrees)/2, 128, mp.inf, regularized=True)
        _inside(tail, reference)
        assert chi_square_tail_upper(degrees) == F(tail.hi)
        assert 0 <= tail.lo <= tail.hi < Decimal('1e-30')
        total = chi_square_mass_interval(0, 1, degrees)+chi_square_mass_interval(1, 32, degrees)+chi_square_mass_interval(32, 256, degrees)+tail
        assert total.lo <= 1 <= total.hi


def test_mass_with_endpoint_enclosures_is_conservative_for_all_ordered_pairs():
    left, right = Interval(Decimal(2), Decimal(5)), Interval(Decimal(4), Decimal(6))
    result = chi_square_mass_interval(left, right, 11)
    assert result.lo == 0
    with mp.workdps(150):
        for a in (F(2), F(4), F(5)):
            for b in (F(4), F(5), F(6)):
                if a <= b:
                    _inside(result, _cdf(b, 11)-_cdf(a, 11))


def test_reject_invalid_degrees_ranges_and_implicit_float_inputs():
    for degrees in (True, 10, 12, 29, 33):
        with pytest.raises(ValueError):
            verified_single_look_constants(degrees)
        with pytest.raises(ValueError):
            chi_square_density_interval(F(1), degrees)
    for value in (F(-1), F(257)):
        with pytest.raises(ValueError):
            chi_square_cdf_interval(value, 11)
        with pytest.raises(ValueError):
            chi_square_density_interval(value, 11)
    with pytest.raises(ValueError):
        chi_square_mass_interval(F(4), F(3), 11)
    for function in (student_cdf_interval, chi_square_cdf_interval, chi_square_density_interval):
        with pytest.raises(TypeError):
            function(1.0, 11)
