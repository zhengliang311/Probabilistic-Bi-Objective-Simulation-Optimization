from fractions import Fraction as F
from math import factorial

import pytest

from research_v3.confirmation_power import rejection_boundary,paired_power,PLANNING_ALPHA
from research_v3.full_domain_budget_performance import exact_conditional_pvalue


def test_rejection_region_matches_existing_exact_test_including_equality():
    for m in range(26):
        k = rejection_boundary(m)
        for x in range(m+1):
            assert (k>=0 and (x<=k or x>=m-k)) == (exact_conditional_pvalue(x,m-x)<=PLANNING_ALPHA)
    assert rejection_boundary(6,F(1,32)) == 0
    assert rejection_boundary(6,F(1,33)) == -1
    assert rejection_boundary(0) == -1


@pytest.mark.parametrize('n,q,delta',[(8,F(2,5),F(1,10)),(12,F(1,2),F(3,20)),(10,F(2,5),F(0))])
def test_binomial_mixture_agrees_with_full_paired_trinomial_enumeration(n,q,delta):
    plus,minus,same = (q+delta)/2,(q-delta)/2,1-q
    total,positive = F(0),F(0)
    for a in range(n+1):
        for b in range(n-a+1):
            if exact_conditional_pvalue(a,b) <= PLANNING_ALPHA:
                multiplicity = factorial(n)//(factorial(a)*factorial(b)*factorial(n-a-b))
                mass = multiplicity*plus**a*minus**b*same**(n-a-b)
                total += mass
                positive += mass if a>b else 0
    result = paired_power(n,q,delta)
    assert result['two_sided_rejection_power'] == pytest.approx(float(total),abs=1e-14)
    assert result['positive_improvement_rejection_power'] == pytest.approx(float(positive),abs=1e-14)


def test_null_rejection_probability_obeys_prescribed_level():
    result = paired_power(64,F(2,5),0)
    assert result['two_sided_rejection_power'] <= float(PLANNING_ALPHA)
    assert result['positive_improvement_rejection_power'] == pytest.approx(result['negative_improvement_rejection_power'],abs=1e-14)
