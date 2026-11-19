"""Independent LR quadrature/Lambert-W references; no response or RNG access."""
from decimal import Decimal
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3 import regression_lr_distribution as subject
from research_v3.certified_numeric import Interval


def number(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def independent_roots(c,n):
    argument=-mp.exp(-1-number(c)/n)
    return -mp.lambertw(argument,0).real,-mp.lambertw(argument,-1).real


def quadrature(c,n):
    if not c: return mp.mpf(0)
    low,high=independent_roots(c,n);shape=mp.mpf(n-6)/2
    def integrand(q):
        h=number(c)-(q-n-n*mp.log(q/n))
        if h<=0: return mp.mpf(0)
        conditional=mp.gammainc(3,0,h/2,regularized=True)
        density=mp.exp((shape-1)*mp.log(q)-q/2-shape*mp.log(2)-mp.loggamma(shape))
        return conditional*density
    return mp.quad(integrand,[n*low,n,n*high])


@pytest.mark.parametrize('n',[60,240,960])
def test_complete_calibration_and_independent_integral_at_both_endpoints(n):
    record=subject.critical_values(n)
    assert record['verified'] and record['regression_rank']==6 and record['degrees']==n-6
    low,high=map(F,record['critical_bracket'])
    assert high-low<=F(1,10**5) and F(record['critical_bracket_width_exact'])==high-low
    assert F(record['cdf_interval_at_lower'][1])<=F(19,20)
    assert F(record['cdf_interval_at_upper'][0])>=F(19,20)
    with mp.workdps(110):
        for c,key in ((low,'cdf_interval_at_lower'),(high,'cdf_interval_at_upper')):
            reference=quadrature(c,n)
            l,u=map(mp.mpf,record[key])
            assert l<=reference<=u
        assert quadrature(low,n)<=mp.mpf('.95')<=quadrature(high,n)


@pytest.mark.parametrize('n,c',[(60,F(1)),(60,F(32)),(240,F(8)),(240,F(64)),(960,F(1)),(960,F(32))])
def test_cdf_away_from_critical_matches_independent_conditional_integral(n,c):
    interval=subject.joint_cdf_interval(c,n)
    with mp.workdps(110):
        assert mp.mpf(str(interval.lo))<=quadrature(c,n)<=mp.mpf(str(interval.hi))


@pytest.mark.parametrize('n',[60,240,960])
def test_rational_root_brackets_contain_independent_lambert_w_roots(n):
    record=subject.cdf_record(F(15),n)
    roots=record['root_enclosures']
    with mp.workdps(130):
        exact=independent_roots(F(15),n)
        for root,key in zip(exact,('normalized_lower_root_bracket','normalized_upper_root_bracket')):
            low,high=map(F,roots[key])
            assert number(low)<=root<=number(high)
            assert high-low<F(1,10**25)
        shape=mp.mpf(n-6)/2
        exact_coefficient=mp.exp(-mp.mpf(n)/2)*(mp.mpf(n)/2)**shape/mp.gamma(shape)
        stored=subject._correction_coefficient(n)
        assert mp.mpf(str(stored.lo))<=exact_coefficient<=mp.mpf(str(stored.hi))


def test_bisection_trace_preserves_its_reliable_probability_directions():
    for n in (60,240,960):
        record=subject.critical_values(n);left,right=F(0),F(64)
        for row in record['trace']:
            middle=F(row['critical_exact'])
            assert middle==(left+right)/2
            low,high=map(F,row['cdf_interval'])
            assert high-low<=F(1,10**8)
            if row['action']=='move_upper':
                assert low>=F(19,20);right=middle
            else:
                assert row['action']=='move_lower' and high<=F(19,20);left=middle
            assert list(map(F,row['bracket_after']))==[left,right]
        assert [left,right]==list(map(F,record['critical_bracket']))


@pytest.mark.parametrize('call',[
    lambda:subject.critical_values(59),lambda:subject.critical_values(60.0),
    lambda:subject.critical_values(True),lambda:subject.joint_cdf_interval(15.0,60),
    lambda:subject.joint_cdf_interval(-1,60),lambda:subject.cdf_record(-1,960),
])
def test_invalid_or_ambiguous_inputs_are_rejected(call):
    with pytest.raises((ValueError,TypeError)): call()


def test_exact_zero_and_cached_record_isolation():
    assert subject.joint_cdf_interval(0,60)==Interval.point(0)
    record=subject.critical_values(60);record['trace'][0]['action']='modified';record['verified']=False
    untouched=subject.critical_values(60)
    assert untouched['verified'] and untouched['trace'][0]['action']!='modified'


def test_unverified_bracket_cannot_release_a_critical(monkeypatch):
    subject._critical_values_cached.cache_clear()
    monkeypatch.setattr(subject,'joint_cdf_interval',lambda *args:Interval(Decimal(0),Decimal(1)))
    with pytest.raises(ArithmeticError,match='upper bracket failed'): subject.critical_values(60)
    subject._critical_values_cached.cache_clear()
