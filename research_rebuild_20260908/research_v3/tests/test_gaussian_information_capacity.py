from fractions import Fraction as F
from itertools import combinations

import mpmath as mp
import pytest

from research_v3.gaussian_information_capacity import (binary_kl_interval, gaussian_kl_capacity,
    required_information_for_success, success_probability_upper)
from research_v3.analyze_gaussian_information_capacity import select_witness


mp.mp.dps = 110


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def test_directed_kl_matches_independent_full_subset_maximum():
    scales = (F(1,3),F(2,5),F(1,2),F(7,10),F(4,5))
    for source, alternative in (((F(1,5),F(7,5)),(F(3,10),F(8,5))),
                                ((F(3,10),F(8,5)),(F(1,5),F(7,5))),
                                ((F(0),F(1)),(F(0),F(1)))):
        t0,v0 = map(_mp,source)
        t1,v1 = map(_mp,alternative)
        individual = [(mp.log(v1/v0)+v0/v1-1+(t0-t1)**2/(v1*_mp(s)**2))/2 for s in scales]
        for budget in range(6):
            result = gaussian_kl_capacity(scales,source,alternative,budget)
            exact = max(sum((individual[k] for k in keys),mp.mpf(0)) for keys in combinations(range(5),budget))
            lower,upper = map(_mp,result['capacity_interval'])
            assert lower <= exact <= upper
            assert len(result['largest_information_design_keys']) == budget
    forward = gaussian_kl_capacity(scales,('1/5','7/5'),('3/10','8/5'),5)
    reverse = gaussian_kl_capacity(scales,('3/10','8/5'),('1/5','7/5'),5)
    assert forward['capacity_interval'] != reverse['capacity_interval']


@pytest.mark.parametrize('p', ['0','1/20','1/2','9/10','1'])
def test_binary_kl_endpoints_and_independent_value(p):
    probability, delta = _mp(p), _mp('1/20')
    expected = (probability*mp.log(probability/delta) if probability else 0) + ((1-probability)*mp.log((1-probability)/(1-delta)) if probability<1 else 0)
    lower,upper = map(_mp,binary_kl_interval(p,'1/20'))
    assert lower <= expected <= upper


@pytest.mark.parametrize('information', ['1/1000','2/5','4/5','29/10'])
def test_inverse_root_bracket_has_correct_conservative_direction(information):
    result = success_probability_upper(information)
    lower,upper = map(_mp,result['inverse_root_bracket'])
    delta,K = _mp('1/20'),_mp(information)
    divergence = lambda p: p*mp.log(p/delta)+(1-p)*mp.log((1-p)/(1-delta))
    assert divergence(lower) <= K < divergence(upper)
    assert upper-lower <= mp.mpf(1)/2**56
    assert result['success_probability_upper_exact'] == result['inverse_root_bracket'][1]


def test_zero_information_and_uninformative_capacity():
    assert success_probability_upper('0')['success_probability_upper_exact'] == '1/20'
    assert success_probability_upper('3')['success_probability_upper_exact'] == '1'
    required = required_information_for_success('1/2')
    assert F(required['required_information_interval'][0]) > F('83/100')


def test_strict_quality_witness_keeps_boundary_and_unclassified_outside():
    alternatives = [{'candidate_index':i,'quality':{'quality_upper_bound_exact':v}} for i,v in enumerate(('1/2','49/100','1/4',None))]
    capacities = {i:{'capacity_interval':['0',str(k)]} for i,k in enumerate((0,2,2,0))}
    threshold,qualified,selected = select_witness('1','1/2',alternatives,capacities)
    assert threshold == F(1,2) and qualified == [1,2] and selected == 1
    assert select_witness('0','1/2',alternatives,capacities) == (F(0),[],None)


@pytest.mark.parametrize('scales,source,alternative,budget', [
    ((F(1),),('0','1'),('0','1'),2), ((F(0),),('0','1'),('0','1'),1),
    ((F(1),),('0','0'),('0','1'),1), ((0.5,),('0','1'),('0','1'),1),
    ((F(1),),('0','1'),('0','1'),True)])
def test_invalid_raw_information_inputs_rejected(scales,source,alternative,budget):
    with pytest.raises((ValueError,TypeError)):
        gaussian_kl_capacity(scales,source,alternative,budget)


def test_invalid_binary_targets_rejected():
    for call in (lambda: binary_kl_interval('1/2','0'), lambda: success_probability_upper('-1'),
                 lambda: success_probability_upper('1',iterations=True), lambda: required_information_for_success('1/40')):
        with pytest.raises((ValueError,TypeError)):
            call()
