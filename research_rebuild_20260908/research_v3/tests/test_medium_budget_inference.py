"""Exact-statistic and independent high-precision inference checks.

No sampler is called. Endpoint calibration stubs isolate bound propagation;
the reliable noncentral-t calibration has its separate distribution tests.
"""
from copy import deepcopy
from fractions import Fraction as F
from types import SimpleNamespace

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3.medium_budget_inference import METHODS, SufficientStatistics, recommend
from research_v3.medium_budget_problem import MediumBudgetProblem, Z_HIGH
from research_v3.attainment_distributions import verified_single_look_constants
from research_v3.fixed_look_attainment_decision import from_exact_responses
from research_v3.location_scale_problem import make_location_scale_problem
from research_v3.location_scale_reference import ParameterBox


def number(x):
    x = F(x)
    return mp.mpf(x.numerator)/x.denominator


def contains(record, value):
    assert mp.mpf(record[0]) <= value <= mp.mpf(record[1])


def problem(n=12, means=None, scales=None):
    return MediumBudgetProblem(tuple((i,) for i in range(n)),
        tuple(means or [F(-1)]*n), tuple(scales or [F(1,4)+F(i%3,8) for i in range(n)]),
        tuple((F(i,n),F(n-i,n)) for i in range(n)))


def exact_stats(p, keys, responses):
    centered = [F.from_float(y)-p.means[k] for k,y in zip(keys,responses)]
    weights = [1/p.scales[k]**2 for k in keys]
    precision = sum(weights,F(0))
    mean = sum((w*z for w,z in zip(weights,centered)),F(0))/precision
    sse = sum((w*(z-mean)**2 for w,z in zip(weights,centered)),F(0))
    return precision,mean,sse


def calibration(p, keys):
    n=len(keys)
    old=verified_single_look_constants(n-1)
    precision=sum((1/p.scales[k]**2 for k in keys),F(0))
    rectangle=dict(degrees=n-1,sample_size=n,student_upper=old['student_upper_critical'],
        chi_square_lower=old['chi_square_lower_critical'],verified=True,one_sided_error='1/40',
        fixed_look_total_error='1/20',z_plus=str(Z_HIGH),
        student_cdf_interval=old['student_cdf_interval'],chi_square_cdf_interval=old['chi_square_cdf_interval'],
        z_plus_cdf_interval=old['z_plus_cdf_interval'])
    # These deliberately loose endpoint constants are arithmetic fixtures,
    # not a claim that a floating CDF output is a reliable calibration.
    endpoint={name:dict(degrees=n-1,critical_upper=str(k),verified=True,target='39/40',
                       cdf_lower='39/40',cdf_upper='1',noncentrality_squared_exact=str((Z_HIGH*s)**2*precision))
              for name,s,k in [('minimum_scale',min(p.scales),1000),('maximum_scale',max(p.scales),2000)]}
    return dict(sample_size=n,precision_exact=str(precision),rectangle=rectangle,endpoint=endpoint)


def fill(p, keys, responses):
    stats=SufficientStatistics(p)
    for k,y in zip(keys,responses): stats.observe(k,y)
    return stats


def test_binary64_is_converted_exactly_before_wls_operations():
    p=problem(means=[F(i,37) for i in range(12)])
    responses=[0.1,-0.3,1.0000000000000002,0.25,-0.125,0.7,-0.6,1.5,0.9,-1.2,0.3,0.2]
    stats=fill(p,range(12),responses)
    precision,mean,sse=exact_stats(p,range(12),responses)
    estimate,bound=stats.snapshot()
    assert F(stats.precision.lo)<=precision<=F(stats.precision.hi)
    assert F(estimate.lo)<=mean<=F(estimate.hi)
    assert F(bound.lo)<=sse<=F(bound.hi)
    assert F.from_float(responses[0]) != F('0.1')
    assert F(estimate.hi)-F(estimate.lo)<F(1,10**70)


def test_zero_residual_cancellation_intersects_known_nonnegative_range():
    p=problem(means=[F(0)]*12,scales=[F(1,3)]*12)
    stats=fill(p,range(12),[0.1]*12)
    estimate,sse=stats.snapshot()
    assert sse.lo==0 and sse.hi>=0
    assert F(estimate.lo)<=F.from_float(0.1)<=F(estimate.hi)


