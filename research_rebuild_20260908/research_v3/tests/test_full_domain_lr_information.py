"""Synthetic response-free tests, including a full 3125-direction bound check."""
import ast
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import inspect
import time

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.regression_information import RegressionPublicProblem, prepare_design, Z_PLUS
from research_v3 import full_domain_lr_information as new
from research_v3 import regression_lr_information as old
from research_v3 import full_domain_lr_calibration as calibration


@lru_cache(None)
def fixture(n):
    # Deliberately a synthetic repeated-feature design, not the study grid.
    features=tuple((F(1),)+tuple(F((i//2**j)%2) for j in range(5)) for i in range(n))
    p=RegressionPublicProblem(features,(F(2,5),)*n,
        tuple((F(i,n),F(n-i,n)) for i in range(n)),(F(0),)*n)
    return p,prepare_design(p,range(n))


def snapshot(n,location=F(-1,2)):
    values=(location,F(-1,50),F(-1,20),F(-1,30),F(-1,25),F(-1,40))
    return {'coefficient_intervals':tuple(Interval.point(v) for v in values),
            'sse':Interval.point(n-6)}


def fixed_conservative_calibration(n):
    # A single prechosen c=16 check for synthetic tests. No critical search.
    cdf=calibration.cdf_record(16,n)['cdf_interval']
    assert F(cdf[0])>=F(19,20)
    return {'verified':True,'sample_size':n,'regression_rank':6,'degrees':n-6,
            'delta':'1/20','target':'19/20','c_upper':'16','cdf_interval_at_upper':cdf}


def number(x):
    x=F(x);return mp.mpf(x.numerator)/x.denominator


def independent_maximum(p,d,key,b,w,c):
    """High-precision direct slab optimization; not a production bound."""
    n=d.sample_size; w=number(w); c=number(c); b=list(map(number,b))
    phi=list(map(number,p.features[key])); cov=number(d.inverse_precision[0][0])
    h=sum(phi[i]*number(d.inverse_precision[i][j])*phi[j] for i in range(6) for j in range(6))
    cross=sum(number(d.inverse_precision[0][j])*phi[j] for j in range(6))
    perpendicular=max(mp.mpf(0),h-cross*cross/cov)
    l,u=map(number,p.intercept_bounds); vl,vu=map(number,p.variance_bounds)
    minimum=max(l-b[0],b[0]-u,mp.mpf(0))**2/cov
    def radius(v):return v*(c+n-n*mp.log(n*v/w))-w
    peak=min(vu,max(vl,w*mp.exp(c/n)/n))
    assert radius(peak)>=minimum
    if radius(vl)<minimum:
        left,right=vl,peak
        for _ in range(250):
            mid=(left+right)/2
            if radius(mid)<minimum:left=mid
            else:right=mid
        vl=right
    if radius(vu)<minimum:
        left,right=peak,vu
        for _ in range(250):
            mid=(left+right)/2
            if radius(mid)<minimum:right=mid
            else:left=mid
        vu=left
    mean=sum(x*y for x,y in zip(phi,b))+number(p.offsets[key])
    def risk(v):
        r=max(mp.mpf(0),radius(v))
        face=min(u,max(l,b[0]+cross*mp.sqrt(r/h)))
        remaining=max(mp.mpf(0),r-(face-b[0])**2/cov)
        return mean+cross*(face-b[0])/cov+mp.sqrt(perpendicular*remaining)+number(Z_PLUS*p.scales[key])*mp.sqrt(v)
    left,right=vl,vu
    for _ in range(200):
        a=(2*left+right)/3; z=(left+2*right)/3
        if risk(a)<risk(z):left=a
        else:right=z
    return max(risk(vl),risk(vu),risk((left+right)/2))


def test_extended_orchestration_is_ast_identical_to_old_rule():
    original=ast.parse(inspect.getsource(old.recommend_from_snapshot)).body[0]
    extended=ast.parse(inspect.getsource(new._recommend_extended)).body[0]
    extended.name=original.name
    assert ast.dump(original,include_attributes=False)==ast.dump(extended,include_attributes=False)
    for name in ('_point_evidence','_common_affine','_radius_upper','_float_proposals',
                 '_slab_support','lr_radius','affine_envelope_maximum'):
        assert getattr(new,name) is getattr(old,name)


def test_960_delegation_and_extended_orchestration_preserve_every_record_field():
    p,d=fixture(960); s=snapshot(960); cal=fixed_conservative_calibration(960)
    expected=old.recommend_from_snapshot(p,s,d,cal,max_evaluations_per_design=2)
    actual=new.recommend_from_snapshot(p,s,d,cal,max_evaluations_per_design=2)
    assert actual==expected
    assert new._recommend_extended(p,s,d,cal,max_evaluations_per_design=2)==expected


def test_3125_full_grid_bounds_independent_global_support_and_resource_limit():
    p,d=fixture(3125); s=snapshot(3125); cal=fixed_conservative_calibration(3125)
    started=time.monotonic()
    result=new.recommend_from_snapshot(p,s,d,cal)
    elapsed=time.monotonic()-started
    assert result['budget']==3125 and result['degrees']==3119
    assert len(result['upper_risk_grid'])==3125
    assert max(result['evaluations_per_design'])<=12
    assert result['new_simulator_calls']==result['saved_response_records_read']==0
    assert result['accepted_keys']==[i for i,u in enumerate(result['upper_risk_grid']) if u<=0]
    quantum=F(result['risk_quantum_exact'])
    b=[F(value.lo) for value in s['coefficient_intervals']]
    with mp.workdps(110):
        for key in (0,1,7,13,31,3124):
            expected=independent_maximum(p,d,key,b,3119,16)
            lo=result['lower_risk_grid'][key];hi=result['upper_risk_grid'][key]
            assert lo is not None
            assert number(lo*quantum)<=expected<=number(hi*quantum)
    for lo,hi,gap,converged in zip(result['lower_risk_grid'],result['upper_risk_grid'],
                                  result['per_design_gap_grid'],result['optimization_converged']):
        assert gap==(None if lo is None else hi-lo)
        if converged: assert gap*quantum<=F(1,10**8)+2*quantum
    print(f'\nSYNTHETIC full3125: {elapsed:.6f}s; point evaluations={sum(result["evaluations_per_design"])}; '
          f'unmet precision={result["nonconverged_design_count"]}')


def test_zero_sse_is_numerical_abstention_not_parameter_empty():
    p,d=fixture(3125);s=snapshot(3125);s['sse']=Interval(Decimal(0),Decimal(1))
    result=new.recommend_from_snapshot(p,s,d,fixed_conservative_calibration(3125))
    assert result['numerical_abstention'] and not result['empty_parameter_intersection']
    assert result['upper_risk_grid']==result['recommended_keys']==[]


def test_proved_empty_parameter_intersection_is_separate():
    p,d=fixture(3125)
    result=new.recommend_from_snapshot(p,snapshot(3125,location=F(10)),d,
                                       fixed_conservative_calibration(3125))
    assert result['empty_parameter_intersection'] and not result['numerical_abstention']
    assert result['recommended_keys']==[]


@pytest.mark.parametrize('field,value',[('sample_size',960),('degrees',3118),('regression_rank',1),
    ('verified',False),('delta','1/10'),('target','9/10'),('cdf_interval_at_upper',['.94','1'])])
def test_mismatched_or_insufficient_calibration_is_rejected(field,value):
    p,d=fixture(3125);cal=fixed_conservative_calibration(3125);cal[field]=value
    with pytest.raises(ValueError):new.recommend_from_snapshot(p,snapshot(3125),d,cal)


def test_adapter_rejects_preexisting_other_budget_instead_of_silent_extension():
    p,d=fixture(60)
    with pytest.raises(ValueError):new.recommend_from_snapshot(p,snapshot(60),d,{})


@pytest.mark.parametrize('kwargs',[{'max_evaluations_per_design':0},
    {'max_evaluations_per_design':True},{'max_evaluations_per_design':65},
    {'optimization_tolerance':F(0)},{'quantum':F(0)}])
def test_resource_and_grid_validation_remain_strict(kwargs):
    p,d=fixture(3125)
    with pytest.raises(ValueError):
        new.recommend_from_snapshot(p,snapshot(3125),d,fixed_conservative_calibration(3125),**kwargs)


def test_n3125_radius_encloses_each_positive_sse_member_and_derivative():
    sse=Interval(Decimal('3118.99999999999'),Decimal('3119.00000000001'))
    value,derivative=new.lr_radius(F(21,20),sse,F(16),3125)
    with mp.workdps(110):
        for w in (F(sse.lo),F(3119),F(sse.hi)):
            log=mp.log(3125*number(F(21,20))/number(w))
            expected=number(F(21,20))*(16+3125-3125*log)-number(w)
            slope=16-3125*log
            assert number(value.lo)<=expected<=number(value.hi)
            assert number(derivative.lo)<=slope<=number(derivative.hi)
