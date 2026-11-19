"""Independent probability and finite-combination checks for the margin theorem."""
from fractions import Fraction as F
from itertools import combinations

import mpmath as mp
import pytest

from research_v3.margin_sufficient_condition import check_margin_condition, rectangle_probability_bounds
from research_v3.location_scale_reference import ParameterBox


def real(x):
    x=F(x)
    return mp.mpf(x.numerator)/x.denominator


def phi(x):
    return (1+mp.erf(x/mp.sqrt(2)))/2


def inside(value, interval):
    assert real(interval[0]) <= value <= real(interval[1])


def fixture():
    return dict(means=(F(-4),)*32,standard_deviations=(F(1),)*32,
                objectives=((F(0),F(0)),)*32,source_parameter=(F(0),F(1)),
                domain=ParameterBox(F(-1,5),F(3,10),F(1,2),F(8,5)),
                sampling_keys=tuple(range(32)),rho=F(1),kappa=F(1,20),
                eta=F(1,10000),q_star=F(18),z_star=F(-1),capacity=3)


def independent_rectangle(n,q,z):
    t,c={12:(F('2.2009851601'),F('3.8157482522')),
         24:(F('2.0686576105'),F('11.6885519224')),
         32:(F('2.0395134464'),F('17.5387385814'))}[n]
    nu=n-1
    cdf=lambda y:mp.gammainc(real(nu)/2,0,real(y)/2,regularized=True)
    a0=real(t)*mp.sqrt(real(c)/nu)
    probability=(cdf(q)-cdf(c))*(phi(real(z))-phi(-a0))
    ceiling=(1-cdf(c))*phi(a0)
    return probability,ceiling


@pytest.mark.parametrize('n,q,z',[(12,6,0),(24,20,1),(32,18,-1),(32,256,12)])
def test_event_probability_and_ceiling_against_independent_special_functions(n,q,z):
    with mp.workdps(100):
        result=rectangle_probability_bounds(n,F(q),F(z))
        p,c=independent_rectangle(n,F(q),F(z))
        inside(p,result['Pi_interval'])
        inside(c,result['rectangle_supremum_interval'])
        assert 0<p<c<real(F(19,20))


def test_positive_fixture_checks_the_entire_condition_and_optional_eta():
    result=check_margin_condition(**fixture())
    assert result['quality_status']==result['eta_status']=='proven_satisfied'
    assert result['application_requirement_proven']
    assert F(result['safe_success_lower_exact'])>=F(1,10000)
    assert all(F(result[k])==1 for k in ('H_base_L','H_base_U','H_margin_L','H_margin_U','H_joint_L','H_joint_U'))
    absent=check_margin_condition(**(fixture()|{'eta':None}))
    assert absent['eta_status']=='not_specified' and absent['application_requirement_proven'] is None
    assert absent['safe_success_lower_exact']==result['safe_success_lower_exact']
    assert not absent['sampling_assumptions_checked']


def test_failure_is_about_this_sufficient_condition_not_actual_success():
    result=check_margin_condition(**(fixture()|{'q_star':F(31),'z_star':F(2)}))
    assert result['quality_status']=='proven_not_satisfied'
    assert result['safe_success_lower_exact']=='0'
    assert F(result['conditional_safe_success_lower_exact'])>0
    assert 'does_not_imply_algorithm_failure' in result['failure_scope']
    high=check_margin_condition(**(fixture()|{'eta':F(19,20)}))
    assert high['quality_status']=='proven_satisfied'
    assert high['eta_status']=='proven_not_satisfied' and not high['application_requirement_proven']
    assert F(high['safe_success_lower_exact'])>0


def test_source_domain_upper_endpoint_and_mapping_are_valid():
    settings=fixture()|{'source_parameter':{'theta':F(3,10),'variance_multiplier':F(8,5)}}
    result=check_margin_condition(**settings)
    assert result['quality_status']=='proven_satisfied'
    assert result['source_parameter_role'].startswith('analysis_only')
    reversed_order=check_margin_condition(**(settings|{'sampling_keys':tuple(reversed(range(32)))}))
    assert result['T_exact']==reversed_order['T_exact']
    assert result['safe_success_lower_exact']==reversed_order['safe_success_lower_exact']


def test_zero_reference_and_no_feasible_design_do_not_give_relative_success():
    for change in ({'objectives':((F(1),F(1)),)*32},{'means':(F(4),)*32}):
        result=check_margin_condition(**(fixture()|change))
        assert result['quality_status']=='relative_reference_undefined'
        assert result['H_base_U']=='0' and result['safe_success_lower_exact']=='0'
        assert not result['application_requirement_proven']


def rectangle_union(objectives,keys):
    """Independent inclusion-exclusion on at most three rectangles."""
    value=F(0)
    for size in range(1,len(keys)+1):
        for subset in combinations(keys,size):
            value+=(-1)**(size+1)*(1-max(objectives[k][0] for k in subset))*(1-max(objectives[k][1] for k in subset))
    return value