@pytest.mark.parametrize('n',[12,24,32])
def test_rectangle_matches_ideal_exact_radical_rule_on_original_32_geometry(n):
    old=make_location_scale_problem()
    p=MediumBudgetProblem(old.controls,old.means,old.scales,old.objectives,old.theta_bounds,old.variance_multiplier_bounds)
    keys=tuple(range(n))
    # Deterministic supplied numbers, not new stochastic study observations.
    responses=[float(p.means[k]+p.scales[k]*F((k*7)%11-5,4)) for k in keys]
    stats=fill(p,keys,responses)
    actual=recommend(p,stats,calibration(p,keys),METHODS[0])
    reference=from_exact_responses(keys,[F.from_float(y) for y in responses],p.means,p.scales,p.objectives,
        domain=ParameterBox(*p.theta_bounds,*p.variance_bounds))
    assert actual['accepted_keys']==reference['accepted_keys']
    assert actual['recommended_keys']==reference['recommendation_keys']
    assert actual['hypervolume_exact']==reference['exact_hypervolume']
    assert actual['empty_parameter_rectangle']==reference['empty_parameter_rectangle']


@pytest.mark.parametrize('method',METHODS)
def test_bound_table_encloses_independent_180_digit_formulas(method):
    p=problem()
    keys=tuple(range(12))
    responses=[float(p.means[k]+F((k*5)%13-6,16)) for k in keys]
    stats=fill(p,keys,responses);cal=calibration(p,keys)
    out=recommend(p,stats,cal,method)
    precision,estimate,sse=exact_stats(p,keys,responses)
    assert len(out['q_bound_table'])==len(set(p.scales))<len(p.controls)
    assert 'q_upper_raw_by_design' not in out and 'q_upper_used_by_design' not in out
    with mp.workdps(180):
        mean=number(estimate); se=mp.sqrt(number(sse)/(11*number(precision)))
        for row in out['q_bound_table']:
            s=F(row['scale'])
            prior=number(p.theta_bounds[1])+number(Z_HIGH*s)*mp.sqrt(number(p.variance_bounds[1]))
            if method==METHODS[0]:
                theta=mean+number(cal['rectangle']['student_upper'])*se
                var=number(sse)/number(cal['rectangle']['chi_square_lower'])
                raw=theta+number(Z_HIGH*s)*mp.sqrt(var)
                used=min(theta,number(p.theta_bounds[1]))+number(Z_HIGH*s)*mp.sqrt(min(var,number(p.variance_bounds[1])))
            else:
                weight=number((s-min(p.scales))/(max(p.scales)-min(p.scales)))
                raw=mean+((1-weight)*1000+weight*2000)*se
                used=min(raw,prior)
            contains(row['raw_interval'],raw);contains(row['used_interval'],used)
            assert mp.mpf(row['raw_upper'])>=raw and mp.mpf(row['used_upper'])>=used


def fake_stats(p, theta, sse, precision):
    return SimpleNamespace(problem=p,used=set(range(12)),precision=Interval.point(precision),
                           sse_nonnegative_intersection_applied=False,
                           snapshot=lambda:(Interval.point(theta),Interval.point(sse)))


def test_near_boundary_ambiguity_abstains_instead_of_rounding_acceptance():
    p=problem(scales=[F(1,2)]*12)
    cal=calibration(p,tuple(range(12)))
    with mp.workdps(180):
        q=number(F(1,20))+1000*mp.sqrt(mp.mpf(1)/(10**6*48))
        mean=-F(int(mp.floor(q*10**110)),10**110)
    p=problem(means=[mean]*12,scales=[F(1,2)]*12)
    out=recommend(p,fake_stats(p,F(1,20),F(11,10**6),F(48)),cal,METHODS[1])
    assert out['accepted_keys']==[] and out['recommended_keys']==[]
    assert out['ambiguous_numeric_designs_abstained']==12
    assert len(out['q_bound_table'])==1


