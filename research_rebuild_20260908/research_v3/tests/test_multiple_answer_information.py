from fractions import Fraction as F
from itertools import combinations

import mpmath as mp
import pytest

from research_v3.multiple_answer_information import (
    pair_curve,necessary_envelope,information_threshold,budget_boundary)


def test_pointwise_gaussian_kl_and_no_repeat_capacity_against_subsets():
    values,order,prefix=pair_curve([(1,0),(1,1),(1,2)],[1,2,1],[0,1],[1,0])
    assert values==(F(1,2),0,F(1,2))
    assert order==(0,2,1)
    for b in range(4):
        assert prefix[b]==max(sum((values[k] for k in keys),F(0)) for keys in combinations(range(3),b))
    assert prefix[3]==1 < 3*max(values)


def test_existential_alternative_is_not_all_pair_requirements():
    pairs={('a','b'):tuple(map(F,[0,3,5,6])),('a','c'):tuple(map(F,[0,2,3,3])),
           ('b','c'):tuple(map(F,[0,1,2,3]))}
    references,envelope=necessary_envelope(pairs,['a','b','c'])
    assert envelope==(0,2,3,3)
    boundary=budget_boundary(envelope,(F(3),F(3)))
    assert boundary['necessary_budget_lower_bound']==2
    assert max(budget_boundary(v,(3,3))['necessary_budget_lower_bound'] for v in pairs.values())==3
    assert max(budget_boundary(v,(3,3))['necessary_budget_lower_bound'] for v in references.values())==2


def test_strict_exclusion_keeps_equality_and_interval_ambiguity():
    equal=budget_boundary([F(0),F(1),F(2)],(F(1),F(1)))
    assert equal['largest_certified_excluded_budget']==0 and equal['boundary_resolved']
    ambiguous=budget_boundary([F(0),F(1),F(2)],(F(9,10),F(11,10)))
    assert ambiguous['necessary_budget_lower_bound']==1
    assert ambiguous['first_budget_meeting_information_relaxation']==2
    assert ambiguous['interval_unresolved_budgets']==[1] and not ambiguous['boundary_resolved']
    exhausted=budget_boundary([F(0),F(1)],(F(2),F(2)))
    assert exhausted['all_admissible_budgets_excluded'] and exhausted['necessary_budget_lower_bound']==2


@pytest.mark.parametrize('eta',['7/10','4/5','9/10','19/20','99/100'])
def test_threshold_uses_joint_target_and_outward_logs(eta):
    value=F(eta)
    low,high=information_threshold(value)
    with mp.workdps(110):
        p=mp.mpf(value.numerator)/value.denominator/2
        q=1-2*p
        expected=p*mp.log(p/q)+(1-p)*mp.log((1-p)/(1-q))
        as_mp=lambda v:mp.mpf(v.numerator)/v.denominator
        assert as_mp(low)<=expected<=as_mp(high)


def test_no_positive_information_conclusion_at_zero_observation_boundary():
    for eta in ('1/2','2/3','1'):
        with pytest.raises(ValueError): information_threshold(eta)
