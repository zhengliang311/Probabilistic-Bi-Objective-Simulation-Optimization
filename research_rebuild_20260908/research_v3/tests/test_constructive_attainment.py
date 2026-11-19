from copy import deepcopy
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.attainment_geometry import AttainmentGeometry
from research_v3.attainment_distributions import Z_PLUS, verified_single_look_constants
from research_v3.constructive_attainment import integration_segments, integrate_success, leaf_enclosure


mp.mp.dps=65


def _mp(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def _curve():
    # This line crosses both the public upper location and true location.
    geometry=AttainmentGeometry((F(-4,5),),(F(1,2)/Z_PLUS,),((F(1,2),F(1,2)),))
    return geometry.nonempty_curve()


def _settings():
    return dict(theta=F(1,5),variance=F(3,5),precision=F(20),degrees=11,
                theta_max=F(3,10),variance_max=F(8,5))


def _reference(segment,q,degrees=11):
    A=sum(map(_mp,(segment['A'].lo,segment['A'].hi)))/2
    B=sum(map(_mp,(segment['B'].lo,segment['B'].hi)))/2
    D=sum(map(_mp,(segment['D'].lo,segment['D'].hi)))/2
    phi=lambda x:(1+mp.erf(x/mp.sqrt(2)))/2
    g=mp.mpf(0) if segment['branch']=='zero_success' else (
        1-phi(-D*mp.sqrt(q)) if segment['branch']=='unbounded_location' else phi(A-B*mp.sqrt(q))-phi(-D*mp.sqrt(q)))
    f=q**(mp.mpf(degrees)/2-1)*mp.exp(-q/2)/(2**(mp.mpf(degrees)/2)*mp.gamma(mp.mpf(degrees)/2))
    return g*f


def test_exact_partition_isolates_location_jump_positive_part_and_variance_cap():
    segments=integration_segments(_curve(),**_settings())
    c=F(verified_single_look_constants(11)['chi_square_lower_critical'])
    breaks={row['left'] for row in segments}|{segments[-1]['right']}
    assert c/F(3,5) in breaks  # b=.3 at sqrt(a)=1
    assert c*F(36,25)/F(3,5) in breaks  # b=.2 at sqrt(a)=6/5
    assert c*F(8,5)/F(3,5) in breaks
    assert {row['branch'] for row in segments}=={'unbounded_location','finite_location','zero_success'}
    assert segments[0]['left']==c and segments[-1]['right']==256
    assert all(a['right']==b['left'] for a,b in zip(segments,segments[1:]))


def test_midpoint_integral_and_second_derivative_enclose_independent_values():
    for segment in integration_segments(_curve(),**_settings()):
        left,right=segment['left'],min(segment['right'],segment['left']+F(1,4))
        cell=leaf_enclosure(segment,left,right,11)
        expected=mp.quad(lambda q:_reference(segment,q),[_mp(left),_mp(right)])
        assert _mp(cell['lower']) <= expected <= _mp(cell['upper'])
        for ratio in (F(1,4),F(1,2),F(3,4)):
            point=_mp(left+(right-left)*ratio)
            derivative=abs(mp.diff(lambda q:_reference(segment,q),point,2))
            assert derivative <= _mp(cell['second_derivative_bound'])


def test_adaptive_integration_and_finite_work_state_are_both_honest():
    curve=_curve()
    settings=_settings()
    segments=integration_segments(curve,**settings)
    exhausted=integrate_success(curve,**settings,max_leaves=len(segments),tolerance=F(1,10**10))
    assert not exhausted['converged'] and exhausted['splits']==0
    result=integrate_success(curve,**settings,max_leaves=128,tolerance=F(1,1000))
    expected=sum(mp.quad(lambda q:_reference(segment,q),[_mp(segment['left']),_mp(segment['right'])]) for segment in segments)
    assert _mp(result['integral_interval'][0]) <= expected <= _mp(result['integral_interval'][1])
    assert result['integral_upper_is_not_actual_success_upper']
    assert result['leaves'] <=128 and len(result['split_trace'])==result['splits']
    assert result['actual_safe_success_probability_lower_exact']==result['integral_interval'][0]
    assert result['converged']==(F(result['integral_width_exact'])<=F(1,1000))


def test_upper_domain_boundary_and_unattainable_target():
    settings=_settings()|{'theta':F(3,10),'variance':F(8,5)}
    rows=integration_segments(_curve(),**settings)
    assert all(row['variance_capped'] for row in rows)
    geometry=AttainmentGeometry((F(-1),),(F(1),),((F(1,2),F(1,2)),))
    impossible=integrate_success(geometry.quality_curve(F(1)),**_settings())
    assert impossible['integral_interval']==['0','0'] and impossible['converged']


@pytest.mark.parametrize('change',[{'theta':F(-1)},{'variance':F(1,4)},{'precision':F(0)},{'theta':0.2}])
def test_invalid_public_parameters_rejected(change):
    with pytest.raises((ValueError,TypeError)):
        integrate_success(_curve(),**(_settings()|change))


def test_wrong_quantile_gapped_curve_and_cross_branch_leaf_rejected():
    curve=deepcopy(_curve());curve['z_plus']=F(1)
    with pytest.raises(ValueError):
        integrate_success(curve,**_settings())
    curve=deepcopy(_curve());curve['segments'][0]['left']=F(1,10)
    with pytest.raises(ValueError):
        integrate_success(curve,**_settings())
    segment=integration_segments(_curve(),**_settings())[0]
    with pytest.raises(ValueError):
        leaf_enclosure(segment,segment['left'],segment['right']+1,11)