def test_public_upper_clipping_and_empty_lower_intersection():
    p=problem();cal=calibration(p,tuple(range(12)));precision=F(cal['precision_exact'])
    huge=recommend(p,fake_stats(p,F(10),F(10000),precision),cal,METHODS[0])
    assert F(huge['bound_diagnostics']['theta_upper_used'])==p.theta_bounds[1]
    assert F(huge['bound_diagnostics']['variance_upper_used'])==p.variance_bounds[1]
    empty=recommend(p,fake_stats(p,F(-10),F(1,10**6),precision),cal,METHODS[0])
    assert empty['empty_parameter_rectangle']
    assert empty['accepted_keys']==[] and empty['hypervolume_exact']=='0'
    assert F(empty['bound_diagnostics']['variance_upper_used'])<p.variance_bounds[0]


@pytest.mark.parametrize('field',['verified','target','cdf_lower','noncentrality_squared_exact','degrees'])
def test_endpoint_rejects_unverified_or_mismatched_calibration(field):
    p=problem();cal=calibration(p,tuple(range(12)))
    stats=fill(p,range(12),[float(k%3) for k in range(12)])
    cal['endpoint']['minimum_scale'][field]={'verified':False,'target':'19/20','cdf_lower':'0.97',
        'noncentrality_squared_exact':'1','degrees':59}[field]
    with pytest.raises(ValueError): recommend(p,stats,cal,METHODS[1])


@pytest.mark.parametrize('field,value',[('verified',False),('one_sided_error','1/20'),
    ('student_upper','-1'),('chi_square_lower','0'),('student_cdf_interval',['0.97','1']),
    ('chi_square_cdf_interval',['0','0.03']),('z_plus','1')])
def test_rectangle_rejects_wrong_direction_or_error_allocation(field,value):
    p=problem();cal=calibration(p,tuple(range(12)))
    stats=fill(p,range(12),[float(k%3) for k in range(12)])
    cal['rectangle'][field]=value
    with pytest.raises(ValueError): recommend(p,stats,cal,METHODS[0])


def test_wrong_problem_precision_sample_size_and_method_are_rejected():
    p=problem();cal=calibration(p,tuple(range(12)));stats=fill(p,range(12),[float(k%3) for k in range(12)])
    with pytest.raises(ValueError): recommend(problem(),stats,cal,METHODS[0])
    bad=deepcopy(cal);bad['precision_exact']='1'
    with pytest.raises(ArithmeticError): recommend(p,stats,bad,METHODS[0])
    bad=deepcopy(cal);bad['sample_size']=12.0
    with pytest.raises(ValueError): recommend(p,stats,bad,METHODS[0])
    with pytest.raises(ValueError): recommend(p,stats,cal,'unknown')


@pytest.mark.parametrize('response',[0,F(1,10),'0.1',True,float('inf'),float('-inf'),float('nan')])
def test_observe_rejects_nonreturned_or_nonfinite_response(response):
    stats=SufficientStatistics(problem())
    with pytest.raises((TypeError,ValueError)): stats.observe(0,response)
    assert not stats.used


@pytest.mark.parametrize('key',[-1,12,True,0.0,[0]])
def test_observe_rejects_invalid_complete_key(key):
    stats=SufficientStatistics(problem())
    with pytest.raises(ValueError): stats.observe(key,0.1)


def test_duplicate_and_too_short_snapshot():
    stats=SufficientStatistics(problem());stats.observe(0,0.1)
    with pytest.raises(ValueError): stats.observe(0,0.2)
    with pytest.raises(ValueError): stats.snapshot()


def test_inference_does_not_read_truth_or_create_responses():
    # A public-only object has no true parameter, evaluator or sampler at all.
    p=problem();assert not hasattr(p,'theta') and not hasattr(p,'variance') and not hasattr(p,'observe')
    stats=fill(p,range(12),[float(k%3) for k in range(12)])
    for method in METHODS:
        out=recommend(p,stats,calibration(p,tuple(range(12))),method)
        assert out['risk_scope'].startswith('at_each_separately_predeclared_N')
        assert 'finite_rng_not_verified' in out['numerical_scope']
