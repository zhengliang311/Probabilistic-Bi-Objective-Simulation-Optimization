"""Synthetic integration-resource and saved-leaf diagnostics; no formal run."""
from fractions import Fraction as F
import pytest
from research_v3.run_second_order_quantile import branch_diagnostics, stopping_reason


def test_stopping_uses_unfolded_width_not_half_domain_width():
    row = {'inside_probability_bounds': [['0','3/20000']]*5,
           'folded_inside_probability_bounds': [['0','3/40000']]*5,
           'fold_factor':2, 'tail_mass_upper_exact':'1/1000000000', 'leaf_count':1}
    assert stopping_reason(row,0) is None
    assert stopping_reason(row,120)=='time_budget_exhausted'


def synthetic_state():
    return {'fold_factor':2, 'critical_values_exact':['4'], 'leaf_ids':[1,2],
            'inside_probability_bounds':[['1/4','7/20']],
            'nodes':[{},
                {'cdf_enclosures':[{'branch_status':'verified_active',
                   'integral_interval':['0','1/4'], 'final_interval':['1/16','1/8']}]},
                {'cdf_enclosures':[{'branch_status':'unresolved_range_fallback',
                   'integral_interval':['1/32','1/16'], 'final_interval':['1/32','1/16']}]}]}


def test_diagnostics_distinguish_folded_leaf_sums_and_parent_intersection():
    report=branch_diagnostics(synthetic_state())['rows'][0]
    assert report['leaf_status_counts']=={'verified_active':1,'unresolved_range_fallback':1}
    assert report['strictly_tightened_leaf_count']==1
    assert report['full_domain_final_leaf_width_sum_exact']==F(3,16)
    assert report['actual_tree_inside_width_exact']==F(1,10)
    assert report['additional_tree_intersection_width_reduction_exact']==F(7,80)
    assert report['full_domain_original_leaf_width_sum_exact']==F(9,16)


def test_diagnostics_reject_leaf_widening():
    state=synthetic_state()
    state['nodes'][1]['cdf_enclosures'][0]['final_interval']=['0','1/2']
    with pytest.raises(ArithmeticError):
        branch_diagnostics(state)


def test_diagnostics_reject_tree_wider_than_sum_of_leaves():
    state=synthetic_state()
    state['inside_probability_bounds']=[['0','1/2']]
    with pytest.raises(ArithmeticError):
        branch_diagnostics(state)