def test_joint_optimization_keeps_alternative_quality_portfolios():
    # Design 0 maximizes margin HV, but its small s fails the acceptance
    # sufficient condition. Design 1 is a different adequate portfolio.
    # This is a deterministic correctness fixture, not a performance study.
    settings=fixture()|{'standard_deviations':(F(1,10),)+(F(1),)*31,
                       'objectives':((F(0),F(0)),(F(1,4),F(1,4)))+((F(1),F(1)),)*30,
                       'q_star':F(31),'z_star':F(-1),'kappa':F(2,25),'rho':F(1,2),'eta':None}
    result=check_margin_condition(**settings)
    assert result['margin']['lower_optimizer_keys']==[0]
    assert 0 not in result['joint']['possible_keys'] and 1 in result['joint']['proven_keys']
    assert result['quality_status']=='proven_satisfied'
    assert result['proof_portfolio_keys']==[1]
    assert F(result['H_joint_L'])==F(9,16)
    for name in ('base','margin','joint'):
        group=result[name]
        for set_key,bound_key in [('proven_keys','H_L_exact'),('possible_keys','H_U_exact')]:
            keys=group[set_key]
            optimum=max([F(0)]+[rectangle_union(settings['objectives'],s)
                                  for size in (1,2,3) for s in combinations(keys,size)])
            assert F(group[bound_key])==optimum


def test_all_stated_source_and_acceptance_intervals_enclose_independent_values():
    settings=fixture()|{'standard_deviations':tuple(F(10+i,20) for i in range(32)),
                       'means':tuple(-F(20+i,10) for i in range(32)),
                       'source_parameter':(F(1,5),F(7,5))}
    result=check_margin_condition(**settings)
    with mp.workdps(100):
        t,c=real(F('2.0395134464')),real(F('17.5387385814'))
        T=sum(1/real(s)**2 for s in settings['standard_deviations'])
        A=(-1+t*mp.sqrt(mp.mpf(18)/31))/mp.sqrt(T)
        B=real(F('1.281551565545'))*mp.sqrt(18/c)
        inside(A,result['A_interval']);inside(B,result['B_interval'])
        for row in result['per_design']:
            i=row['key'];s=real(settings['standard_deviations'][i])
            z=(-real(settings['means'][i])-real(F(1,5)))/(s*mp.sqrt(real(F(7,5))))
            inside(phi(z),row['source_probability_interval'])
            inside(A/s+B,row['acceptance_argument_interval'])
            inside(phi(A/s+B),row['acceptance_cdf_interval'])


def test_eta_overlap_is_retained_as_undetermined():
    with mp.workdps(100):
        p,_=independent_rectangle(32,F(18),F(-1))
        eta=F(mp.nstr(p,95))
    result=check_margin_condition(**(fixture()|{'eta':eta}))
    assert result['quality_status']=='proven_satisfied'
    assert result['eta_status']=='undetermined' and not result['application_requirement_proven']


def test_acceptance_cdf_overlap_cannot_be_promoted_to_success():
    with mp.workdps(100):
        A=(-1+real(F('2.0395134464')))/mp.sqrt(32)
        B=real(F('1.281551565545'))*mp.sqrt(31/real(F('17.5387385814')))
        kappa=F(mp.nstr(phi(A+B)-real(F(9,10)),95))
    result=check_margin_condition(**(fixture()|{'q_star':F(31),'kappa':kappa}))
    assert all(r['acceptance_status']=='undetermined' for r in result['per_design'])
    assert result['quality_status']=='undetermined' and result['safe_success_lower_exact']=='0'


def test_margin_cdf_overlap_retains_possible_designs_without_a_false_lower_bound():
    with mp.workdps(100):
        z=mp.sqrt(2)*mp.erfinv(2*real(F(19,20))-1)
        offset=-F(mp.nstr(z,95))
    result=check_margin_condition(**(fixture()|{'means':(offset,)*32}))
    assert all(r['margin_status']=='undetermined' for r in result['per_design'])
    assert result['H_margin_L']=='0' and result['H_margin_U']=='1'
    assert result['quality_status']=='undetermined' and result['safe_success_lower_exact']=='0'


def test_near_exact_negative_normal_boundary_uses_sign_and_square_not_rounding():
    c=F('17.5387385814');t=F('2.0395134464')
    with mp.workdps(150):
        boundary=-real(t)*mp.sqrt(real(c)/31)
        centre=F(mp.nstr(boundary,140))
    epsilon=F(1,10**100)
    accepted=check_margin_condition(**(fixture()|{'q_star':c+epsilon,'z_star':centre+epsilon,'eta':None}))
    assert accepted['A_strictly_positive_exactly_established']
    assert F(accepted['A_interval'][0])>=0 and F(accepted['A_interval'][1])>0
    with pytest.raises(ValueError):
        rectangle_probability_bounds(32,c+epsilon,centre-epsilon)


@pytest.mark.parametrize('change',[
    {'rho':0},{'rho':F(101,100)},{'kappa':0},{'kappa':F(1,10)},
    {'eta':F(-1,100)},{'eta':F(101,100)},{'eta':True},{'kappa':0.05},
    {'q_star':F('17.5387385814')},{'q_star':257},{'z_star':-2},
    {'source_parameter':(F(31,100),1)},{'source_parameter':(0,F(49,100))},
    {'source_parameter':(0.0,1)},{'sampling_keys':tuple(range(31))},
    {'sampling_keys':tuple(range(31))+(30,)},{'sampling_keys':(True,)+tuple(range(1,32))},
    {'sampling_keys':tuple(range(31))+(32,)},{'capacity':True},
    {'standard_deviations':(F(0),)+(F(1),)*31},
    {'objectives':((F(-1),F(0)),)+((F(0),F(0)),)*31},
])
def test_invalid_or_inexact_inputs_are_rejected(change):
    with pytest.raises((ValueError,TypeError)):
        check_margin_condition(**(fixture()|change))
