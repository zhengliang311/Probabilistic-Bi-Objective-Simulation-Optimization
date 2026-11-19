from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations, product
import math

import pytest

from research_v3 import continuous_quality_bounds as module
from research_v3.certified_numeric import Interval
from research_v3.location_scale_reference import ParameterBox


def _hv_by_inclusion_exclusion(objectives, keys):
    return sum(((-1)**(size+1)*(1-max(objectives[k][0] for k in chosen))*(1-max(objectives[k][1] for k in chosen))
                for size in range(1, len(keys)+1) for chosen in combinations(keys, size)), F(0))


def _settings():
    domain = ParameterBox(F(-1, 2), F(1, 2), F(1, 2), F(2))
    return dict(means=(F(-4), F(-3), F(-1)), standard_deviations=(F(1),)*3,
                objectives=((F(1, 5), F(4, 5)), (F(1, 2), F(1, 2)), (F(4, 5), F(1, 5))),
                domain=domain, boxes=(domain,))


def test_exact_dynamic_program_matches_exhaustive_rectangle_union():
    objectives = ((F(0),F(1)), (F(1,5),F(4,5)), (F(1,2),F(1,2)),
                  (F(4,5),F(1,5)), (F(1),F(0)), (F(1,2),F(4,5)),
                  (F(1,5),F(4,5)), (F(2,5),F(3,5)))
    for capacity in (1,2,3):
        for available in (tuple(range(8)), (0,4), (1,5,6), (), (2,), (1,2,3,7)):
            expected = max((_hv_by_inclusion_exclusion(objectives, keys)
                            for size in range(min(capacity,len(available))+1) for keys in combinations(available,size)), default=F(0))
            actual, keys = module._optimal_hv(objectives, available, capacity)
            assert actual == expected == _hv_by_inclusion_exclusion(objectives, keys)
            assert len(keys) <= capacity


def test_full_cover_safe_recommendation_has_exact_quality_and_stop_bounds():
    result = module.evaluate_quality_bounds(**_settings(), recommendation_keys=(0,1), target_relative=F(4,5), target_additive=F(1,20))
    assert result['quality_upper_bound_exact'] == result['cover_optimum_lower_bound_exact'] == '37/100'
    assert result['recommendation_hypervolume_exact'] == '31/100'
    assert result['relative_quality_lower_bound_exact'] == '31/37'
    assert result['additive_regret_upper_bound_exact'] == '3/50'
    assert result['recommendation_certified_feasible_on_cover']
    assert result['target_relative_met'] and not result['target_additive_met']
    assert len(result['recommendation_probability_lower_bounds']) == 2


def test_nondominated_lower_corners_and_multibox_upper_bound():
    settings = _settings()
    settings['domain'] = ParameterBox(F(0), F(3), F(1), F(6))
    settings['boxes'] = tuple(ParameterBox(F(t),F(t+1),F(v),F(v+1)) for t,v in ((0,4),(1,3),(2,5),(2,2),(0,4)))
    result = module.evaluate_quality_bounds(**settings)
    assert result['unique_lower_corners'] == 4
    assert result['nondominated_lower_corners'] == 3
    assert result['dominated_lower_corners_removed'] == 1
    assert [(F(c['theta']),F(c['variance_multiplier'])) for c in result['corner_bounds']] == [(F(0),F(4)),(F(1),F(3)),(F(2),F(2))]
    # Independent finite interior/corner regression checks; the complete-box
    # guarantee follows from beta>1/2 feasibility monotonicity, not this mesh.
    for box in settings['boxes']:
        for theta,variance in product((box.theta_low,(box.theta_low+box.theta_high)/2,box.theta_high),
                                      (box.variance_low,(box.variance_low+box.variance_high)/2,box.variance_high)):
            feasible = tuple(k for k,m in enumerate(settings['means']) if .5*math.erfc(float(m+theta)/math.sqrt(2*float(variance))) >= .9)
            optimum = max((_hv_by_inclusion_exclusion(settings['objectives'], chosen) for size in range(min(3,len(feasible))+1) for chosen in combinations(feasible,size)), default=F(0))
            assert optimum <= F(result['quality_upper_bound_exact'])
    assert result['cdf_interval_requests'] == 3*len(settings['means'])


def test_undetermined_cdf_is_included_only_in_upper_and_cannot_certify_R(monkeypatch):
    monkeypatch.setattr(module, '_cdf_signed_square', lambda _: Interval(Decimal('.89'),Decimal('.91')))
    result = module.evaluate_quality_bounds(**_settings(), recommendation_keys=(0,), target_relative=F(1,10), target_additive=F(1))
    assert result['quality_upper_bound_exact'] == '37/100'
    assert result['cover_optimum_lower_bound_exact'] == '0'
    assert result['uncertain_corner_design_classifications'] == 3
    assert not result['recommendation_certified_feasible_on_cover']
    assert result['additive_regret_upper_bound_exact'] is result['relative_quality_lower_bound_exact'] is None
    assert not result['target_relative_met'] and not result['target_additive_met']


def test_empty_cover_zero_optimum_and_negative_margin_are_not_high_quality():
    settings = _settings()
    settings['boxes'] = ()
    empty = module.evaluate_quality_bounds(**settings, recommendation_keys=(0,), target_relative=F(1,2), target_additive=F(1))
    assert empty['quality_upper_bound_exact'] is empty['recommendation_hypervolume_exact'] is None
    assert empty['relative_quality_lower_bound_exact'] is empty['additive_regret_upper_bound_exact'] is None
    assert not empty['target_relative_met'] and not empty['target_additive_met']
    domain = ParameterBox(F(1,10),F(1,5),F(1,2),F(2))
    args = dict(means=(F(0),),standard_deviations=(F(1),),objectives=((F(1,2),F(1,2)),),domain=domain,boxes=(domain,))
    zero = module.evaluate_quality_bounds(**args, target_relative=F(1,2), target_additive=F(0))
    assert zero['quality_upper_bound_exact'] == '0'
    assert zero['relative_quality_lower_bound_exact'] is None and not zero['target_relative_met']
    assert zero['additive_regret_upper_bound_exact'] == '0' and zero['target_additive_met']
    unsafe = module.evaluate_quality_bounds(**args, recommendation_keys=(0,))
    assert unsafe['recommendation_probability_lower_bounds'][0]['worst_signed_square'] == '-2/25'
    assert not unsafe['recommendation_certified_feasible_on_cover']
    assert unsafe['relative_quality_lower_bound_exact'] is unsafe['additive_regret_upper_bound_exact'] is None


@pytest.mark.parametrize('change', [
    dict(means=(0.0,F(0),F(0))), dict(standard_deviations=(F(0),F(1),F(1))),
    dict(objectives=((0.1,F(0)),)*3), dict(objectives=((F(-1),F(0)),)*3),
    dict(beta=F(1,2)), dict(beta=F(1)), dict(capacity=4), dict(capacity=True),
    dict(recommendation_keys=(True,)), dict(recommendation_keys=(0,0)),
    dict(target_relative=F(11,10)), dict(target_additive=F(-1)),
    dict(boxes=({'theta_bounds':['-2','0'],'variance_multiplier_bounds':['1','2']},)),
    dict(domain={'theta_bounds':[0.0,'1'],'variance_multiplier_bounds':['1','2']})])
def test_invalid_public_inputs_are_rejected(change):
    settings = _settings()
    settings.update(change)
    with pytest.raises((TypeError,ValueError)):
        module.evaluate_quality_bounds(**settings)
