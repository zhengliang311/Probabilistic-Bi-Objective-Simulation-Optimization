from fractions import Fraction as F
from itertools import product

import mpmath as mp
import pytest

from research_v3.attainment_distributions import verified_single_look_constants
from research_v3.fixed_look_attainment_decision import (fixed_look_decision,from_exact_responses,
                                                        _sum_of_square_roots_leq)
from research_v3.location_scale_reference import ParameterBox


def _mp(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def _settings(theta_max=F(2),theta_min=F(-2)):
    critical=verified_single_look_constants(11)
    t=F(critical['student_upper_critical']);z=F(critical['z_plus'])
    return dict(theta_hat=F(0),sse=F(132)/(t*t),precision=F(12),sample_size=12,
                means=tuple(-(F(1)+z)+F(index%3-1,10**30) for index in range(32)),
                standard_deviations=(F(1),)*32,objectives=((F(1,2),F(1,2)),)*32,
                domain=ParameterBox(theta_min,theta_max,F(1,2),F(1)))


def test_two_radical_comparison_matches_independent_high_precision_and_equalities():
    values=(F(0),F(1,4),F(1,2),F(1),F(2),F(4),F(9))
    with mp.workdps(120):
        for a,b,d in product(values,values,(F(-1),F(0),F(1,2),F(1),F(2),F(3),F(10,3),F(5))):
            assert _sum_of_square_roots_leq(a,b,d)==(mp.sqrt(_mp(a))+mp.sqrt(_mp(b))<=_mp(d))
    assert _sum_of_square_roots_leq(F(1),F(4),F(3))
    assert not _sum_of_square_roots_leq(F(1),F(4),F(3)-F(1,10**100))
    assert not _sum_of_square_roots_leq(F(4),F(0),F(1))
    assert not _sum_of_square_roots_leq(F(1),F(4),F(-3))


def test_uncapped_acceptance_decides_exact_equality_without_rounding_theta():
    settings=_settings()
    result=fixed_look_decision(**settings)
    assert not result['theta_upper_cap_applied']
    assert result['theta_upper_symbolic']=={'form':'rational_plus_nonnegative_square_root','rational_part':'0','radicand':'1'}
    assert result['variance_upper_exact']=='1'
    assert result['accepted_keys']==[index for index in range(32) if index%3 in (0,1)]
    assert result['exact_hypervolume']=='1/4'
    assert result['one_sided_error_per_parameter']=='1/40'
    assert result['fixed_look_joint_error_bound']=='1/20'


def test_location_cap_and_empty_intersection_equalities_are_exact():
    capped=_settings(theta_max=F(1,2))
    z=F(verified_single_look_constants(11)['z_plus'])
    capped['means']=tuple(-(F(1,2)+z)+F(index%3-1,10**30) for index in range(32))
    result=fixed_look_decision(**capped)
    assert result['theta_upper_cap_applied'] and result['theta_upper_symbolic']=={'form':'rational','value':'1/2'}
    assert result['accepted_keys']==[index for index in range(32) if index%3 in (0,1)]
    equality=_settings(theta_max=F(1))
    assert fixed_look_decision(**equality)['theta_upper_cap_applied']
    lower=_settings(theta_min=F(0))
    lower['theta_hat']=F(-1)
    assert not fixed_look_decision(**lower)['empty_parameter_rectangle']
    lower['theta_hat']-=F(1,10**50)
    empty=fixed_look_decision(**lower)
    assert empty['location_intersection_empty'] and empty['recommendation_keys']==[]


def test_variance_lower_boundary_and_zero_hv_nonempty_tie():
    settings=_settings()
    chi=F(verified_single_look_constants(11)['chi_square_lower_critical'])
    settings['sse']=chi/2
    settings['objectives']=((F(1),F(1)),)*32
    result=fixed_look_decision(**settings)
    assert not result['variance_intersection_empty']
    assert result['accepted_keys'] and result['recommendation_keys']
    assert result['exact_hypervolume']=='0'
    settings['sse']-=F(1,10**50)
    assert fixed_look_decision(**settings)['variance_intersection_empty']
    settings['sse']=F(0)
    assert fixed_look_decision(**settings)['empty_parameter_rectangle']


def test_exact_responses_compute_WLS_without_identifying_them_as_ideal_draws():
    settings=_settings()
    scales=tuple(F(1+index%3) for index in range(32))
    keys=tuple(range(12))
    centered=tuple(F(index-4,7) for index in range(12))
    responses=tuple(settings['means'][key]+value for key,value in zip(keys,centered))
    result=from_exact_responses(keys,responses,settings['means'],scales,settings['objectives'],domain=settings['domain'])
    precision=sum((1/scales[key]**2 for key in keys),F(0))
    mean=sum((value/scales[key]**2 for key,value in zip(keys,centered)),F(0))/precision
    sse=sum((value**2/scales[key]**2 for key,value in zip(keys,centered)),F(0))-precision*mean**2
    assert result['sufficient_statistics']=={'theta_hat':str(mean),'sse':str(sse),'precision':str(precision)}
    assert result['fixed_order_keys']==list(keys)
    assert 'not_asserted_to_equal_latent_ideal_Gaussian_draws' in result['rational_input_scope']
    with pytest.raises(ValueError):
        from_exact_responses((0,)*12,responses,settings['means'],scales,settings['objectives'],domain=settings['domain'])
    with pytest.raises(TypeError):
        from_exact_responses(keys,(0.0,)+responses[1:],settings['means'],scales,settings['objectives'],domain=settings['domain'])


@pytest.mark.parametrize('change',[{'sse':F(-1)},{'precision':F(0)},{'theta_hat':0.0},
                                  {'sample_size':True},{'sample_size':13},{'capacity':4}])
def test_invalid_inputs_rejected(change):
    settings=_settings();settings.update(change)
    with pytest.raises((ValueError,TypeError)):
        fixed_look_decision(**settings)
