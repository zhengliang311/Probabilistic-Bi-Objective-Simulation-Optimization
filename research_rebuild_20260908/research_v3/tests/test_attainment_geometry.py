from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json

import pytest

from research_v3.attainment_geometry import AttainmentGeometry,FIXED_Z_PLUS
from research_v3.certified_numeric import Interval
from research_v3.location_scale_problem import make_location_scale_problem


def _independent_hv(objectives,keys):
    return sum(((-1)**(size+1)*(1-max(objectives[key][0] for key in subset))*(1-max(objectives[key][1] for key in subset))
                for size in range(1,len(keys)+1) for subset in combinations(keys,size)),F(0))


@pytest.fixture(scope='module')
def public_geometry():
    public=make_location_scale_problem()
    path=Path(__file__).resolve().parents[2]/'outputs/gaussian_information_capacity_diagnostic/point_quality.json'
    points=json.loads(path.read_text(encoding='utf-8'))
    targets=tuple(F(world['quality']['cover_optimum_lower_bound_exact'])*rho for world in points['source_worlds']
                  for rho in (F(1,2),F(4,5),F(9,10),F(1)))
    geometry=AttainmentGeometry(public.means,public.standard_deviations,public.objectives,targets)
    return public,targets,geometry


def test_all_5489_portfolios_independently_verify_fixed_r_and_every_rational_boundary(public_geometry):
    public,targets,geometry=public_geometry
    # Independent inclusion-exclusion, no production portfolio values or HV routine.
    portfolios=[(subset,_independent_hv(public.objectives,subset)) for size in range(4)
                for subset in combinations(range(32),size)]
    assert len(portfolios)==5489==len(geometry.portfolios)
    assert max(hv for _,hv in portfolios)==geometry.maximum_hypervolume
    probes=set(geometry.arrangement_breakpoints)|{F(1,2),F(1),F(3,2)}
    for r in sorted(probes):
        values=[-mean-FIXED_Z_PLUS*scale*r for mean,scale in zip(public.means,public.standard_deviations)]
        bottlenecks=[(hv,min(values[key] for key in subset)) for subset,hv in portfolios if subset]
        assert geometry.nonempty_curve().value_at_r(r)==max(values)
        for h in targets:
            reference=max(value for hv,value in bottlenecks if hv>=h)
            assert geometry.quality_curve(h).value_at_r(r)==reference


def test_segments_are_continuous_cover_complete_and_merged(public_geometry):
    _,targets,geometry=public_geometry
    assert len(geometry.arrangement_breakpoints)==14
    assert len(geometry.nonempty_curve()['segments'])==2
    for curve in [geometry.nonempty_curve()]+[geometry.quality_curve(h) for h in targets]:
        segments=curve['segments']
        assert segments[0]['left']==0 and segments[-1]['right']==2
        for segment in segments:
            assert segment['left']<segment['right'] and segment['slope']<0
        for left,right in zip(segments,segments[1:]):
            r=left['right']
            assert r==right['left']
            assert left['intercept']+left['slope']*r==right['intercept']+right['slope']*r
            assert (left['intercept'],left['slope'])!=(right['intercept'],right['slope'])
    assert json.loads(json.dumps(geometry.as_dict()))['portfolio_count_including_empty']==5489


def test_variance_interval_active_line_and_exact_level_crossings(public_geometry):
    _,_,geometry=public_geometry
    curve=geometry.nonempty_curve()
    for segment in curve['segments']:
        r=(segment['left']+segment['right'])/2
        expected=curve.value_at_r(r)
        level_roots=curve.level_crossings((expected,))
        assert r in level_roots
        interval=curve.bounds_on_variance(Interval.point(r*r))
        assert interval['active_line']['design_key']==segment['design_key']
        assert F(interval['boundary_interval'].lo)<=expected<=F(interval['boundary_interval'].hi)
    crossing=curve['segments'][0]['right']
    exact=curve.value_at_r(crossing)
    point=curve.bounds_on_variance(Interval.point(crossing*crossing))
    # The input Fraction is first outward converted to Decimal. If this encloses
    # both sides of a rational join, active_line=None is appropriate.
    assert F(point['boundary_interval'].lo)<=exact<=F(point['boundary_interval'].hi)
    wide=curve.bounds_on_variance(Interval(Interval.point(0).lo,Interval.point(4).hi))
    assert wide['active_line'] is None
    assert F(wide['boundary_interval'].lo)<=curve.value_at_r(F(2))
    assert F(wide['boundary_interval'].hi)>=curve.value_at_r(F(0))
    with pytest.raises(ValueError):
        curve.bounds_on_variance(Interval.point('4.0001'))


def test_unattainable_positive_quality_does_not_change_nonempty_boundary():
    geometry=AttainmentGeometry((F(0),),(F(1),),((F(1),F(1)),),(F(1,100),))
    curve=geometry.quality_curve(F(1,100))
    assert not curve['attainable'] and curve['segments']==[]
    assert curve.value_at_r(F(1)) is None and curve.bounds_on_variance(F(1))['boundary_interval'] is None
    assert geometry.nonempty_curve().value_at_r(F(0))==0
    assert geometry.nonempty_curve().value_at_r(F(1))==-FIXED_Z_PLUS
    with pytest.raises(ValueError):
        geometry.quality_curve(F(0))


@pytest.mark.parametrize('change',[
    {'means':(0.0,)},{'standard_deviations':(F(0),)},{'objectives':((F(2),F(0)),)},
    {'thresholds':(F(0),)},{'thresholds':(0.1,)},{'capacity':True},
    {'r_bounds':(F(-1),F(2))},{'z_plus':F(0)}])
def test_invalid_exact_public_inputs_fail(change):
    arguments=dict(means=(F(0),),standard_deviations=(F(1),),objectives=((F(1,2),F(1,2)),),thresholds=(F(1,100),))
    arguments.update(change)
    with pytest.raises((ValueError,TypeError)):
        AttainmentGeometry(**arguments)
