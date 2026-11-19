"""Independent exact-statistic and support checks; no simulator is used."""
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F
from itertools import combinations, product
import math

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.regression_distributions import critical_values
from research_v3.regression_information import (
    RegressionPublicProblem, RegressionStatistics, PreparedDesign,
    prepare_design, load_prepared_design, recommend, _slab_support, _digest,
    Z_PLUS, DEFAULT_QUANTUM)


def public(rank=6,n=60,**overrides):
    features=[(F(1),)+tuple(F((i//(2**j))%2) for j in range(5)) for i in range(n)] if rank==6 else [(F(1),)]*n
    values=dict(features=features,scales=[F(1,4)+F(i%3,16) for i in range(n)],
                objectives=[(F(i,n),F(n-i,n)) for i in range(n)],offsets=[F(0)]*n)
    values.update(overrides)
    return RegressionPublicProblem(**values)


def fill(p,keys,responses):
    stats=RegressionStatistics(p)
    for k,y in zip(keys,responses): stats.observe(k,y)
    return stats


def solve(matrix,rhs):
    """Independent augmented elimination of the normal equations."""
    a=[list(row)+[value] for row,value in zip(matrix,rhs)]
    for j in range(len(a)):
        pivot=next(i for i in range(j,len(a)) if a[i][j])
        a[j],a[pivot]=a[pivot],a[j]
        value=a[j][j]
        for k in range(j,len(a)+1): a[j][k]/=value
        for i in range(len(a)):
            if i!=j:
                value=a[i][j]
                for k in range(j,len(a)+1): a[i][k]-=value*a[j][k]
    return tuple(row[-1] for row in a)


def exact_statistics(p,keys,responses):
    ys=[F.from_float(y)-p.offsets[k] for k,y in zip(keys,responses)]
    matrix=[[sum((p.features[k][i]*p.features[k][j]/p.scales[k]**2 for k in keys),F(0))
             for j in range(p.rank)] for i in range(p.rank)]
    rhs=[sum((p.features[k][j]*y/p.scales[k]**2 for k,y in zip(keys,ys)),F(0)) for j in range(p.rank)]
    beta=solve(matrix,rhs)
    sse=sum(((y-sum((x*b for x,b in zip(p.features[k],beta)),F(0)))**2/p.scales[k]**2
             for k,y in zip(keys,ys)),F(0))
    return beta,sse


def contains(interval,value):
    assert F(interval.lo)<=value<=F(interval.hi)


def number(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def interval(low,high=None):
    return Interval(Decimal(low),Decimal(low if high is None else high))


def geometry(phi,inverse):
    h=sum((phi[i]*inverse[i][j]*phi[j] for i in range(len(phi)) for j in range(len(phi))),F(0))
    w=sum((inverse[0][j]*phi[j] for j in range(len(phi))),F(0))
    sh=sum((phi[i]*inverse[i][j]*phi[j] for i in range(1,len(phi)) for j in range(1,len(phi))),F(0))
    return h,w,sh,h-w*w/inverse[0][0]


@pytest.mark.parametrize('rank',[1,6])
def test_exact_original_binary64_wls_and_residual_identity(rank):
    offsets=[F(i%7,19) for i in range(60)] if rank==1 else [F(0)]*60
    p=public(rank,offsets=offsets)
    keys=tuple(range(60));d=prepare_design(p,keys)
    ys=[float(-.4+.17*((i%7)-3)+.013*i) for i in keys]
    estimates,sse=exact_statistics(p,keys,ys)
    snap=fill(p,keys,ys).snapshot(d)
    for box,value in zip(snap['coefficient_intervals'],estimates):
        contains(box,value)
        assert F(box.hi)-F(box.lo)<F(1,10**68)
    contains(snap['sse'],sse)
    assert F.from_float(ys[1])!=F(str(ys[1]))


@pytest.mark.parametrize('rank',[1,6])
def test_full_domain_geometry_and_cache_roundtrip(rank):
    p=public(rank,n=75);d=prepare_design(p,range(60))
    for phi,stored in zip(p.features,d.geometry):
        assert stored==geometry(phi,d.inverse_precision)
    for restored in (load_prepared_design(p,d.as_dict()),PreparedDesign.from_dict(p,d.as_dict())):
        assert restored.as_dict()==d.as_dict()


@pytest.mark.parametrize('kind',['digest','public','inverse','column','geometry','sample_size'])
def test_cache_rejects_changed_identity_or_internally_invalid_record(kind):
    p=public();record=prepare_design(p,range(60)).as_dict()
    if kind=='digest': record['sampling_keys'][0]=59
    elif kind=='public': record['public_identity']='wrong'
    elif kind=='inverse': record['inverse_precision_exact'][0][0]='1'
    elif kind=='column': record['geometry_columns'][0]='not_leverage'
    elif kind=='geometry': record['design_geometry_exact'][0][0]='0'
    else: record['sample_size']=61
    if kind!='digest': record['prepared_identity']=_digest({k:v for k,v in record.items() if k!='prepared_identity'})
    with pytest.raises(ValueError): load_prepared_design(p,record)


def test_rank_deficiency_and_repeated_keys_are_rejected():
    p=public(features=[(1,0,0,0,0,0)]*60)
    with pytest.raises(ValueError,match='rank deficient'): prepare_design(p,range(60))
    with pytest.raises(ValueError): prepare_design(public(),[0]*60)


@pytest.mark.parametrize('change',[{'offsets':[F(1)]*60},{'features':[(2,0,0,0,0,0)]*60},
    {'scales':[.3]*60},{'capacity':True},{'variance_bounds':(0,1)},{'intercept_bounds':(1,0)}])
def test_public_information_contract_rejects_invalid_or_hidden_offset(change):
    with pytest.raises((ValueError,TypeError)): public(**change)


def test_response_validation_and_exact_order_binding():
    p=public(1);s=RegressionStatistics(p)
    for bad in (F(1,2),1,float('nan'),float('inf')):
        with pytest.raises(TypeError): s.observe(0,bad)
    for bad in (True,-1,60):
        with pytest.raises(ValueError): s.observe(bad,.2)
    s.observe(0,.2)
    with pytest.raises(ValueError): s.observe(0,.3)
    for k in range(1,60): s.observe(k,.1)
    with pytest.raises(ValueError): s.snapshot(prepare_design(p,reversed(range(60))))


@pytest.mark.parametrize('case',['inside','upper','lower','intercept','fallback','zero_radius'])
def test_slab_support_against_independent_analytic_solution(case):
    # Two nonzero coordinates embedded in the supported six-coefficient model.
    c=[[F(i==j) for j in range(6)] for i in range(6)]
    phi=(F(1),F(1),F(0),F(0),F(0),F(0))
    estimates=[interval('0') for _ in range(6)];r2=interval('1');bounds=(F(-2),F(2))
    if case=='upper': bounds=(F(-1,5),F(1,5))
    elif case=='lower':
        c[0][1]=c[1][0]=F(-9,10);phi=(F(1),F(2),F(0),F(0),F(0),F(0));bounds=(F(-1,5),F(1,5))
    elif case=='intercept': phi=(F(1),F(0),F(0),F(0),F(0),F(0));bounds=(F(-1,5),F(1,5))
    elif case=='fallback': estimates[0]=interval('-.8','.8');bounds=(F(-1,5),F(1,5))
    elif case=='zero_radius': r2=interval('0')
    g=geometry(phi,c)
    result,branch=_slab_support(phi,g,c,estimates,r2,bounds)
    expected={'inside':'unrestricted_optimum_inside_slab','upper':'upper_slab_face','lower':'lower_slab_face',
              'intercept':'intercept_only_exact','fallback':'conservative_prior_cauchy_outer','zero_radius':'unrestricted_optimum_inside_slab'}
    assert branch==expected[case]
    with mp.workdps(170):
        for b0 in ([F(-3,4),F(0),F(3,4)] if case=='fallback' else [F(0)]):
            h,w,_,ch=g;rad=F(r2.hi)
            intercept=number(b0)+number(w)*mp.sqrt(number(rad/h))
            face=min(max(intercept,number(bounds[0])),number(bounds[1]))
            remaining=number(rad)-(face-number(b0))**2/number(c[0][0])
            assert remaining>=0
            support=number(b0)+number(w/c[0][0])*(face-number(b0))+mp.sqrt(number(ch)*remaining)
            assert number(result.hi)>=support
            if case!='fallback': assert number(result.lo)<=support


def test_face_tangency_and_fallback_retain_public_intercept_upper():
    c=tuple(tuple(F(i==j) for j in range(6)) for i in range(6))
    phi=(F(1),F(1),F(0),F(0),F(0),F(0));g=geometry(phi,c)
    estimates=(interval('-1'),)+(interval('0'),)*5
    result,branch=_slab_support(phi,g,c,estimates,interval('1'),(F(0),F(1)))
    assert branch=='lower_slab_face' and F(result.lo)<=0<=F(result.hi)
    estimates=(interval('-.8','.8'),)+(interval('0'),)*5
    result,branch=_slab_support(phi,g,c,estimates,interval('1'),(F(-1,5),F(1,5)))
    assert branch=='conservative_prior_cauchy_outer'
    assert result.hi<Decimal('1.20000000000000000000000000000000000001')


def test_zero_residuals_are_intersected_with_known_nonnegative_sse():
    p=public(1);d=prepare_design(p,range(60));s=fill(p,range(60),[.1]*60)
    snap=s.snapshot(d);contains(snap['sse'],F(0))
    result=recommend(p,s,d,critical_values(59,1))
    assert result['variance_intersection_empty']
    assert result['upper_risk_grid']==[] and result['recommended_keys']==[]


@pytest.mark.parametrize('rank',[1,6])
def test_recommendation_matches_independent_support_grid_and_exact_hv(rank):
    p=public(rank);d=prepare_design(p,range(60))
    ys=[float(-.49+.4*((i%7)-3)/3) for i in range(60)]
    s=fill(p,range(60),ys);cal=critical_values(60-rank,rank)
    result=recommend(p,s,d,cal)
    assert not result['empty_parameter_intersection']
    beta,w=exact_statistics(p,range(60),ys)
    with mp.workdps(170):
        r2=number(F(cal['ellipsoid_coefficient_upper'])*w/(60-rank))
        vu=min(number(p.variance_bounds[1]),number(w/F(cal['chi_square_lower'])))
        for key,(phi,g) in enumerate(zip(p.features,d.geometry)):
            h,cov,_,conditional=g;c=d.inverse_precision[0][0]
            uncon=number(beta[0])+number(cov)*mp.sqrt(r2/number(h))
            a=min(max(uncon,number(p.intercept_bounds[0])),number(p.intercept_bounds[1]))
            support=sum(number(x*b) for x,b in zip(phi,beta))+number(cov/c)*(a-number(beta[0]))
            support+=mp.sqrt(number(conditional)*max(mp.mpf(0),r2-(a-number(beta[0]))**2/number(c)))
            risk=number(p.offsets[key])+support+number(Z_PLUS*p.scales[key])*mp.sqrt(vu)
            assert number(result['upper_risk_grid'][key]*DEFAULT_QUANTUM)>=risk
            # The selected fixture has no unresolved face, making this a tight match.
            assert number(result['upper_risk_grid'][key]*DEFAULT_QUANTUM)-risk<mp.mpf('1.0000001e-12')
    accepted=[i for i,v in enumerate(result['upper_risk_grid']) if v<=0]
    assert accepted==result['accepted_keys']
    best=F(0)
    for size in range(1,min(3,len(accepted))+1):
        for subset in combinations(accepted,size):
            hv=F(0)
            for count in range(1,size+1):
                for part in combinations(subset,count):
                    hv+=(-1)**(count+1)*(1-max(p.objectives[i][0] for i in part))*(1-max(p.objectives[i][1] for i in part))
            best=max(best,hv)
    assert F(result['hypervolume_exact'])==best
    assert result['new_simulator_calls']==0


@pytest.mark.parametrize('field,value',[('regression_rank',6),('mean_error','1/20'),
    ('ellipsoid_coverage_interval',['.974','1']),('chi_square_cdf_interval',['0','.026']),
    ('sample_size',240),('z_plus','1')])
def test_wrong_calibration_direction_model_or_budget_rejected(field,value):
    p=public(1);d=prepare_design(p,range(60));s=fill(p,range(60),[-.5+.2*(i%2) for i in range(60)])
    record=critical_values(59,1);record[field]=value
    with pytest.raises(ValueError): recommend(p,s,d,record)


def test_projection_endpoint_does_not_use_ambient_decimal_negation():
    p=public(1);d=prepare_design(p,range(60));s=fill(p,range(60),[-.5+.2*(i%2) for i in range(60)])
    record=critical_values(59,1)
    ordinary=recommend(p,s,d,record)
    with localcontext() as context:
        context.prec=7
        changed=recommend(p,s,d,record)
    assert changed==ordinary


def test_exact_zero_risk_with_unresolved_numeric_upper_abstains():
    # A degenerate public prior isolates the exact-zero acceptance boundary.
    # Numeric sqrt(1) still has an outward neighbour; it cannot be rounded down
    # to accept an equality that the reported arithmetic upper did not prove.
    tiny=F(1,10**70)
    offsets=[F(0),-tiny,tiny]+[F(0)]*57
    p=public(1,scales=[1]*60,offsets=offsets,
             intercept_bounds=(-Z_PLUS,-Z_PLUS),variance_bounds=(1,1))
    d=prepare_design(p,range(60))
    s=fill(p,range(60),[float(-Z_PLUS+(-1 if i%2 else 1)) for i in range(60)])
    result=recommend(p,s,d,critical_values(59,1))
    assert not result['empty_parameter_intersection']
    assert result['accepted_keys']==[1]
    assert result['upper_risk_grid'][0]>0 and result['upper_risk_grid'][2]>0
    assert result['upper_risk_grid'][1]==0
    assert result['ambiguous_numeric_designs_abstained']>=1


@pytest.mark.parametrize('location',[-10.,10.])
def test_intercept_projection_empty_both_directions_abstains(location):
    p=public(1);d=prepare_design(p,range(60));s=fill(p,range(60),[location+.2*(i%2) for i in range(60)])
    result=recommend(p,s,d,critical_values(59,1))
    assert result['intercept_intersection_empty'] and not result['recommended_keys']
    assert result['upper_risk_grid_status']=='empty_parameter_intersection_no_numeric_grid'


def test_full_3125_domain_geometry_without_candidate_screening():
    features=[(F(1),)+tuple(F(i,4) for i in row) for row in product(range(5),repeat=5)]
    p=public(n=3125,features=features)
    # Deterministic spread over all coordinates, not a data-selected design.
    keys=tuple((53*i)%3125 for i in range(60))
    d=prepare_design(p,keys)
    assert len(d.geometry)==3125
    for i in (0,1,31,625,1562,3124):
        assert d.geometry[i]==geometry(features[i],d.inverse_precision)
