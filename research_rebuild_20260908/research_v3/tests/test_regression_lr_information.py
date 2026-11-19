"""Synthetic mathematical checks of joint-LR support; no study data or sampler."""
from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.regression_information import RegressionPublicProblem,prepare_design,RegressionStatistics,Z_PLUS
from research_v3.regression_lr_distribution import critical_values
import research_v3.regression_lr_information as lr


def number(value):
    value=F(value);return mp.mpf(value.numerator)/value.denominator


@lru_cache(None)
def fixture(n=60,bounds=(F(-7,10),F(-1,5))):
    features=tuple((F(1),)+tuple(F((i//2**j)%2) for j in range(5)) for i in range(n))
    p=RegressionPublicProblem(features,tuple(F(2,5) for _ in range(n)),
        tuple((F(i,n),F(n-i,n)) for i in range(n)),(F(0),)*n,intercept_bounds=bounds)
    return p,prepare_design(p,range(n))


def snapshot(n=60,location=F(-1,2),width=F(0)):
    coefficients=(location,F(-1,50),F(-1,20),F(-1,30),F(-1,25),F(-1,40))
    boxes=tuple(Interval(Interval.point(x-width).lo,Interval.point(x+width).hi) for x in coefficients)
    return {'coefficient_intervals':boxes,'sse':Interval.point(n-6)}


def exact_support_maximum(p,d,key,coefficients,w,c):
    """Independent high-precision concave maximization on the actual slice set."""
    n=d.sample_size;w=number(w);c=number(c);cov=number(d.inverse_precision[0][0])
    b=[number(x) for x in coefficients];phi=p.features[key]
    h=sum(number(phi[i]*d.inverse_precision[i][j]*phi[j]) for i in range(6) for j in range(6))
    cross=sum(number(d.inverse_precision[0][j]*phi[j]) for j in range(6))
    perpendicular=h-cross*cross/cov
    if abs(perpendicular)<mp.mpf('1e-100'): perpendicular=mp.mpf(0)
    l,u=map(number,p.intercept_bounds);v0,v1=map(number,p.variance_bounds)
    distance=max(l-b[0],b[0]-u,mp.mpf(0));minimum=distance**2/cov
    def radius(v):return v*(c+n-n*mp.log(n*v/w))-w
    peak=min(v1,max(v0,w*mp.exp(c/n)/n))
    if radius(peak)<minimum:return None
    if radius(v0)<minimum:
        a,z=v0,peak
        for _ in range(350):
            mid=(a+z)/2
            if radius(mid)<minimum:a=mid
            else:z=mid
        v0=z
    if radius(v1)<minimum:
        a,z=peak,v1
        for _ in range(350):
            mid=(a+z)/2
            if radius(mid)<minimum:z=mid
            else:a=mid
        v1=a
    mean=sum(number(x)*y for x,y in zip(phi,b))+number(p.offsets[key])
    def risk(v):
        r=max(mp.mpf(0),radius(v))
        optimum=b[0]+cross*mp.sqrt(r/h)
        face=min(u,max(l,optimum))
        remaining=max(mp.mpf(0),r-(face-b[0])**2/cov)
        return mean+cross/cov*(face-b[0])+mp.sqrt(perpendicular*remaining)+number(Z_PLUS*p.scales[key])*mp.sqrt(v)
    left,right=v0,v1
    for _ in range(250):
        a=(2*left+right)/3;z=(left+2*right)/3
        if risk(a)<risk(z):left=a
        else:right=z
    return max(risk(v0),risk(v1),risk((left+right)/2))


def test_radius_and_derivative_outward_at_exact_and_interval_sse():
    with mp.workdps(150):
        for n in (60,240,960):
            sse=Interval(Decimal(n-7),Decimal(n-5));c=F(15);v=F(7,6)
            r,dr=lr.lr_radius(v,sse,c,n)
            for w in (F(n-7),F(n-6),F(n-5)):
                log=mp.log(n*number(v)/number(w))
                expected=number(v)*(number(c)+n-n*log)-number(w)
                slope=number(c)-n*log
                assert number(r.lo)<=expected<=number(r.hi)
                assert number(dr.lo)<=slope<=number(dr.hi)


def test_exact_affine_envelope_uses_all_intersections_and_negative_maxima():
    assert lr.affine_envelope_maximum([(F(2),F(-1)),(F(-2),F(3))],(F(0),F(2)))==(F(1),F(1))
    assert lr.affine_envelope_maximum([(F(1),F(-5)),(F(-1),F(-3))],(F(0),F(2)))==(F(-4),F(1))
    assert lr.affine_envelope_maximum([], (F(0),F(1)))==(None,None)


def test_uncertain_derivative_padding_bounds_every_concave_member():
    f=Interval(Decimal('-2'),Decimal('-1'));d=Interval(Decimal('-3'),Decimal('4'))
    line,pad=lr._common_affine(f,d,F(3,4),(F(1,2),F(8,5)))
    assert pad==F(7,2)*F(17,20)
    for v in (F(1,2),F(3,4),F(1),F(8,5)):
        for value in (F(-2),F(-1)):
            for slope in (F(-3),F(0),F(4)):
                actual=value+slope*(v-F(3,4))-(v-F(3,4))**2
                assert actual<=line[0]*v+line[1]


@pytest.mark.parametrize('location',[F(-1,2),F(-7,10),F(-1,5)])
def test_full_risk_grids_enclose_independent_slab_global_optimization(location):
    p,d=fixture();s=snapshot(location=location);cal=critical_values(60)
    result=lr.recommend_from_snapshot(p,s,d,cal)
    assert len(result['upper_risk_grid'])==60 and not result['numerical_abstention']
    q=F(result['risk_quantum_exact']);coeff=[F(x.lo) for x in s['coefficient_intervals']]
    with mp.workdps(140):
        for key in (0,1,7,13,31,59):
            actual=exact_support_maximum(p,d,key,coeff,54,F(cal['c_upper']))
            assert actual is not None
            assert number(result['lower_risk_grid'][key]*q)<=actual<=number(result['upper_risk_grid'][key]*q)
    assert result['accepted_keys']==[k for k,u in enumerate(result['upper_risk_grid']) if u<=0]
    for lo,hi,gap,converged in zip(result['lower_risk_grid'],result['upper_risk_grid'],result['per_design_gap_grid'],result['optimization_converged']):
        assert gap==hi-lo
        if converged: assert gap*q<=F(1,10**8)+2*q


def test_statistic_intervals_bound_all_their_real_members():
    p,d=fixture();s=snapshot(width=F(1,10**12));s['sse']=Interval(Decimal('53.999999999999'),Decimal('54.000000000001'))
    cal=critical_values(60);r=lr.recommend_from_snapshot(p,s,d,cal)
    with mp.workdps(140):
        for side in ('lo','hi'):
            coeff=[F(getattr(x,side)) for x in s['coefficient_intervals']]
            for key in (0,7,31):
                value=exact_support_maximum(p,d,key,coeff,F(getattr(s['sse'],side)),F(cal['c_upper']))
                assert number(F(r['lower_risk_grid'][key],10**12))<=value<=number(F(r['upper_risk_grid'][key],10**12))


@pytest.mark.parametrize('n',[60,240,960])
def test_prespecified_degrees_and_full_design_resource_accounting(n):
    p,d=fixture(n);r=lr.recommend_from_snapshot(p,snapshot(n),d,critical_values(n))
    assert r['degrees']==n-6 and r['budget']==n and r['regression_rank']==6
    assert len(r['upper_risk_grid'])==n
    assert all(1<=v<=12 for v in r['evaluations_per_design'])
    assert sum(r['support_branch_counts'].values())==n
    assert sum(r['point_evaluation_branch_counts'].values())==sum(r['evaluations_per_design'])
    assert r['new_simulator_calls']==r['saved_response_records_read']==0


@pytest.mark.parametrize('w',[Interval.point(0),Interval(Decimal(0),Decimal(1))])
def test_nonpositive_sse_abstention_is_not_false_parameter_emptiness(w):
    p,d=fixture();s=snapshot();s['sse']=w
    r=lr.recommend_from_snapshot(p,s,d,critical_values(60))
    assert r['numerical_abstention'] and not r['empty_parameter_intersection']
    assert r['status']=='sse_interval_not_strictly_positive' and r['upper_risk_grid']==[]


@pytest.mark.parametrize('location',[F(-10),F(10)])
def test_reliably_empty_intercept_intersection_abstains(location):
    p,d=fixture();r=lr.recommend_from_snapshot(p,snapshot(location=location),d,critical_values(60))
    assert r['empty_parameter_intersection'] and not r['numerical_abstention']
    assert r['recommended_keys']==r['upper_risk_grid']==[]


def test_no_common_feasible_point_keeps_null_lower_not_zero():
    p,d=fixture();s=snapshot();s['coefficient_intervals']=(Interval(Decimal(-100),Decimal(100)),)+s['coefficient_intervals'][1:]
    r=lr.recommend_from_snapshot(p,s,d,critical_values(60),max_evaluations_per_design=1)
    assert not r['empty_parameter_intersection']
    assert r['lower_risk_grid']==[None]*60
    assert r['per_design_gap_grid']==[None]*60 and r['missing_finite_lower_count']==60
    assert r['nonconverged_design_count']==60 and not r['accepted_keys']


def test_unmet_tolerance_does_not_drop_a_valid_negative_risk_upper():
    p,d=fixture(bounds=(F(-3),F(-1)))
    r=lr.recommend_from_snapshot(p,snapshot(location=F(-2)),d,critical_values(60),
        optimization_tolerance=F(1,10**100),max_evaluations_per_design=1)
    assert r['nonconverged_design_count']==60
    assert len(r['accepted_keys'])==60 and all(x<0 for x in r['lower_risk_grid'])
    assert all(x<=0 for x in r['upper_risk_grid'])


def test_nonbinary_public_boundary_proposals_are_clamped_and_exactly_recorded(monkeypatch):
    p,d=fixture();outside=F.from_float(float(F(8,5)))
    assert outside>F(8,5)
    monkeypatch.setattr(lr,'_float_proposals',lambda *args:[outside]*60)
    r=lr.recommend_from_snapshot(p,snapshot(),d,critical_values(60),max_evaluations_per_design=1)
    assert r['proposal_variance_exact_overrides']=={str(k):'8/5' for k in range(60)}
    assert all(x==[] for x in r['additional_variance_points_exact'])


def test_pure_intercept_lower_slab_contact_has_no_invalid_flat_tangent():
    inverse=tuple(tuple(F(i==j) for j in range(6)) for i in range(6))
    phi=(F(1),)+(F(0),)*5;estimate=(Interval.point(F(-17,10)),)+(Interval.point(0),)*5
    direction=lr._Direction(phi,(F(1),F(1),F(0),F(0)),F(1,10),F(0),estimate[0])
    e=lr._point_evidence(direction,F(1),estimate,Interval.point(60),F(1),60,inverse,(F(-7,10),F(-1,5)))
    # Exact R(1)=1 and upper intercept=-.7: left contact of feasible slices.
    if e['line']:
        line,_=lr._common_affine(e['value'],e['derivative'],F(1),(F(1,2),F(8,5)))
        with mp.workdps(140):
            v=mp.mpf('1.001');r=v*(61-60*mp.log(v))-60
            actual=mp.mpf('-1.7')+mp.sqrt(r)+number(Z_PLUS*F(1,10))*mp.sqrt(v)
            assert actual<=number(line[0])*v+number(line[1])
    else:
        assert e['branch'] in ('support_branch_unresolved','slice_not_proved_common_feasible')


@pytest.mark.parametrize('field,value',[('regression_rank',1),('sample_size',240),('degrees',59),
    ('cdf_interval_at_upper',['.94','1']),('delta','1/10'),('c_upper','0')])
def test_mismatched_or_unproved_calibration_is_rejected(field,value):
    p,d=fixture();cal=critical_values(60);cal[field]=value
    with pytest.raises(ValueError):lr.recommend_from_snapshot(p,snapshot(),d,cal)


@pytest.mark.parametrize('kwargs',[{'quantum':.0001},{'optimization_tolerance':0},
    {'max_evaluations_per_design':True},{'max_evaluations_per_design':0}])
def test_invalid_numerical_contract_is_rejected(kwargs):
    p,d=fixture()
    with pytest.raises((ValueError,TypeError)):lr.recommend_from_snapshot(p,snapshot(),d,critical_values(60),**kwargs)


def test_ambient_decimal_context_does_not_change_bounds():
    p,d=fixture();cal=critical_values(60);s=snapshot()
    expected=lr.recommend_from_snapshot(p,s,d,cal)
    with localcontext() as context:
        context.prec=8
        actual=lr.recommend_from_snapshot(p,s,d,cal)
    assert actual==expected


def test_statistics_wrapper_uses_same_authenticated_snapshot():
    p,d=fixture();stats=RegressionStatistics(p)
    for k in range(60):stats.observe(k,float(-.5+.4*((k%7)-3)/3))
    calibration=critical_values(60)
    assert lr.recommend(p,stats,d,calibration)==lr.recommend_from_snapshot(p,stats.snapshot(d),d,calibration)
