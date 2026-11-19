from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.run_directional_tolerance_calibration import tolerance_parameters, select_order_bound


def test_fixed_rank_accounts_for_both_calibration_and_observation_error():
    p = tolerance_parameters()
    q, error = F(p['conditional_content_exact']),F(p['calibration_error_exact'])
    epsilon = F(p['hoeffding_error_upper_exact'])
    assert q==F(950,999) and q*(1-error)==F(19,20)
    assert p['order_statistic']==125316
    assert F(125315,131072)-epsilon < q <= F(125316,131072)-epsilon
    with mp.workdps(100):
        exact = mp.sqrt(mp.log(1000)/(2*131072))
        assert mp.mpf(epsilon.numerator)/epsilon.denominator >= exact
        assert float(epsilon)-float(exact)<1e-12


def test_upper_order_statistic_uses_one_based_rank_without_interpolation():
    selected = select_order_bound([1,3,0,2],[2,6,1,5],3)
    assert selected['sample_order_statistic_interval_exact']==['2','5']
    assert selected['critical_upper_exact']=='5'
    assert selected['definite_count_at_selected_critical']==3
    assert selected['possible_count_at_selected_critical']==4
    tied = select_order_bound([0,1,1,3],[1,2,2,4],2)
    assert tied['critical_upper_exact']=='2'
    assert tied['upper_endpoints_strictly_below_critical']==1
    assert tied['upper_endpoints_equal_to_critical']==2
    assert tied['definite_count_at_selected_critical']==3


def test_incomplete_or_inverted_sample_bounds_cannot_produce_a_constant():
    with pytest.raises(ValueError):
        select_order_bound([1,3],[2,2],1)
    with pytest.raises(ValueError):
        select_order_bound([1],[2],2)
