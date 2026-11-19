"""Independent exact contracts for the complete fixed-look output geometry.

All fixtures are synthetic. No original-world probability panel or simulated
responses are evaluated. Portfolio values use exhaustive inclusion/exclusion,
not the production dynamic program. Whole-cell checks use endpoint signs of
affine functions of sqrt(a), with sample points only as an additional check.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import isqrt

import pytest

from research_v3.attainment_distributions import Z_PLUS, verified_single_look_constants
from research_v3.fixed_look_attainment_decision import fixed_look_decision
from research_v3.full_recommendation_geometry import FullRecommendationGeometry


DOMAIN={'theta_bounds':['-1','1'],'variance_multiplier_bounds':['1','4']}
IRRATIONAL_DOMAIN={'theta_bounds':['-1','1'],'variance_multiplier_bounds':['1/2','5/2']}


def sign(value):
    return (value>0)-(value<0)


def affine_radical_sign(intercept,slope,variance):
    """Exact sign of A+B*sqrt(q), independent of production radical helpers."""
    intercept,slope,variance=map(F,(intercept,slope,variance))
    assert variance>=0
    if slope<0:
        return -affine_radical_sign(-intercept,-slope,variance)
    if slope==0 or variance==0:
        return sign(intercept)
    if intercept>=0:
        return 1
    return sign(slope*slope*variance-intercept*intercept)


def radical_interval(variance,digits=12):
    """Rational dyadic bounds using integer square roots, no float sqrt."""
    variance=F(variance)
    scale=2**digits
    floor=isqrt(variance.numerator*scale*scale//variance.denominator)
    lo=F(floor,scale)
    hi=lo if lo*lo==variance else F(floor+1,scale)
    assert lo*lo<=variance<=hi*hi
    return lo,hi


def area(objectives,keys):
    result=F(0)
    for count in range(1,len(keys)+1):
        for group in combinations(keys,count):
            result+=(-1)**(count+1)*(1-max(objectives[k][0] for k in group))*(1-max(objectives[k][1] for k in group))
    return result


@lru_cache(maxsize=None)
def exhaustive_recommendation(objectives,accepted,capacity):
    """The legacy frontier tie contract, independently defined by dominance.

    It is intentionally NOT lexicographic minimization over all accepted
    subsets, which could add a discarded dominated design to an HV tie.
    """
    frontier=[]
    for key in accepted:
        x,y=objectives[key]
        if any((objectives[j][0]<=x and objectives[j][1]<=y and
                (objectives[j]!=(x,y) or j<key)) for j in accepted if j!=key):
            continue
        frontier.append(key)
    candidates=[()]
    for count in range(1,min(capacity,len(frontier))+1):
        candidates.extend(combinations(sorted(frontier),count))
    best=min(candidates,key=lambda keys:(-area(objectives,keys),keys))
    value=area(objectives,best)
    if accepted and not best:
        best=(min(accepted),)
    assert len(best)<=capacity and set(best)<=set(accepted)
    # Check global optimal value over ALL accepted portfolios independently.
    global_best=max(area(objectives,keys) for count in range(min(capacity,len(accepted))+1)
                    for keys in combinations(accepted,count))
    assert value==global_best
    return best,value


def fixture(kind='crossings'):
    if kind=='crossings':
        intercepts=tuple(map(F,('2','2','3','1','3/2','5/2','2','0','-1','4','3','9/4')))
        slopes=tuple(map(F,('1','1','2','1/2','1','1','1/2','1/2','1','1','3/2','1')))
        objectives=tuple(tuple(map(F,p)) for p in (
            ('1/2','1/2'),('1/2','1/2'),('1/10','9/10'),('9/10','1/10'),
            ('1/5','4/5'),('4/5','1/5'),('3/10','7/10'),('7/10','3/10'),
            ('2/5','3/5'),('3/5','2/5'),('1','0'),('0','1')))
    else:
        intercepts=(F(10),)*12
        slopes=(F(1),)*12
        objectives=[(F(1),F(1))]*12
        if kind=='dominated_tie':
            objectives[:3]=[(F(3,5),F(3,5)),(F(1,5),F(1,5)),(F(1,5),F(1,5))]
        elif kind=='zero_hv':
            objectives[:3]=[(F(1),F(1)),(F(1),F(0)),(F(0),F(1))]
        elif kind=='zero_area_tie':
            objectives[:3]=[(F(1),F(0)),(F(1,5),F(1,5)),(F(0),F(1))]
        elif kind=='positive_tie':
            objectives[:2]=[(F(1,2),F(1,2)),(F(1,4),F(2,3))]
        else:
            raise ValueError(kind)
        objectives=tuple(objectives)
    return tuple(-v for v in intercepts),tuple(s/Z_PLUS for s in slopes),objectives


def expected_output(means,scales,objectives,domain,capacity,y,a):
    y,a=F(y),F(a)
    theta_low,theta_high=map(F,domain['theta_bounds'])
    variance_low,variance_high=map(F,domain['variance_multiplier_bounds'])
    empty=y<theta_low or a<variance_low
    effective_theta=min(theta_high,y)
    effective_variance=min(variance_high,a)
    accepted=tuple(k for k in range(len(means)) if not empty and
                   affine_radical_sign(-means[k]-effective_theta,-Z_PLUS*scales[k],effective_variance)>=0)
    keys,hv=exhaustive_recommendation(objectives,accepted,capacity)
    return {'accepted_keys':list(accepted),'recommendation_keys':list(keys),'exact_hypervolume':str(hv),
            'empty_parameter_rectangle':empty,'location_saturated':y>=theta_high,'variance_saturated':a>=variance_high}


def legacy_at_upper(means,scales,objectives,domain,capacity,y,a):
    """Algebraic sufficient-statistic fixture, not a declared sampling run.

    For a>0 the location radicand is exactly one. The chosen T serves solely
    to compare function contracts; no claim connects it to an observed design
    sequence. No response file or sampler is involved.
    """
    constants=verified_single_look_constants(11)
    t,c=F(constants['student_upper_critical']),F(constants['chi_square_lower_critical'])
    a,y=F(a),F(y)
    sse=c*a
    precision=t*t*sse/11 if a else F(1)
    theta_hat=y-1 if a else y
    return fixed_look_decision(theta_hat,sse,precision,12,means,scales,objectives,domain=domain,capacity=capacity)


def check_point(geometry,means,scales,objectives,domain,capacity,y,a):
    output=geometry.evaluate_uncapped(F(y),F(a))
    expected=expected_output(means,scales,objectives,domain,capacity,y,a)
    for key,value in expected.items():
        assert output[key]==value,(key,y,a,output[key],value)
    old=legacy_at_upper(means,scales,objectives,domain,capacity,y,a)
    for key in ('accepted_keys','recommendation_keys','exact_hypervolume','empty_parameter_rectangle'):
        assert output[key]==old[key]
    assert output['location_saturated']==old['theta_upper_cap_applied']
    assert output['variance_saturated']==(F(old['variance_upper_uncapped_exact'])>=F(domain['variance_multiplier_bounds'][1]))
    return output


def affine(boundary):
    assert boundary['kind']=='affine_scale'
    return F(boundary['intercept_exact']),F(boundary['slope_exact'])


def boundary_difference_sign(first,second,variance):
    """Sign(first-second), including the two vertical infinities."""
    left,right=first['kind'],second['kind']
    if left!='affine_scale' or right!='affine_scale':
        order={'negative_infinity':-1,'affine_scale':0,'positive_infinity':1}
        return sign(order[left]-order[right])
    a,b=affine(first)
    c,d=affine(second)
    return affine_radical_sign(a-c,b-d,variance)


def boundary_interval(boundary,variance,digits):
    a,b=affine(boundary)
    lo,hi=radical_interval(variance,digits)
    values=(a+b*lo,a+b*hi)
    return min(values),max(values)


def interior_location(lower,upper,variance):
    """Produce an exact rational strictly between the saved real boundaries."""
    if lower['kind']=='negative_infinity' and upper['kind']=='positive_infinity':
        return F(0)
    for digits in (4,8,16,32,64,128,256):
        if lower['kind']=='negative_infinity':
            lo,_=boundary_interval(upper,variance,digits)
            return lo-1
        if upper['kind']=='positive_infinity':
            _,hi=boundary_interval(lower,variance,digits)
            return hi+1
        _,bottom=boundary_interval(lower,variance,digits)
        top,_=boundary_interval(upper,variance,digits)
        if bottom<top:
            return (bottom+top)/2
    raise AssertionError('No nonempty open location interval was established')


def expected_variance_breaks(means,scales,domain):
    """All rational line intersections, independently squared into a-space."""
    low,high=map(F,domain['variance_multiplier_bounds'])
    theta_low,theta_high=map(F,domain['theta_bounds'])
    lines=[(-m,-Z_PLUS*s) for m,s in zip(means,scales)]
    lines.extend(((theta_low,F(0)),(theta_high,F(0))))
    values={low,high}
    for (a,b),(c,d) in combinations(lines,2):
        if b==d:
            continue
        u=(c-a)/(b-d)
        if u>0 and low<u*u<high:
            values.add(u*u)
    return sorted(values)


def verify_whole_cell(cell,lower,upper,variance_left,variance_right,probe_variance,
                      means,scales,objectives,domain,capacity):
    """Check every design on the whole open cell, not just the probe point.

    Differences of the boundaries are affine in u=sqrt(a), so endpoint
    nonnegativity and strict ordering at an interior point certify the full
    slab inequalities. Saturated variance uses one exact radical endpoint.
    """
    if cell['kind']=='location_lower_boundary':
        assert lower==upper and cell['lower_inclusive'] and cell['upper_inclusive']
    else:
        assert boundary_difference_sign(upper,lower,probe_variance)>0
    for endpoint in (variance_left,variance_right):
        assert boundary_difference_sign(upper,lower,endpoint)>=0
    accepted=tuple(cell['accepted_keys'])
    assert accepted==tuple(sorted(set(accepted)))
    keys,hv=exhaustive_recommendation(objectives,accepted,capacity)
    assert cell['recommendation_keys']==list(keys)
    assert F(cell['exact_hypervolume'])==hv
    if cell['empty_parameter_rectangle']:
        assert not accepted and not keys and hv==0
        theta_low=F(domain['theta_bounds'][0])
        maximum={'kind':'affine_scale','intercept_exact':str(theta_low),'slope_exact':'0'}
        assert upper['kind']=='affine_scale'
        assert all(boundary_difference_sign(maximum,upper,q)>=0 for q in (variance_left,variance_right))
        return
    theta_low,theta_high=map(F,domain['theta_bounds'])
    minimum={'kind':'affine_scale','intercept_exact':str(theta_low),'slope_exact':'0'}
    maximum={'kind':'affine_scale','intercept_exact':str(theta_high),'slope_exact':'0'}
    if cell['kind']=='location_lower_boundary':
        assert boundary_difference_sign(lower,minimum,probe_variance)==0
    elif cell['location_saturated']:
        assert boundary_difference_sign(lower,maximum,probe_variance)==0
        assert upper['kind']=='positive_infinity'
    else:
        assert lower['kind']==upper['kind']=='affine_scale'
        for endpoint in (variance_left,variance_right):
            assert boundary_difference_sign(lower,minimum,endpoint)>=0
            assert boundary_difference_sign(maximum,upper,endpoint)>=0
    for key,(mean,scale) in enumerate(zip(means,scales)):
        design={'kind':'affine_scale','intercept_exact':str(-mean),'slope_exact':str(-Z_PLUS*scale)}
        if cell['kind']=='location_lower_boundary':
            first,second=(design,minimum) if key in accepted else (minimum,design)
        elif cell['location_saturated']:
            first,second=(design,maximum) if key in accepted else (maximum,design)
        else:
            first,second=(design,upper) if key in accepted else (lower,design)
        assert all(boundary_difference_sign(first,second,q)>=0 for q in (variance_left,variance_right)),(key,cell)
        if cell['location_saturated'] and key not in accepted:
            assert boundary_difference_sign(first,second,probe_variance)>0


@pytest.mark.parametrize('capacity',(1,2,3))
@pytest.mark.parametrize('domain',(DOMAIN,IRRATIONAL_DOMAIN))
@pytest.mark.parametrize('kind',('crossings','dominated_tie','zero_hv','zero_area_tie'))
def test_complete_partition_and_every_cell_exact_acceptance_and_tie(kind,domain,capacity):
    means,scales,objectives=fixture(kind)
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=domain,capacity=capacity)
    data=geometry.as_dict()
    expected=expected_variance_breaks(means,scales,domain)
    assert list(map(F,data['variance_breakpoints_exact']))==expected
    assert data['new_simulation_calls']==data['observed_response_reads']==data['integrals_evaluated']==0
    assert len(data['variance_slabs'])==len(expected)-1
    for slab,(left,right) in zip(data['variance_slabs'],zip(expected,expected[1:])):
        assert F(slab['variance_lower_exact'])==left and F(slab['variance_upper_exact'])==right
        assert slab['variance_kind']=='open_interval'
        assert not slab['variance_lower_inclusive'] and not slab['variance_upper_inclusive']
        u=F(slab['probe_scale_exact'])
        assert left<u*u<right and F(slab['evaluated_variance_exact'])==u*u
    boundaries=data['variance_boundary_sections']
    assert len(boundaries)==len(expected)-1
    for slab,a in zip(boundaries,expected[:-1]):
        assert slab['variance_kind']=='singleton'
        assert F(slab['variance_lower_exact'])==F(slab['variance_upper_exact'])==F(slab['evaluated_variance_exact'])==a
        assert slab['probe_scale_exact'] is None
        assert slab['variance_lower_inclusive'] and slab['variance_upper_inclusive']
    saturated=data['variance_saturated_slab']
    assert saturated['variance_kind']=='saturated_half_line' and saturated['variance_saturated']
    assert F(saturated['variance_lower_exact'])==F(saturated['evaluated_variance_exact'])==expected[-1]
    assert saturated['variance_upper_exact'] is None and saturated['probe_scale_exact'] is None
    assert saturated['variance_lower_inclusive']
    for slab in [*data['variance_slabs'],*boundaries,saturated]:
        q=F(slab['evaluated_variance_exact'])
        if slab['variance_kind']=='open_interval':
            left,right=F(slab['variance_lower_exact']),F(slab['variance_upper_exact'])
        else:
            left=right=q
        cells=slab['vertical_cells']
        assert cells[0]['lower_boundary']['kind']=='negative_infinity'
        assert cells[-1]['upper_boundary']['kind']=='positive_infinity'
        assert cells[0]['kind']=='location_empty' and cells[-1]['kind']=='location_saturated'
        for cell in cells:
            lower,upper=cell['lower_boundary'],cell['upper_boundary']
            verify_whole_cell(cell,lower,upper,left,right,q,means,scales,objectives,domain,capacity)
            if cell['kind']=='location_lower_boundary':
                y=F(domain['theta_bounds'][0])
                assert cell['zero_probability_in_original_space']
            else:
                y=interior_location(lower,upper,q)
                assert cell['zero_probability_in_original_space']==(slab['variance_kind']=='singleton')
            result=check_point(geometry,means,scales,objectives,domain,capacity,y,q)
            assert result['slab_id']==slab['slab_id'] and result['cell_id']==cell['cell_id']
            for field in ('accepted_keys','recommendation_keys','exact_hypervolume','empty_parameter_rectangle'):
                assert result[field]==cell[field]
            if upper['kind']=='affine_scale':
                a,b=affine(upper)
                u_lo,u_hi=radical_interval(q,32)
                if b==0 or u_lo==u_hi:
                    boundary_y=a+b*u_lo
                    at_boundary=check_point(geometry,means,scales,objectives,domain,capacity,boundary_y,q)
                    assert (at_boundary['cell_id']==cell['cell_id'])==cell['upper_inclusive']
        # Exact adjacency and endpoint ownership: no gaps or duplicated faces.
        for first,second in zip(cells,cells[1:]):
            assert boundary_difference_sign(first['upper_boundary'],second['lower_boundary'],q)==0
            assert first['upper_inclusive'] != second['lower_inclusive']
        if slab['variance_kind']=='saturated_half_line':
            assert not cells[-1]['zero_probability_in_original_space']
    empty=data['variance_empty_region']
    assert F(empty['variance_raw_lower_exact'])==0 and F(empty['variance_raw_upper_exact'])==expected[0]
    assert empty['all_y'] and not empty['upper_inclusive']
    assert empty['accepted_keys']==empty['recommendation_keys']==[] and F(empty['exact_hypervolume'])==0


def test_as_dict_does_not_expose_mutable_geometry():
    means,scales,objectives=fixture()
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=DOMAIN)
    first=geometry.as_dict()
    first['variance_saturated_slab']['vertical_cells'][-1]['accepted_keys'].append(999)
    second=geometry.as_dict()
    assert 999 not in second['variance_saturated_slab']['vertical_cells'][-1]['accepted_keys']


@pytest.mark.parametrize('domain',(
    {'theta_bounds':['0','0'],'variance_multiplier_bounds':['1','1']},
    {'theta_bounds':['0','0'],'variance_multiplier_bounds':['1/2','5/2']},
    {'theta_bounds':['-1','1'],'variance_multiplier_bounds':['3/2','3/2']},
))
def test_collapsed_public_coordinates_retain_exact_boundary_decision(domain):
    means,scales,objectives=fixture()
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=domain)
    lo,hi=map(F,domain['variance_multiplier_bounds'])
    for y in (-2,-1,0,1,2):
        for a in (F(0),lo,(lo+hi)/2,hi,hi+1):
            check_point(geometry,means,scales,objectives,domain,3,y,a)


def test_sub_float_separated_variance_cuts_and_exact_boundary_ties():
    epsilon=F(1,2**80)
    intercepts=(F(3),F(9,2)+epsilon,F(9,2)-epsilon,*([F(-10)]*9))
    slope_magnitudes=(F(1),F(2),F(2),*([F(1)]*9))
    means=tuple(-x for x in intercepts)
    scales=tuple(x/Z_PLUS for x in slope_magnitudes)
    objectives=tuple((F(i,11),1-F(i,11)) for i in range(12))
    domain={'theta_bounds':['-10','10'],'variance_multiplier_bounds':['1','4']}
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=domain)
    data=geometry.as_dict()
    cuts=list(map(F,data['variance_breakpoints_exact']))
    assert cuts==expected_variance_breaks(means,scales,domain)
    assert min(b-a for a,b in zip(cuts,cuts[1:]))<F(1,10**20)
    for slab in data['variance_slabs']:
        a,b=F(slab['variance_lower_exact']),F(slab['variance_upper_exact'])
        u=F(slab['probe_scale_exact'])
        assert a<u*u<b
        for cell in slab['vertical_cells']:
            verify_whole_cell(cell,cell['lower_boundary'],cell['upper_boundary'],a,b,u*u,
                              means,scales,objectives,domain,3)
    for u in (F(3,2)-epsilon,F(3,2)+epsilon):
        y=3-u
        output=check_point(geometry,means,scales,objectives,domain,3,y,u*u)
        assert 0 in output['accepted_keys']


@pytest.mark.parametrize('capacity',(1,2,3))
@pytest.mark.parametrize('domain',(DOMAIN,IRRATIONAL_DOMAIN))
def test_uncapped_saturation_empty_intersection_and_rational_boundaries(capacity,domain):
    means,scales,objectives=fixture()
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=domain,capacity=capacity)
    lo,hi=map(F,domain['variance_multiplier_bounds'])
    points=[(-2,0),(-2,lo),(-1,lo),(0,lo),(1,lo),(2,lo),
            (0,lo/2),(0,hi),(0,hi+1),(2,hi),(2,hi+1),(-2,hi+1)]
    for y,a in points:
        check_point(geometry,means,scales,objectives,domain,capacity,y,a)
    # The saturated faces represent half-lines/regions in the raw coordinates.
    for y in (F(-1),F(0),F(1),F(2),F(8)):
        reference=check_point(geometry,means,scales,objectives,domain,capacity,y,hi)
        for a in (hi+1,hi+100):
            actual=check_point(geometry,means,scales,objectives,domain,capacity,y,a)
            assert actual['accepted_keys']==reference['accepted_keys']
            assert actual['recommendation_keys']==reference['recommendation_keys']
    for a in (lo,(lo+hi)/2,hi,hi+1):
        reference=check_point(geometry,means,scales,objectives,domain,capacity,1,a)
        for y in (F(2),F(100)):
            actual=check_point(geometry,means,scales,objectives,domain,capacity,y,a)
            assert actual['accepted_keys']==reference['accepted_keys']


@pytest.mark.parametrize('kind,capacity,keys',(
    ('dominated_tie',3,[1]),('zero_hv',3,[0]),('zero_area_tie',1,[1]),
    ('zero_area_tie',2,[0,1]),('zero_area_tie',3,[0,1]),('positive_tie',1,[0]),
))
def test_actual_deterministic_frontier_and_zero_hv_ties(kind,capacity,keys):
    means,scales,objectives=fixture(kind)
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=DOMAIN,capacity=capacity)
    for y,a in ((0,1),(1,4),(100,100)):
        result=check_point(geometry,means,scales,objectives,DOMAIN,capacity,y,a)
        assert result['accepted_keys']==list(range(12))
        assert result['recommendation_keys']==keys


def test_design_line_equalities_and_coincident_lines_are_accepted():
    means,scales,objectives=fixture()
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=DOMAIN)
    for u in (F(1),F(5,4),F(3,2),F(7,4),F(2)):
        for key in range(12):
            y=-means[key]-Z_PLUS*scales[key]*u
            if -1<=y<=1:
                result=check_point(geometry,means,scales,objectives,DOMAIN,3,y,u*u)
                assert key in result['accepted_keys']
        coincident=-means[0]-Z_PLUS*scales[0]*u
        result=check_point(geometry,means,scales,objectives,DOMAIN,3,coincident,u*u)
        assert (0 in result['accepted_keys'])==(1 in result['accepted_keys'])


@pytest.mark.parametrize('capacity',(0,4,True,F(2)))
def test_invalid_capacity_rejected(capacity):
    means,scales,objectives=fixture()
    with pytest.raises((ValueError,TypeError)):
        FullRecommendationGeometry(means,scales,objectives,domain=DOMAIN,capacity=capacity)


def test_negative_raw_variance_rejected():
    means,scales,objectives=fixture()
    geometry=FullRecommendationGeometry(means,scales,objectives,domain=DOMAIN)
    with pytest.raises((ValueError,TypeError)):
        geometry.evaluate_uncapped(F(0),F(-1))
