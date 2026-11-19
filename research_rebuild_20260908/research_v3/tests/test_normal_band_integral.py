"""Independent probability/calculus checks on synthetic finite normal bands."""
from decimal import Decimal
from fractions import Fraction as F
import heapq
import json

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.normal_band_integral import (
    NormalBoundary,normal_band_leaf_enclosure,serialize_normal_band_leaf,integrate_normal_band,
)


def boundary(a,b):
    return NormalBoundary(Interval.point(F(a)),Interval.point(F(b)))


def real(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def cdf(x):
    return mp.erfc(-x/mp.sqrt(2))/2


def chi_mass(nu,left,right):
    return mp.gammainc(real(nu)/2,real(left)/2,real(right)/2,regularized=True)


def independent(nu,left,right,lower,upper):
    def p(q):
        lo=mp.mpf(0) if lower is None else cdf(real(lower[0])-real(lower[1])*mp.sqrt(q))
        hi=mp.mpf(1) if upper is None else cdf(real(upper[0])-real(upper[1])*mp.sqrt(q))
        return hi-lo
    def density(q):
        return q**(real(nu)/2-1)*mp.exp(-q/2)/(2**(real(nu)/2)*mp.gamma(real(nu)/2))
    a,b=real(left),real(right)
    return mp.quad(lambda q:p(q)*density(q),[a+(b-a)*i/8 for i in range(9)])


def enclosed(value,record):
    lo,hi=map(real,record['integral_interval'])
    assert lo<=value<=hi


@pytest.mark.parametrize('n,left,right,lower,upper',[
    (12,F(1,10),F(9),('-2','-3/10'),('3','1/2')),
    (24,F(1),F(40),('-4','-1/4'),('3','1/5')),
    (32,F(5),F(55),('-3','-1/20'),('4','1/10')),
])
def test_general_opposite_slopes_enclose_independent_quadrature(n,left,right,lower,upper):
    result=integrate_normal_band(n,left,right,boundary(*lower),boundary(*upper),
                                 tolerance=F(1,100000),max_leaves=1024)
    with mp.workdps(90):
        enclosed(independent(n-1,left,right,lower,upper),result)
    assert result['converged'] and F(result['integral_width_exact'])<=F(1,100000)
    assert not result['tail_included'] and not result['outside_interval_included']
    assert not any('safe_success' in key for key in result)


@pytest.mark.parametrize('lower,upper,factor',[(None,None,F(1)),(None,('0','0'),F(1,2)),(('0','0'),None,F(1,2))])
def test_all_real_and_half_normal_bands_match_exact_mass_factors(lower,upper,factor):
    result=integrate_normal_band(24,F(1,1000),F(256),
        None if lower is None else boundary(*lower),None if upper is None else boundary(*upper),max_leaves=32)
    with mp.workdps(100):
        enclosed(real(factor)*chi_mass(23,F(1,1000),F(256)),result)
    if lower is None and upper is None:
        assert result['leaves']==1
        assert result['initial_leaf']['second_derivative_bound_exact'] is None
        assert result['initial_leaf']['method']=='all_real_normal_band_exact_chi_square_mass'


def test_constant_finite_band_is_an_analytic_cdf_difference_times_mass():
    result=integrate_normal_band(32,F(1),F(80),boundary(-1,0),boundary(2,0),max_leaves=32)
    with mp.workdps(100):
        enclosed((cdf(2)-cdf(-1))*chi_mass(31,F(1),F(80)),result)
    assert result['converged']


def test_identical_exact_bounds_enclose_zero_without_claiming_false_positive_mass():
    result=integrate_normal_band(12,F(1),F(3),boundary(1,0),boundary(1,0))
    assert F(result['integral_interval'][0])==0
    # Eighty-digit arithmetic does not promise an eighty-digit CDF enclosure;
    # the independent CDF remainder is part of the returned uncertainty.
    assert F(result['integral_interval'][1])<=F(result['tolerance_exact'])
    assert result['converged']


@pytest.mark.parametrize('lower,upper,left,right',[
    (('-2','-1/4'),('2','1/8'),F(1),F(10)),
    (('-3','1/2'),('1','-1/3'),F(1,10),F(25)),
    (('-1','0'),('2','0'),F(15),F(30)),
])
def test_local_derivative_evidence_bounds_independent_calculus(lower,upper,left,right):
    leaf=normal_band_leaf_enclosure(23,left,right,boundary(*lower),boundary(*upper))
    with mp.workdps(90):
        al,bl=map(real,lower);au,bu=map(real,upper)
        g=lambda q:cdf(au-bu*mp.sqrt(q))-cdf(al-bl*mp.sqrt(q))
        f=lambda q:q**(mp.mpf(23)/2-1)*mp.exp(-q/2)/(2**(mp.mpf(23)/2)*mp.gamma(mp.mpf(23)/2))
        for i in range(9):
            q=real(left)+(real(right)-real(left))*i/8
            assert 0<=g(q)<=real(leaf['components']['G0'])
            assert abs(mp.diff(g,q,1))<=real(leaf['components']['G1'])
            assert abs(mp.diff(g,q,2))<=real(leaf['components']['G2'])
            assert abs(mp.diff(lambda x:g(x)*f(x),q,2))<=real(leaf['second_derivative_bound'])
        enclosed(independent(23,left,right,lower,upper),serialize_normal_band_leaf(leaf))
    json.dumps(serialize_normal_band_leaf(leaf))


def test_coefficients_containing_zero_slope_and_uncertain_but_ordered_truth():
    lower=NormalBoundary(Interval(Decimal('-2.01'),Decimal('-1.99')),Interval(Decimal('-.01'),Decimal('.01')))
    upper=NormalBoundary(Interval(Decimal('1.99'),Decimal('2.01')),Interval(Decimal('-.01'),Decimal('.01')))
    leaf=normal_band_leaf_enclosure(11,F(1),F(4),lower,upper)
    with mp.workdps(90):
        enclosed((cdf(2)-cdf(-2))*chi_mass(11,F(1),F(4)),serialize_normal_band_leaf(leaf))
    assert leaf['boundary_bounds']['lower']['B_magnitude']==F(1,100)


def test_irreducible_coefficient_uncertainty_preserves_enclosure_and_nonconvergence():
    uncertain=NormalBoundary(Interval(Decimal('-1'),Decimal('1')),Interval.point(0))
    result=integrate_normal_band(12,F(1),F(16),None,uncertain,tolerance=F(1,10**8),max_leaves=4)
    assert not result['converged'] and result['leaves']==4
    with mp.workdps(90):
        mass=chi_mass(11,F(1),F(16))
        for actual_a in (-1,0,1):enclosed(cdf(actual_a)*mass,result)
    assert F(result['integral_width_exact'])>F(1,100)


def test_an_obviously_reversed_band_is_rejected_instead_of_positive_part_integration():
    with pytest.raises(ValueError,match='contradict'):
        normal_band_leaf_enclosure(11,F(1),F(2),boundary(2,0),boundary(-2,0))


def test_priority_trace_and_every_final_leaf_are_independently_checkable():
    lower,upper=('-2','-1/4'),('2','1/5')
    result=integrate_normal_band(12,F(1),F(9),boundary(*lower),boundary(*upper),tolerance=F(1,10**8),max_leaves=8)
    first=result['initial_leaf'];lo,hi=map(F,first['integral_interval'])
    active={0:(F(1),F(9),lo,hi)};heap=[(-(hi-lo),F(1),0)]
    for step in result['split_trace']:
        _,_,key=heapq.heappop(heap)
        assert key==step['parent_id']
        a,b,lo,hi=active.pop(key)
        assert F(step['parent_uncertainty'])==hi-lo
        midpoint=(a+b)/2
        for child,(left,right) in zip(step['children'],[(a,midpoint),(midpoint,b)]):
            assert (F(child['left']),F(child['right']))==(left,right)
            cl,cu=map(F,child['integral_interval']);identity=child['leaf_id']
            active[identity]=(left,right,cl,cu)
            heapq.heappush(heap,(-(cu-cl),left,identity))
    assert len(active)==len(result['final_leaves'])==8
    with mp.workdps(90):
        for leaf in result['final_leaves']:
            assert active[leaf['leaf_id']]==(F(leaf['left']),F(leaf['right']),*map(F,leaf['integral_interval']))
            enclosed(independent(11,F(leaf['left']),F(leaf['right']),lower,upper),leaf)
    assert F(result['integral_interval'][0])==sum((row[2] for row in active.values()),F(0))


@pytest.mark.parametrize('degrees,left,right',[(True,F(1),F(2)),(12,F(1),F(2)),(11,0,F(1)),
    (11,F(2),F(1)),(11,F(1),F(257)),(11,1.0,F(2))])
def test_invalid_leaf_contract_is_rejected(degrees,left,right):
    with pytest.raises((TypeError,ValueError)):
        normal_band_leaf_enclosure(degrees,left,right,None,None)


@pytest.mark.parametrize('change',[{'sample_size':True},{'sample_size':13},{'tolerance':1e-6},
                                  {'tolerance':F(0)},{'max_leaves':True},{'max_leaves':4097}])
def test_invalid_scalar_configuration_is_rejected(change):
    with pytest.raises((TypeError,ValueError)):
        integrate_normal_band(**(dict(sample_size=12,left=F(1),right=F(2),lower=None,upper=None)|change))


def test_boundary_coefficients_require_explicit_intervals():
    with pytest.raises(TypeError):NormalBoundary(F(1),F(2))
    with pytest.raises(TypeError):normal_band_leaf_enclosure(11,F(1),F(2),[Interval.point(0),Interval.point(0)],None)
