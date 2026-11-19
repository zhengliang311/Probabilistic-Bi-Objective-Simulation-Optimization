"""Independent arithmetic/domain regression checks for the interval backend.

mpmath is a high-precision diagnostic, not the justification of enclosure.
The justification is directed Decimal rounding plus the analytic remainder.
"""
from decimal import Decimal as D, localcontext, ROUND_UP
from fractions import Fraction as F
from itertools import product

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval, normal_cdf_interval, pi_interval


def _contains_fraction(interval, value):
    assert F(interval.lo) <= value <= F(interval.hi)


def _contains_mp(interval, value):
    assert mp.mpf(str(interval.lo)) <= value <= mp.mpf(str(interval.hi))


def test_directed_arithmetic_encloses_exact_rational_corner_values():
    # Mixed signs, cancellation, recurring fractions and large exact integers.
    fractions = (F(-10,3), F(-1,7), F(0), F(1,11), F(10**90+1,13))
    for a,b in product(fractions, repeat=2):
        left,right = Interval.point(a),Interval.point(b)
        _contains_fraction(left+right,a+b)
        _contains_fraction(left-right,a-b)
        _contains_fraction(left*right,a*b)
        if b:
            _contains_fraction(left/right,a/b)
    first,second = Interval(D('-3.01'),D('2.17')),Interval(D('-0.37'),D('-0.11'))
    for a,b in product((F(first.lo),F(first.hi)),(F(second.lo),F(second.hi))):
        _contains_fraction(first*second,a*b)
        _contains_fraction(first/second,a/b)
    squared = first.square()
    _contains_fraction(squared,F(0))
    _contains_fraction(squared,F(first.lo)**2)
    _contains_fraction(squared,F(first.hi)**2)


def test_square_root_endpoints_verified_by_exact_squaring():
    for value in (F(1,10**30), F(1,3),F(1),F(2),F(123456789012345678901,7)):
        original=Interval.point(value)
        root=original.sqrt()
        assert F(root.lo)**2 <= F(original.lo)
        assert F(root.hi)**2 >= F(original.hi)
        assert root.lo >= 0
    original=Interval(D('0'),D('4'))
    root=original.sqrt()
    assert root.lo == 0 and F(root.hi)**2 >= 4


def test_log_exp_and_machin_pi_against_high_precision_diagnostics():
    with mp.workdps(160):
        _contains_mp(pi_interval(),mp.pi)
        for value in ('0.000001','0.25','0.5','1','1.000000000000000000000000000001','2','4','1000000'):
            _contains_mp(Interval.point(value).log(),mp.log(mp.mpf(value)))
        for value in ('-100','-2','-0.000000000000000000000000000001','0','1','3','100'):
            _contains_mp(Interval.point(value).exp(),mp.exp(mp.mpf(value)))
        interval=Interval(D('.25'),D('4'))
        _contains_mp(interval.log(),mp.log(mp.mpf('.25')))
        _contains_mp(interval.log(),mp.log(mp.mpf('4')))
        _contains_mp(interval.exp(),mp.exp(mp.mpf('.25')))
        _contains_mp(interval.exp(),mp.exp(mp.mpf('4')))


@pytest.mark.parametrize('value',[
    '-30','-10.000000000001','-10','-9.999999999999','-9','-5','-2','-1.644853626951472714863848',
    '-0.1','-0.000000000001','0','0.000000000001','.1','1.644853626951472714863848',
    '2','5','9','9.999999999999','10','10.000000000001','30',
])
def test_normal_cdf_encloses_high_precision_at_sign_and_tail_boundaries(value):
    with mp.workdps(160):
        z=mp.mpf(value)
        reference=mp.erfc(-z/mp.sqrt(2))/2
        interval=normal_cdf_interval(value)
        assert D(0) <= interval.lo <= interval.hi <= D(1)
        _contains_mp(interval,reference)
        if abs(z)<10:
            assert mp.mpf(str(interval.hi))-mp.mpf(str(interval.lo)) < mp.mpf('1e-43')


def test_cdf_interval_crosses_zero_and_tail_branches_safely():
    with mp.workdps(160):
        for low,high in (('-0.1','.2'),('-10.1','-9.9'),('9.9','10.1'),('-20','20')):
            interval=normal_cdf_interval(Interval(D(low),D(high)))
            for z in (mp.mpf(low),(mp.mpf(low)+mp.mpf(high))/2,mp.mpf(high)):
                _contains_mp(interval,mp.erfc(-z/mp.sqrt(2))/2)


def test_global_decimal_context_cannot_change_the_interval_decisions():
    expected=(Interval.point(F(1,7)).log(),Interval.point(F(2,3)).exp(),normal_cdf_interval('1.7'))
    with localcontext() as context:
        context.prec=5
        context.rounding=ROUND_UP
        actual=(Interval.point(F(1,7)).log(),Interval.point(F(2,3)).exp(),normal_cdf_interval('1.7'))
    assert actual == expected


def test_exact_log_one_remains_a_compact_rational_for_profile_serialization():
    # The adjacent Decimal to zero has exponent near -1,000,000. Converting
    # that artificial padding to Fraction would create a million-digit
    # denominator in an otherwise exact zero profile term.
    interval=Interval.point(1).log()
    assert interval.lo == interval.hi == 0
    assert str(F(interval.lo)) == '0'


def test_invalid_domains_fail_closed():
    with pytest.raises(TypeError):
        Interval.point(.1)
    with pytest.raises(ValueError):
        Interval(D(1),D(0))
    with pytest.raises(ValueError):
        Interval(D('NaN'),D(1))
    with pytest.raises(ValueError):
        Interval.point(0).log()
    with pytest.raises(ValueError):
        Interval.point(-1).sqrt()
    with pytest.raises(ZeroDivisionError):
        Interval.point(1)/Interval(D(-1),D(1))
